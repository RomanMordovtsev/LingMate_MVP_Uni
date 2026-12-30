"""Mini-projects (roadmap 4.5, slice 1): curriculum/<lang>/projects/*.yaml.

syllabus-design §7 (Stoller 2002; PBL): a multi-day sequence with a real final product from the
learner's own life. One step a day (multilingual-education §4: spacing): a step is open the day after
the previous one was done. Each step checks its required parts without an LLM — a part counts when
one of its phrases occurs (case / accents ignored) — and says which are missing; a step is done when
every part is there. The last step's text is the product. Grammar feedback comes from the normal
chat (the learner can send the text to Yuji); this module only checks the task, not the language.
State: settings["projects"][id] = {"steps": {step_id: {"text", "at", "ok"}}}.
"""
from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

import yaml
from pydantic import BaseModel, Field

from core.profile import Goal

ROOT = Path(__file__).resolve().parent.parent / "curriculum"


class Part(BaseModel):
    id: str
    label_ru: str
    any: List[str] = Field(min_length=1)


class Step(BaseModel):
    id: str
    title_ru: str
    task_ru: str
    model: Optional[str] = None
    parts: List[Part] = Field(min_length=1)


class Project(BaseModel):
    id: str = Field(pattern=r"^[a-z-]+$")
    title_ru: str
    level: str
    product_ru: str
    steps: List[Step] = Field(min_length=2)
    goals: List[Goal] = []      # 4.3: shown only to learners with one of these goals; empty = everyone

    def fits(self, goal: Optional[str], started: bool = False) -> bool:
        """A project for other goals stays visible once the learner has started it."""
        return started or not self.goals or goal in self.goals


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return " " + " ".join(re.sub(r"[^\w\s]", " ", text).split()) + " "


@lru_cache(maxsize=None)
def projects_for(language: str) -> Dict[str, Project]:
    folder = ROOT / language / "projects"
    if not folder.is_dir():
        return {}
    out = {}
    for path in sorted(folder.glob("*.yaml")):
        pr = Project(**yaml.safe_load(path.read_text(encoding="utf-8")))
        out[pr.id] = pr
    return out


def check_step(step: Step, text: str) -> dict:
    t = _fold(text)
    parts = [{"id": p.id, "label_ru": p.label_ru,
              "ok": any(_fold(a) in t for a in p.any)} for p in step.parts]
    return {"step": step.id, "parts": parts, "ok": all(p["ok"] for p in parts),
            "missing_ru": [p["label_ru"] for p in parts if not p["ok"]], "words": len(t.split())}


def status(pr: Project, state: Optional[dict], today: date) -> dict:
    """Which step is open today; the next one opens the day after the previous was done."""
    steps = (state or {}).get("steps") or {}
    out, current_found, last_done = [], False, None
    for st in pr.steps:
        rec = steps.get(st.id) or {}
        if rec.get("ok"):
            status_ = "done"
            last_done = date.fromisoformat(rec["at"][:10])
        elif current_found:
            status_ = "later"
        else:
            current_found = True
            status_ = "tomorrow" if last_done and today <= last_done else "open"
        out.append({"id": st.id, "title_ru": st.title_ru, "status": status_})
    done = all(s["status"] == "done" for s in out)
    final = (steps.get(pr.steps[-1].id) or {}).get("text") if done else None
    return {"id": pr.id, "title_ru": pr.title_ru, "product_ru": pr.product_ru, "steps": out,
            "open": next((s["id"] for s in out if s["status"] == "open"), None), "done": done, "product": final}


def ordered(statuses: List[dict]) -> List[dict]:
    """4.5 slice 2: a project in progress first (a step done, not finished), then new ones, finished last;
    file order inside each group (stable sort)."""
    def rank(st: dict) -> int:
        if st["done"]:
            return 2
        return 0 if any(s["status"] == "done" for s in st["steps"]) else 1
    return sorted(statuses, key=rank)


def submit(pr: Project, state: dict, step_id: str, text: str, now: datetime) -> dict:
    """Check and store the learner's text for the open step (in place)."""
    st = status(pr, state, now.date())
    if st["open"] != step_id:
        raise ValueError("step not open")
    step = next(s for s in pr.steps if s.id == step_id)
    res = check_step(step, text)
    state.setdefault("steps", {})[step_id] = {"text": text[:3000], "at": now.isoformat(timespec="seconds"),
                                              "ok": res["ok"]}
    return {**res, "status": status(pr, state, now.date())}
