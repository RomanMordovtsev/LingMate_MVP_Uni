"""Daily spend cap for the whole instance (roadmap L.3, slice 1).

The providers' own budget alerts only warn after the money is spent; this stops model calls in the
app itself. ``LINGMATE_LLM_DAILY_BUDGET_USD`` (unset or 0 = no cap, the default) is the most the
instance may spend on model calls per server day (Render runs on UTC), counted from the token log
of roadmap L.1 (``llm_usage``) at the prices in ``core/llm/prices.yaml``.

Over the cap every learner gets the rule-based mode for the rest of the day (same path as the
per-learner limit in ``core/fair_use.py``): lessons, exercises and the warm-up keep working, only
open dialogue, role-play turns and the warm-up judge stop using a model. The first time the cap is
reached the server log gets one ``[budget] ALERT`` line (Render → Logs; a log alert can be set on
it) and ``/healthz`` shows ``"llm_budget": "paused"``; the amount itself is not shown publicly.

Conservative on purpose: a call whose model has no price in prices.yaml is counted at the highest
known price (``fallback_price``), so a missing price can never make the cap leak. Local models
(Ollama, rule-based) cost 0.

The spend is kept in memory and rebuilt from the database on the first check of a day (also after
a restart), then increased by each stored call. One small instance = one process; several workers
would each read the database at the start of the day and could overshoot by one turn each.
"""
from __future__ import annotations

import os
import threading
from datetime import date, datetime
from typing import Any, Callable, Dict, Iterable, Optional

from . import usage_report

PAUSE_NOTE_RU = ("Сегодня Юдзи отвечает в простом режиме, без разбора ошибок: дневной бюджет на "
                 "модель исчерпан. Уроки, упражнения и разминка работают как обычно, завтра всё "
                 "вернётся.")


def daily_budget() -> float:
    """The cap in USD, 0.0 = no cap (unset, 0, negative or not a number)."""
    try:
        return max(0.0, float(os.getenv("LINGMATE_LLM_DAILY_BUDGET_USD", "0") or 0))
    except ValueError:
        return 0.0


def fallback_price(prices: Dict[str, Any]) -> Dict[str, float]:
    """The highest in / out price in the file: what an unpriced call is counted at."""
    ins, outs = [0.0], [0.0]
    for entries in (prices.get("models") or {}).values():
        for e in entries if isinstance(entries, list) else [entries]:
            if e.get("in") is not None:
                ins.append(float(e["in"]))
            if e.get("out") is not None:
                outs.append(float(e["out"]))
    return {"in": max(ins), "out": max(outs)}


def cost(row: Dict[str, Any], prices: Dict[str, Any]) -> float:
    """Cost of one usage row in USD; unpriced → counted at fallback_price."""
    c = usage_report.call_cost(row, prices)
    if c is not None:
        return c
    p = fallback_price(prices)
    return (int(row.get("tokens_in") or 0) * p["in"] + int(row.get("tokens_out") or 0) * p["out"]) / 1e6


class BudgetGuard:
    """Today's spend vs the cap. ``rows`` gives all stored usage rows (read once a day)."""

    def __init__(self, rows: Callable[[], Iterable[Dict[str, Any]]], prices: Optional[Dict[str, Any]] = None,
                 today: Callable[[], date] = lambda: datetime.now().date(),
                 log: Callable[[str], None] = print) -> None:
        self._rows = rows
        self.prices = prices if prices is not None else usage_report.load_prices()
        self._today = today
        self._log = log
        self._lock = threading.Lock()
        self._day: Optional[date] = None
        self.spent = 0.0
        self.alerted = False

    def _roll(self) -> None:
        """Start a new day: rebuild today's spend from the database (lock held)."""
        day = self._today()
        if day == self._day:
            return
        try:
            todays = [r for r in self._rows() if usage_report._day(r.get("created_at")) == day]
        except Exception as e:  # noqa: BLE001 - a read error must not stop replies; count from zero
            self._log(f"[budget] could not read usage: {type(e).__name__}: {e}")
            todays = []
        self._day, self.spent, self.alerted = day, sum(cost(r, self.prices) for r in todays), False

    def add(self, rec: Dict[str, Any]) -> None:
        """Count one stored model call (a usage record of core.llm_service)."""
        if not daily_budget():
            return
        with self._lock:
            self._roll()
            self.spent += cost({**rec, "created_at": self._day.isoformat()}, self.prices)

    def allowed(self) -> bool:
        """False once today's spend reached the cap; logs one ALERT line the first time."""
        cap = daily_budget()
        if not cap:
            return True
        with self._lock:
            self._roll()
            if self.spent < cap:
                return True
            if not self.alerted:
                self.alerted = True
                self._log(f"[budget] ALERT: model spend today ${self.spent:.4f} reached the daily cap ${cap:.4f} "
                          "(LINGMATE_LLM_DAILY_BUDGET_USD); rule-based mode for everyone until tomorrow")
            return False

    def state(self) -> str:
        """For /healthz: "off" (no cap), "ok" or "paused". No amounts, and no database read (the health
        check runs every few seconds and must let Neon scale to zero): a day not checked yet is "ok"."""
        cap = daily_budget()
        if not cap:
            return "off"
        with self._lock:
            return "paused" if self._day == self._today() and self.spent >= cap else "ok"
