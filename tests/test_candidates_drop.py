"""eval/model_candidates.txt: the format scripts/pull_candidates.ps1 relies on to remove
dropped models (Roman 2026-12-12: «удаляй»)."""
import re

from eval.run import ROOT

RM = re.compile(r"ollama rm ([^`\s]+)")


def _lines():
    return (ROOT / "model_candidates.txt").read_text(encoding="utf-8").splitlines()


def test_dropped_models_name_their_tag_and_are_not_candidates():
    active = {line.split("#")[0].strip() for line in _lines() if line.split("#")[0].strip()}
    dropped = [RM.findall(line) for line in _lines() if re.match(r"^\s*#\s*(dropped|replaced)", line)]
    assert dropped and all(tags for tags in dropped)            # every drop line names a tag
    tags = {t for ts in dropped for t in ts}
    assert "ministral-3:3b" in tags
    assert not tags & active                                    # never remove a current candidate
