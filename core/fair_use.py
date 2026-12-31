"""Fair use for open sign-up (roadmap C.8 slice f, part 1).

Two guards so that a public sign-up cannot burn the free model quota (quota strategy in
ROADMAP.md: curriculum content and controlled practice never need a model, so only open
dialogue, role-play turns and the warm-up judge count):

* **Daily model limit per learner** — ``LINGMATE_LLM_DAILY_LIMIT`` (unset or 0 = no limit, the
  default: local use and Roman's own instance stay as they are). Over the limit the app answers
  with the rule-based mode and says so once; lessons, exercises and the warm-up keep working.
  ``LINGMATE_LLM_UNLIMITED_USERS`` (comma-separated user ids) are never limited, e.g. the owner.
  The day is the UTC day; usage is kept in ``settings["llm_use"]`` = {"day", "count"} (additive).
* **Sign-up mode + rate limit** — ``LINGMATE_SIGNUP=open`` lets anyone create an account without
  the invite code; then at most ``SIGNUPS_PER_IP`` new accounts per IP per hour and
  ``SIGNUPS_PER_DAY`` in total per day (in memory: enough for one small instance).

* **Provider terms before open sign-up** (docs/feedback/2026-12-24 task 4) — some free tiers in
  the chain may not serve other learners: the free Gemini API not for users in the EEA, the
  Cohere trial key and NVIDIA build only for evaluation / prototypes. ``signup_terms_warnings``
  names them when ``LINGMATE_SIGNUP=open``; main.py prints the lines at start (a warning, not a
  stop: whether a key is on a paid plan cannot be seen from here, and the choice is Roman's).

Pure helpers; the clock is injectable for tests.
"""
from __future__ import annotations

import os
import time
from datetime import datetime, timezone

SIGNUPS_PER_IP = 3
IP_WINDOW_S = 60 * 60
SIGNUPS_PER_DAY = 30
DAY_S = 24 * 60 * 60

QUOTA_NOTE_RU = ("На сегодня разговоры с моделью закончились ({limit} в день) — дальше я отвечаю "
                 "в простом режиме, без разбора ошибок. Уроки, упражнения и разминка работают как "
                 "обычно, а завтра лимит обновится.")


def daily_limit() -> int:
    try:
        return max(0, int(os.getenv("LINGMATE_LLM_DAILY_LIMIT", "0") or 0))
    except ValueError:
        return 0


def unlimited_users() -> set[str]:
    raw = os.getenv("LINGMATE_LLM_UNLIMITED_USERS", "")
    return {u.strip() for u in raw.split(",") if u.strip()}


def signup_open() -> bool:
    return os.getenv("LINGMATE_SIGNUP", "").strip().lower() == "open"


# Provider in LLM_PROVIDER → why its free terms may not cover other learners (checked 2026-12-24,
# docs/feedback/2026-12-24-llm-chain-decision.md; PR #66 for Gemini).
TERMS_NOTES_RU = {
    "gemini": "бесплатный Gemini API по условиям нельзя использовать для учеников из ЕЭЗ "
              "(если ключ на платном тарифе — это предупреждение можно не учитывать)",
    "compat:cohere": "trial-ключ Cohere — только для оценки и прототипов, не для продакшена",
    "compat:nvidia": "NVIDIA build — только для оценки и прототипов, не для продакшена",
}


def _chain_names(llm_provider: str | None) -> list[str]:
    raw = (llm_provider if llm_provider is not None else os.getenv("LLM_PROVIDER", "gemini")).strip().lower()
    if raw == "auto":
        return ["gemini", "ollama"]
    return [part.strip() for part in (raw or "gemini").split(",") if part.strip()]


def signup_terms_warnings(llm_provider: str | None = None, open_signup: bool | None = None) -> list[str]:
    """Russian warning lines for providers whose free terms may not cover open sign-up.

    Empty when sign-up is not open. ``llm_provider`` defaults to ``LLM_PROVIDER`` (same parsing as
    core/llm/factory.py, incl. ``auto`` = gemini + ollama). One line per provider, chain order.
    """
    if not (signup_open() if open_signup is None else open_signup):
        return []
    lines, seen = [], set()
    for name in _chain_names(llm_provider):
        note = TERMS_NOTES_RU.get(name)
        if note and name not in seen:
            seen.add(name)
            lines.append(f"[LingMate] LINGMATE_SIGNUP=open, а в LLM_PROVIDER есть {name}: {note}. "
                         "Реши, какие модели оставить для других учеников (docs/feedback/2026-12-24).")
    return lines


def _day(now: float | None) -> str:
    return datetime.fromtimestamp(now if now is not None else time.time(), tz=timezone.utc).date().isoformat()


def used_today(settings: dict | None, now: float | None = None) -> int:
    use = (settings or {}).get("llm_use") or {}
    return int(use.get("count") or 0) if use.get("day") == _day(now) else 0


def status(settings: dict | None, user_id: str | None, now: float | None = None) -> dict:
    """{"limit": int|None, "used": int, "left": int|None, "allowed": bool}; limit None = no limit."""
    limit = daily_limit()
    used = used_today(settings, now)
    if not limit or (user_id and user_id in unlimited_users()):
        return {"limit": None, "used": used, "left": None, "allowed": True}
    left = max(0, limit - used)
    return {"limit": limit, "used": used, "left": left, "allowed": left > 0}


def record(settings: dict, now: float | None = None) -> int:
    """Count one model answer for today (mutates settings); returns today's count."""
    day = _day(now)
    use = settings.get("llm_use") or {}
    same = use.get("day") == day
    count = (int(use.get("count") or 0) if same else 0) + 1
    settings["llm_use"] = {"day": day, "count": count, **({"noted": True} if same and use.get("noted") else {})}
    return count


def note_once(settings: dict, now: float | None = None) -> bool:
    """True the first time today the «limit reached» note is due (mutates settings)."""
    day = _day(now)
    use = settings.get("llm_use") or {}
    if use.get("day") == day and use.get("noted"):
        return False
    settings["llm_use"] = {"day": day, "count": int(use.get("count") or 0) if use.get("day") == day else 0,
                           "noted": True}
    return True


class SignupLimiter:
    """Sliding windows: per IP per hour and in total per day."""

    def __init__(self, per_ip: int = SIGNUPS_PER_IP, per_day: int = SIGNUPS_PER_DAY) -> None:
        self.per_ip, self.per_day = per_ip, per_day
        self._by_ip: dict[str, list[float]] = {}
        self._all: list[float] = []

    def blocked(self, ip: str, now: float | None = None) -> str | None:
        """None if a sign-up is allowed, else the reason ("ip" | "day")."""
        now = now if now is not None else time.time()
        self._all = [t for t in self._all if now - t < DAY_S]
        recent = [t for t in self._by_ip.get(ip, []) if now - t < IP_WINDOW_S]
        self._by_ip[ip] = recent
        if len(self._all) >= self.per_day:
            return "day"
        if len(recent) >= self.per_ip:
            return "ip"
        return None

    def add(self, ip: str, now: float | None = None) -> None:
        now = now if now is not None else time.time()
        self._by_ip.setdefault(ip, []).append(now)
        self._all.append(now)
