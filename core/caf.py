"""Written CAF trends + feature-switch log (roadmap 5.9, slice 1). Pure functions, no I/O.

research-methods §9 (Unit 6): simple written indices from the learner's own chat / role-play turns —
accuracy: errors per 100 words (error log, free production, only words a model actually checked);
complexity: mean length of utterance (words), subordination markers per 100 words, moving-average
type–token ratio (window of 30 words, so it does not just fall with longer texts). Shown as weekly
trends, never as grades; accuracy alone can rise while hard structures are avoided (morphosyntax §10),
so it is shown next to complexity.
research-methods §7 (single-learner time series): the date a pedagogical feature first reached the
learner is logged (`settings["feature_log"]`), so the weekly series can be read as before / after;
a delayed check 2–4 weeks later is the honest comparison.
"""
from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Dict, Iterable, List, Optional

WINDOW = 30
MIN_CHECKED_WORDS = 20
SUBORDINATORS = {"es": ("que", "porque", "cuando", "si", "aunque", "donde", "mientras", "para que", "ya que",
                        "como si", "antes de que", "después de que", "hasta que", "lo que", "el que", "la que")}
# Pedagogical features whose first day with the learner is logged (roadmap ids).
FEATURES = {
    "3.2": "обратная связь по стадии (подсказки для знакомых форм)",
    "3.4": "повтор сценариев с новыми деталями",
    "3.5": "«¿Cómo se dice…?» в чате",
    "3.6": "частые глаголы через рамки",
    "3.7": "ловушки-кальки",
    "3.10": "похожие слова (сетки)",
    "4.1": "цикл задания в сценариях",
    "4.4": "информационный разрыв",
}
_WORD = re.compile(r"[a-záéíóúüñ]+", re.I)


def words(text: str) -> List[str]:
    return [w.lower() for w in _WORD.findall(text or "")]


def _day(value) -> Optional[date]:
    try:
        return datetime.fromisoformat(str(value)).date()
    except (TypeError, ValueError):
        return None


def mattr(tokens: List[str], window: int = WINDOW) -> Optional[float]:
    """Moving-average type–token ratio; plain TTR below one window; None without words."""
    if not tokens:
        return None
    if len(tokens) <= window:
        return round(len(set(tokens)) / len(tokens), 2)
    vals = [len(set(tokens[i:i + window])) / window for i in range(len(tokens) - window + 1)]
    return round(sum(vals) / len(vals), 2)


def subordinators(text: str, language: str = "es") -> int:
    t = " " + " ".join(words(text)) + " "
    found = 0
    for m in sorted(SUBORDINATORS.get(language, ()), key=len, reverse=True):
        n = t.count(f" {m} ")
        if n:
            found += n
            t = t.replace(f" {m} ", " ")
    return found


def log_features(settings: dict, today: date) -> List[str]:
    """Write the first day for features not logged yet (in place); returns the new ids."""
    log = settings.setdefault("feature_log", {})
    new = [f for f in FEATURES if f not in log]
    for f in new:
        log[f] = today.isoformat()
    return new


def add_checked(settings: dict, message: str, day: date) -> None:
    """Words of a learner turn that a real model checked (the base for errors per 100 words)."""
    by_day = settings.setdefault("checked_words", {})
    by_day[day.isoformat()] = by_day.get(day.isoformat(), 0) + len(words(message))


def weekly(messages: Iterable[dict], errors: Iterable[dict], checked_words: Dict[str, int], today: date,
           *, weeks: int = 4, language: str = "es", feature_log: Optional[Dict[str, str]] = None) -> dict:
    """One row per Monday-week (oldest first): learner turns in chat / lessons, and the indices."""
    start = today - timedelta(days=today.weekday()) - timedelta(weeks=weeks - 1)
    rows = []
    msgs = [(_day(m.get("timestamp")), m.get("message") or "") for m in messages
            if m.get("sender") == "user" and m.get("mode") in ("free_talk", "lesson")]
    errs = [_day(e.get("created_at")) for e in errors if e.get("mode") != "practice"]
    for k in range(weeks):
        a, b = start + timedelta(weeks=k), start + timedelta(weeks=k + 1)
        texts = [t for d, t in msgs if d and a <= d < b]
        toks = [w for t in texts for w in words(t)]
        checked = sum(n for iso, n in (checked_words or {}).items() if _day(iso) and a <= _day(iso) < b)
        n_err = sum(1 for d in errs if d and a <= d < b)
        rows.append({
            "week_start": a.isoformat(), "messages": len(texts), "words": len(toks),
            "mlu": round(len(toks) / len(texts), 1) if texts else None,
            "subordination_per_100": round(100 * sum(subordinators(t, language) for t in texts) / len(toks), 1) if toks else None,
            "mattr": mattr(toks),
            "errors_per_100": round(100 * n_err / checked, 1) if checked >= MIN_CHECKED_WORDS else None,
            "checked_words": checked,
            "features": [{"id": f, "label_ru": FEATURES.get(f, f), "on": d} for f, d in (feature_log or {}).items()
                         if _day(d) and a <= _day(d) < b],
        })
    return {"weeks": rows, "window": WINDOW}
