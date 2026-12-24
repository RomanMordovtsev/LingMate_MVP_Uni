"""Cost per learner (roadmap L.1): token counts per model call → cost per active learner.

    python -m core.usage_report                                     # local database, last 30 days
    python -m core.usage_report --days 7
    python -m core.usage_report --db backups/lingmate-2026-12-24.sqlite3

Reads the ``llm_usage`` table (one row per model call: kind, provider, model, tokens in / out,
nothing of the texts) and the prices in ``core/llm/prices.yaml`` (date + source per price), and
prints a Markdown report: per learner (calls, tokens, cost, cost per active day, a month at that
pace), per model and per kind of call (chat / lesson / warm-up judge). Changes no data (opening an
older file only adds the empty table). Run it on a
backup (``core.export_db``) to measure the hosted instance without touching it.

Definitions:
* active day = a day with at least one model call (lessons and practice without a model are free
  and do not count here; engagement is ``core.metrics``);
* «month at this pace» = cost per active day × active days in the window scaled to 30 days;
  «every day» = cost per active day × 30 (the very active learner, upper bound);
* calls whose provider gave no counts are estimated at ~4 characters per token and marked.
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

import yaml

PRICES_PATH = Path(__file__).resolve().parent / "llm" / "prices.yaml"
KINDS_RU = {"free_talk": "чат с Юдзи", "lesson": "ролевая игра урока", "judge": "проверка в разминке",
            "other": "другое"}


def load_prices(path: Path = PRICES_PATH) -> Dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    data.setdefault("models", {})
    data.setdefault("local_providers", ["ollama"])
    return data


def _day(at: Any) -> Optional[date]:
    try:
        return datetime.fromisoformat(str(at)).date()
    except ValueError:
        return None


def _as_date(value: Any) -> Optional[date]:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None


def price_for(prices: Dict[str, Any], provider: str, model: str, day: Optional[date]) -> Optional[Dict[str, Any]]:
    """The price entry that applies to a call, {"in": 0, "out": 0} for a local model, None if unknown."""
    if provider.split(":")[0] in prices.get("local_providers", []):
        return {"in": 0.0, "out": 0.0, "source": "local model"}
    entries = prices["models"].get(model) or []
    if isinstance(entries, dict):
        entries = [entries]
    start = lambda e: _as_date(e.get("from")) or date.min  # noqa: E731
    applicable = [e for e in entries if day is None or start(e) <= day]
    best = max(applicable, key=start) if applicable else None
    if best is None or best.get("in") is None or best.get("out") is None:
        return None
    return best


def call_cost(row: Dict[str, Any], prices: Dict[str, Any]) -> Optional[float]:
    p = price_for(prices, str(row.get("provider") or ""), str(row.get("model") or ""), _day(row.get("created_at")))
    if p is None:
        return None
    return (int(row.get("tokens_in") or 0) * float(p["in"]) + int(row.get("tokens_out") or 0) * float(p["out"])) / 1e6


def window(rows: Iterable[Dict[str, Any]], today: date, days: int) -> List[Dict[str, Any]]:
    start = today - timedelta(days=days - 1)
    return [r for r in rows if (d := _day(r.get("created_at"))) and start <= d <= today]


def _blank() -> Dict[str, Any]:
    return {"calls": 0, "tokens_in": 0, "tokens_out": 0, "cost": 0.0, "unpriced_calls": 0, "estimated_calls": 0}


def _add(acc: Dict[str, Any], row: Dict[str, Any], cost: Optional[float]) -> None:
    acc["calls"] += 1
    acc["tokens_in"] += int(row.get("tokens_in") or 0)
    acc["tokens_out"] += int(row.get("tokens_out") or 0)
    acc["estimated_calls"] += bool(row.get("estimated"))
    if cost is None:
        acc["unpriced_calls"] += 1
    else:
        acc["cost"] += cost


def summarize(rows: List[Dict[str, Any]], prices: Dict[str, Any], days: int) -> Dict[str, Any]:
    learners: Dict[str, Dict[str, Any]] = defaultdict(_blank)
    active: Dict[str, set] = defaultdict(set)
    models: Dict[Tuple[str, str], Dict[str, Any]] = defaultdict(_blank)
    kinds: Dict[str, Dict[str, Any]] = defaultdict(_blank)
    total = _blank()
    for r in rows:
        cost = call_cost(r, prices)
        uid = str(r.get("user_id") or "?")
        for acc in (learners[uid], models[(str(r.get("provider")), str(r.get("model")))],
                    kinds[str(r.get("kind") or "other")], total):
            _add(acc, r, cost)
        active[uid].add(_day(r.get("created_at")))
    for uid, acc in learners.items():
        n = len(active[uid])
        acc["active_days"] = n
        acc["per_active_day"] = acc["cost"] / n if n else 0.0
        acc["month_at_pace"] = acc["per_active_day"] * n * 30 / days
        acc["month_every_day"] = acc["per_active_day"] * 30
    return {"days": days, "learners": dict(learners), "models": dict(models), "kinds": dict(kinds), "total": total}


def _usd(x: float) -> str:
    return f"${x:.4f}" if x < 1 else f"${x:.2f}"


def report_md(s: Dict[str, Any], prices: Dict[str, Any], today: date) -> str:
    t = s["total"]
    out = [f"# LingMate: стоимость модели на ученика — {today.isoformat()}", "",
           f"Окно: последние {s['days']} дн. Цены: `core/llm/prices.yaml` (проверены {prices.get('checked')}), "
           "USD за 1M токенов, платный тариф — бесплатные тарифы посчитаны по платной цене.", ""]
    if not t["calls"]:
        out.append("Вызовов модели за это окно нет.")
        return "\n".join(out) + "\n"
    out += [f"Всего вызовов модели: {t['calls']}; {t['tokens_in']:,} токенов на вход / {t['tokens_out']:,} на выход, "
            f"**{_usd(t['cost'])}**.", ""]
    if t["unpriced_calls"]:
        out += [f"⚠ Без цены (модель не в prices.yaml или цена не найдена): {t['unpriced_calls']} — "
                "в сумму не вошли.", ""]
    if t["estimated_calls"]:
        out += [f"≈ Без счётчика от провайдера: {t['estimated_calls']} — оценка ~4 символа на токен.", ""]
    out += ["## По ученикам", "", "| ученик | дней с моделью | вызовов | токены вход / выход | стоимость | "
            "за активный день | месяц в этом темпе | месяц каждый день |", "|---|---|---|---|---|---|---|---|"]
    for uid, a in sorted(s["learners"].items(), key=lambda kv: -kv[1]["cost"]):
        out.append(f"| {uid} | {a['active_days']} | {a['calls']} | {a['tokens_in']:,} / {a['tokens_out']:,} | "
                   f"{_usd(a['cost'])} | {_usd(a['per_active_day'])} | {_usd(a['month_at_pace'])} | "
                   f"{_usd(a['month_every_day'])} |")
    out += ["", "## По моделям", "", "| провайдер | модель | вызовов | токены вход / выход | стоимость | цена |",
            "|---|---|---|---|---|---|"]
    for (prov, model), a in sorted(s["models"].items(), key=lambda kv: -kv[1]["calls"]):
        p = price_for(prices, prov, model, today)
        price = (f"{p['in']} / {p['out']}" + (" (не проверена)" if p.get("verified") is False else "")) if p \
            else "**нет цены**"
        out.append(f"| {prov} | {model or '—'} | {a['calls']} | {a['tokens_in']:,} / {a['tokens_out']:,} | "
                   f"{_usd(a['cost'])} | {price} |")
    out += ["", "## По видам вызовов", "", "| вид | вызовов | токенов на вызов (вход / выход) | стоимость |",
            "|---|---|---|---|"]
    for kind, a in sorted(s["kinds"].items(), key=lambda kv: -kv[1]["calls"]):
        out.append(f"| {KINDS_RU.get(kind, kind)} | {a['calls']} | {a['tokens_in'] // a['calls']} / "
                   f"{a['tokens_out'] // a['calls']} | {_usd(a['cost'])} |")
    return "\n".join(out) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="LingMate cost per learner (roadmap L.1)")
    ap.add_argument("--db", help="SQLite file (default: LINGMATE_DB_PATH or data/lingmate.sqlite3)")
    ap.add_argument("--days", type=int, default=30, help="window in days, ending today (default 30)")
    ap.add_argument("--today", help="end of the window, YYYY-MM-DD (default: today)")
    args = ap.parse_args(argv)
    from core.storage import SqliteStore, make_store
    if args.db:
        if not Path(args.db).exists():
            print(f"no such file: {args.db}", file=sys.stderr)
            return 2
        store = SqliteStore(Path(args.db))
    else:
        store = make_store()
    today = date.fromisoformat(args.today) if args.today else date.today()
    days = max(1, args.days)
    prices = load_prices()
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    print(report_md(summarize(window(store.all_usage(), today, days), prices, days), prices, today), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
