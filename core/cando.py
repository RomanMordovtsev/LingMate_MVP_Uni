"""CEFR can-do tracker (roadmap 5.1, slice 1). Pure functions, no I/O.

syllabus-design §8 + sla §3 (CEFR CV 2020; Dewaele, Bak & Ortega 2021): progress is what the learner
*can do*, shown with evidence from completed tasks, never as distance from a native speaker.
Every unit carries 1–3 can-do statements (CEFR CV scale + level). Evidence, strongest first:
- `real_life` — the unit's real-life mission was done (4.8);
- `mastered` — the unit is mastered on free-production evidence (C.4);
- `task` — the unit's role-play reached its non-linguistic outcome (C.3 slice 3);
- otherwise not yet. A role-play «tried» without the outcome is not evidence.
"""
from __future__ import annotations

from typing import Dict, Iterable, List

EVIDENCE_RU = {"real_life": "сделал(а) в жизни", "mastered": "освоено в свободной речи",
               "task": "выполнил(а) задачу в ролевой игре"}
_RANK = {"real_life": 3, "mastered": 2, "task": 1}


def evidence(unit_id: str, settings: dict, mastery: Dict[str, dict]) -> List[dict]:
    """All evidence for one unit, strongest first, each with the date it was earned."""
    out = []
    mission = (settings.get("missions") or {}).get("unit:" + unit_id) or {}
    if mission.get("status") == "done":
        out.append({"kind": "real_life", "at": mission.get("done_at")})
    m = mastery.get(unit_id) or {}
    if m.get("status") in ("mastered", "review") and (m.get("mastered_at") or m.get("status") == "mastered"):
        out.append({"kind": "mastered", "at": m.get("mastered_at")})
    rp = (settings.get("roleplay") or {}).get(unit_id) or {}
    if rp.get("outcome_reached"):
        out.append({"kind": "task", "at": rp.get("at")})
    return sorted(out, key=lambda e: -_RANK[e["kind"]])


def tracker(units: Iterable, settings: dict, mastery: Dict[str, dict]) -> dict:
    """Can-do statements per CEFR level: achieved ones with their best evidence, and the rest."""
    achieved, open_ = [], []
    for u in units:
        ev = evidence(u.id, settings or {}, mastery or {})
        for c in u.can_do:
            item = {"unit": u.id, "unit_title_ru": u.title_ru, "ru": c.ru, "scale": c.cefr_scale,
                    "level": c.cefr_level}
            if ev:
                best = ev[0]
                achieved.append({**item, "evidence": best["kind"], "evidence_ru": EVIDENCE_RU[best["kind"]],
                                 "at": (best.get("at") or "")[:10], "more": [e["kind"] for e in ev[1:]]})
            else:
                open_.append(item)
    by_level: Dict[str, dict] = {}
    for it in achieved + open_:
        lv = by_level.setdefault(it["level"], {"level": it["level"], "achieved": 0, "total": 0})
        lv["total"] += 1
        lv["achieved"] += it in achieved
    return {"achieved": achieved, "open": open_, "levels": [by_level[k] for k in sorted(by_level)]}
