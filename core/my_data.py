"""Export / delete my data (roadmap 5.5 data ethics basics, C.8 slice f part 2).

Export = everything stored under the learner's user_id as one JSON file they can keep or move:
settings (profile, SRS states, mastery evidence, placement…), the whole chat history, progress
notes, the error log, the running lesson and the account (email + creation date — never the
password hash). Delete = the same parts removed from the store, the account included; it cannot
be undone, so the page asks for the word «удалить» (+ the password when login is on).
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict

EXPORT_FORMAT = "lingmate-export-1"
CONFIRM_WORD = "удалить"
ALL_MESSAGES = 10 ** 6


def export(store, user_id: str, now: datetime | None = None) -> Dict[str, Any]:
    account = store.account_for_user(user_id)
    return {
        "format": EXPORT_FORMAT,
        "exported_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
        "user_id": user_id,
        "account": {"email": account["email"], "created_at": account.get("created_at")} if account else None,
        "settings": store.get_settings(user_id),
        "messages": store.get_history(user_id, limit=ALL_MESSAGES),
        "progress": store.get_progress(user_id),
        "error_log": store.get_errors(user_id),
        "active_lesson": store.get_active_lesson(user_id),
        "llm_usage": store.get_usage(user_id),   # roadmap L.1: token counts per model call, no texts
    }


def confirmed(word: str | None) -> bool:
    return (word or "").strip().lower() == CONFIRM_WORD


def filename(user_id: str, now: datetime | None = None) -> str:
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in user_id) or "user"
    return f"lingmate-{safe}-{(now or datetime.now(timezone.utc)).date().isoformat()}.json"
