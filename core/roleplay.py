"""Role-play hand-off of a curriculum lesson (roadmap C.3, slice 3). Pure, no LLM, no I/O except
loading `curriculum/<lang>/roleplay/<unit-id>.yaml`.

After input (slice 2) and controlled practice (slice 1) the learner uses the unit's forms in a
task with Yuji playing a role. One file per unit:
- the task: roles, setting (``{city}`` is filled from the learner's profile), a non-linguistic
  outcome the model checks to finish (morphosyntax §4, syllabus-design §3), facts only the role
  knows (information gap, morphosyntax §3), register tú/usted;
- the pre-task: goal in the learner's L1, 3–6 of the unit's chunks, one form tip — the grammar
  point closest to the learner's own error log (morphosyntax §5: brief pre-task focus on form);
- targets: surface patterns of the unit's forms. They are matched in the learner's messages
  without an LLM (accent / case / punctuation-insensitive), so the post-task can say which forms
  were used in free production and which were not yet (sla §6: progress is measured on free
  production; this is evidence for C.4, not a verdict — correctness comes from the error log).

The lesson dict built here has the shape of `core.scenarios.SCENARIOS` entries, so the existing
`/api/lesson/message` turn (prompt, corrections, error log) runs it unchanged.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional

import yaml
from pydantic import BaseModel, ConfigDict, Field

from core import pretask
from core.curriculum import CURRICULUM_DIR, Unit
from core.mastery import CATEGORY_RU
from core.profile import Goal
from core.pedagogy.l1_maps import fold

SCENARIO_PREFIX = "unit:"
_PUNCT = str.maketrans("", "", "¿¡?!.,;:«»\"()…")


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z0-9_]+$")
    grammar: str                       # grammar point id of the unit
    label: str = Field(min_length=2)   # shown to the learner, target language
    patterns: List[str] = Field(min_length=1)


class Variant(BaseModel):
    """4.3: the same task for another learner goal (e.g. `planning_move`: a call from abroad before
    the move). Replaces the task framing; `bot_knows` is added to the base facts unless
    `replace_facts`, so the information gap stays."""
    model_config = ConfigDict(extra="forbid")
    label_ru: str = Field(min_length=3)        # shown on the pre-task card
    learner_role_ru: str = Field(min_length=5)
    setting: str = Field(min_length=10)        # may contain {city}
    goal_ru: str = Field(min_length=10)
    outcome: str = Field(min_length=10)
    opening: Optional[str] = None
    bot_role: Optional[str] = None
    bot_knows: List[str] = []
    replace_facts: bool = False


class RoleplaySet(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: str
    bot_role: str = Field(min_length=3)        # target language, who Yuji plays
    learner_role_ru: str = Field(min_length=5)
    setting: str = Field(min_length=10)        # target language; may contain {city}
    default_city: str = Field(min_length=2)
    address: Literal["tu", "usted", "mixed"]
    goal_ru: str = Field(min_length=10)
    outcome: str = Field(min_length=10)        # target language / English, for the model
    bot_knows: List[str] = Field(min_length=1)  # information gap: facts the learner must find out
    opening: str = Field(min_length=3)         # Yuji's first line in role
    chunks: List[str] = Field(min_length=3, max_length=6)  # exact `es` of unit chunks
    targets: List[Target] = Field(min_length=2)
    variants: Dict[Goal, Variant] = {}   # 4.3: by learner goal

    def for_goal(self, goal: Optional[str]) -> "RoleplaySet":
        """The set with the variant for this goal applied (unchanged without one)."""
        v = self.variants.get(goal) if goal else None
        if not v:
            return self
        facts = v.bot_knows if v.replace_facts else self.bot_knows + v.bot_knows
        return self.model_copy(update={
            "learner_role_ru": v.learner_role_ru, "setting": v.setting, "goal_ru": v.goal_ru,
            "outcome": v.outcome, "opening": v.opening or self.opening, "bot_role": v.bot_role or self.bot_role,
            "bot_knows": facts})


class RoleplayError(ValueError):
    pass


def _norm(text: str) -> str:
    return " " + " ".join(fold(text or "").translate(_PUNCT).split()) + " "


def validate_set(rp: RoleplaySet, unit: Unit) -> RoleplaySet:
    grammar = {g.id for g in unit.grammar}
    used = {t.grammar for t in rp.targets}
    if used - grammar:
        raise RoleplayError(f"{rp.unit}: unknown grammar point in targets: {sorted(used - grammar)}")
    if grammar - used:
        raise RoleplayError(f"{rp.unit}: grammar points without a target: {sorted(grammar - used)}")
    ids = [t.id for t in rp.targets]
    if len(set(ids)) != len(ids):
        raise RoleplayError(f"{rp.unit}: duplicate target ids")
    unit_chunks = {c.es for c in unit.chunks}
    missing = [c for c in rp.chunks if c not in unit_chunks]
    if missing:
        raise RoleplayError(f"{rp.unit}: chunks not in the unit: {missing}")
    for t in rp.targets:
        for p in t.patterns:
            if _norm(p).strip() != " ".join(p.split()) or not p.strip():
                raise RoleplayError(f"{rp.unit}: pattern «{p}» must be lower case, no accents or punctuation")
    # Every target must be reachable from at least one of the unit's own examples / chunks.
    corpus = [c.es for c in unit.chunks] + [e for g in unit.grammar for e in g.examples]
    dead = [t.id for t in rp.targets if not any(targets_in(s, [t]) for s in corpus)]
    if dead:
        raise RoleplayError(f"{rp.unit}: targets never matched by the unit's chunks/examples: {dead}")
    return rp


def targets_in(message: str, targets: Iterable[Target]) -> List[str]:
    """Target ids whose pattern occurs in the message (whole words; accents, case, punctuation ignored)."""
    text = _norm(message)
    return [t.id for t in targets if any(f" {p} " in text for p in t.patterns)]


def load_set(language: str, unit: Unit, root: Path = CURRICULUM_DIR) -> Optional[RoleplaySet]:
    path = root / language / "roleplay" / f"{unit.id}.yaml"
    if not path.is_file():
        return None
    try:
        rp = RoleplaySet.model_validate(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    except ValueError as e:
        raise RoleplayError(f"{path.name}: {e}") from e
    if rp.unit != unit.id:
        raise RoleplayError(f"{path.name}: unit {rp.unit} != {unit.id}")
    return validate_set(rp, unit)


@lru_cache(maxsize=32)
def roleplay_for(language: str, unit_id: str) -> Optional[RoleplaySet]:
    from core.curriculum import get_unit
    unit = get_unit(language, unit_id)
    return load_set(language, unit) if unit else None


def focus_tip(unit: Unit, error_entries: Iterable[dict] = (), now: Optional[datetime] = None) -> dict:
    """One pre-task form tip (morphosyntax §5, roadmap 3.3): the grammar point whose error categories
    weigh most in the learner's own log (`core.pretask`: free production > drill slips, recent > old,
    persistent first, this target language only), with one of their sentences as the example;
    without a relevant history, the unit's first grammar point."""
    cats = [c for g in unit.grammar for c in g.error_categories]
    scored = pretask.score_categories(pretask.relevant_entries(error_entries, unit.language), now=now,
                                      categories=cats)
    best, best_score = unit.grammar[0], 0.0
    for g in unit.grammar:
        s = sum(scored[c]["score"] for c in set(g.error_categories) if c in scored)
        if s > best_score:
            best, best_score = g, s
    tip = {"grammar": best.id, "label_ru": best.label_ru, "tip_ru": best.tip_ru,
           "from_errors": best_score >= pretask.MIN_SCORE}
    if tip["from_errors"]:
        top = max((scored[c] for c in best.error_categories if c in scored), key=lambda c: c["score"])
        tip.update({"category": top["category"], "category_ru": CATEGORY_RU.get(top["category"], top["category"]),
                    "persistent": top["persistent"], "example": top["example"],
                    "reason_ru": pretask.reason_ru(top)})
    return tip


def city_for(rp: RoleplaySet, settings: Optional[dict]) -> str:
    return ((settings or {}).get("city") or "").strip() or rp.default_city


def build_lesson(rp: RoleplaySet, unit: Unit, settings: Optional[dict] = None,
                 error_entries: Iterable[dict] = ()) -> dict:
    """Lesson dict in the SCENARIOS shape (+ unit fields) for the existing lesson turn.
    The learner's goal picks a task variant (4.3), e.g. a call from abroad when planning a move."""
    goal = (settings or {}).get("goal")
    variant = rp.variants.get(goal) if goal else None
    rp = rp.for_goal(goal)
    city = city_for(rp, settings)
    tip = focus_tip(unit, error_entries)
    chunk_ru = {c.es: c.ru for c in unit.chunks}
    register = {"tu": "Use tú with the learner.", "usted": "Use usted with the learner (and expect usted).",
                "mixed": "Start with usted; switch to tú only if the learner does."}[rp.address]
    return {
        "scenario_id": SCENARIO_PREFIX + unit.id,
        "unit_id": unit.id,
        "title": unit.title_target,
        "target_language": unit.language,
        "goal": rp.goal_ru,
        "learner_role_ru": rp.learner_role_ru,
        "situation": rp.setting.replace("{city}", city),
        "example_dialogue": [{"speaker": rp.bot_role, "text": rp.opening}],
        "key_phrases": [{"phrase": c, "meaning": chunk_ru.get(c, ""), "example": c} for c in rp.chunks],
        "outcome": rp.outcome,
        "teacher_notes": (
            f"You play: {rp.bot_role}. Variant {unit.variant}. {register} "
            f"Task outcome (set should_finish only when it is reached or the learner closes): {rp.outcome} "
            f"Facts only you know — reveal them only when the learner asks: {' '.join(rp.bot_knows)} "
            f"Give the learner natural chances to use: {', '.join(t.label for t in rp.targets)}. "
            "Do not hand them the forms; if they avoid a form, ask a question that needs it."
            + pretask.focus_note(tip)),
        "form_tip": tip,
        "targets": [{"id": t.id, "label": t.label, "grammar": t.grammar} for t in rp.targets],
        "targets_used": [],
        "turns": 0,
        **({"variant": goal, "variant_ru": variant.label_ru} if variant else {}),
    }


def public_intro(lesson: dict) -> dict:
    """Pre-task card for the client (no teacher notes / hidden facts)."""
    keys = ("scenario_id", "unit_id", "title", "goal", "learner_role_ru", "situation", "example_dialogue", "key_phrases",
            "form_tip", "targets", "variant", "variant_ru")
    return {k: lesson[k] for k in keys if k in lesson}


def is_unit_lesson(lesson: Optional[dict]) -> bool:
    return bool(lesson and str(lesson.get("scenario_id", "")).startswith(SCENARIO_PREFIX))


def track(lesson: dict, message: str) -> List[str]:
    """Update the lesson in place with the targets used in this learner message; returns new ids."""
    rp = roleplay_for(lesson.get("target_language", "es"), lesson["unit_id"])
    hits = targets_in(message, rp.targets) if rp else []
    new = [h for h in hits if h not in lesson["targets_used"]]
    lesson["targets_used"] = lesson["targets_used"] + new
    lesson["turns"] = lesson.get("turns", 0) + 1
    return new


def summarize(lesson: dict, finished: bool) -> dict:
    used = set(lesson.get("targets_used", []))
    targets = lesson.get("targets", [])
    return {
        "unit": lesson["unit_id"],
        "turns": lesson.get("turns", 0),
        "outcome_reached": bool(finished),
        "used": [t for t in targets if t["id"] in used],
        "not_yet": [t for t in targets if t["id"] not in used],
        "status": "roleplayed" if finished else "tried",
        "next_ru": ("Ты сам использовал все формы урока — отлично!"
                    if used and len(used) == len(targets) else
                    "В следующий раз попробуй вставить в разговор и остальные формы урока."),
    }


def record(summary: dict, now: Optional[datetime] = None) -> dict:
    return {"turns": summary["turns"], "outcome_reached": summary["outcome_reached"],
            "used": [t["id"] for t in summary["used"]], "not_yet": [t["id"] for t in summary["not_yet"]],
            "status": summary["status"],
            "at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds")}
