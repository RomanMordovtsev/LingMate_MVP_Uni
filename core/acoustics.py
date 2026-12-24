"""Vowel production feedback (roadmap 6.2, slice 1; approved by Roman 2026-11-20: Praat via Parselmouth).

phonetics §5 (Ladefoged & Johnson ch. 8): vowels are measured by their first two formants (F1 ≈ how
open the mouth / how low the tongue, F2 ≈ how far front the tongue is, lowered by lip rounding) and
duration. The learner records one Spanish vowel (or a word with it) in the browser; the server
measures F1 / F2 over the middle of the voiced part and compares them with native Iberian Spanish
norms, then gives one articulatory tip. Goal: intelligibility, not a perfect native score (phonetics §4).

Native reference: Chládková, Escudero & Boersma (2011), J. Acoust. Soc. Am. 130(1), 416–428,
Table I (p. 421): 10 male + 10 female young monolingual speakers from Madrid, CVCV nonsense words in
isolation and in a carrier sentence, geometric means over speakers collapsed over consonant contexts;
the spread is the between-speaker SD as a factor. `voice` picks the male ("low") or female ("high")
norms — a voice-range choice, not a question about gender.

Privacy (5.5): the audio is analysed in memory and discarded; nothing is stored.
The Parselmouth import is lazy, so the rest of the app runs without it (`available()`).
"""
from __future__ import annotations

import math
import tempfile
from typing import Dict, Optional, Tuple

VOWELS = ("a", "e", "i", "o", "u")
SOURCE = "Chládková, Escudero & Boersma 2011, JASA 130(1), Table I (Madrid)"

# vowel: (F1 mean, F1 SD factor, F2 mean, F2 SD factor), Hz
NORMS: Dict[str, Dict[str, Tuple[float, float, float, float]]] = {
    "low": {   # male speakers
        "a": (658, 1.022, 1389, 1.041), "e": (464, 1.030, 1832, 1.039), "i": (327, 1.073, 2195, 1.045),
        "o": (488, 1.039, 1003, 1.036), "u": (361, 1.053, 799, 1.051)},
    "high": {  # female speakers
        "a": (801, 1.040, 1691, 1.059), "e": (531, 1.077, 2159, 1.066), "i": (400, 1.090, 2560, 1.064),
        "o": (568, 1.071, 1155, 1.072), "u": (431, 1.064, 921, 1.057)},
}
CEILING = {"low": 5000.0, "high": 5500.0}   # Praat's usual formant ceiling for adult male / female voices
# A learner's vowel is "close to native" within this many between-speaker SDs. The SDs above are small
# (2–9 %) because they are between speaker means; single tokens and phone microphones spread more,
# so the band is wide on purpose (intelligibility goal).
CLOSE_SD = 3.0
MIN_VOICED = 0.08    # s; shorter = not enough vowel to measure
MAX_BYTES = 1_000_000   # ≈ 30 s of 16 kHz mono WAV; a vowel or a word needs 1–3 s

TIP_RU = {
    ("f1", "high"): "Рот слишком открыт для «{v}» — чуть приподними челюсть и язык.",
    ("f1", "low"): "Рот слишком закрыт для «{v}» — открой его чуть больше, опусти челюсть.",
    ("f2", "high"): "Язык слишком впереди для «{v}» — отодвинь его чуть назад{round}.",
    ("f2", "low"): "Язык слишком сзади для «{v}» — продвинь его чуть вперёд{unround}.",
}
ROUND_RU = {"o": " и округли губы", "u": " и сильнее вытяни губы трубочкой"}
UNROUND_RU = {"e": ", губы не округляй", "i": ", губы в улыбку", "a": ", губы не округляй"}


def available() -> bool:
    try:
        import parselmouth  # noqa: F401
        return True
    except ImportError:
        return False


def _z(value: float, mean: float, factor: float) -> float:
    """Distance from the norm in between-speaker SDs, on a log scale (the norms are geometric)."""
    return math.log(value / mean) / math.log(factor)


def nearest(f1: float, f2: float, voice: str) -> str:
    """The Spanish vowel whose norm is closest (log-frequency distance)."""
    return min(VOWELS, key=lambda v: math.log(f1 / NORMS[voice][v][0]) ** 2 + math.log(f2 / NORMS[voice][v][2]) ** 2)


def compare(f1: float, f2: float, vowel: str, voice: str = "low") -> dict:
    """Pure: the learner's F1 / F2 against the native norm of `vowel` → closeness and one tip."""
    if vowel not in VOWELS or voice not in NORMS:
        raise ValueError("unknown vowel or voice")
    m1, s1, m2, s2 = NORMS[voice][vowel]
    z1, z2 = _z(f1, m1, s1), _z(f2, m2, s2)
    close = abs(z1) <= CLOSE_SD and abs(z2) <= CLOSE_SD
    # a 0–100 «how close» score: 100 at the norm, 0 at 2 × CLOSE_SD on the worse axis
    score = max(0, round(100 * (1 - max(abs(z1), abs(z2)) / (2 * CLOSE_SD))))
    out = {"vowel": vowel, "voice": voice, "f1": round(f1), "f2": round(f2),
           "native": {"f1": m1, "f2": m2}, "z": {"f1": round(z1, 1), "f2": round(z2, 1)},
           "score": score, "close": close, "sounds_like": nearest(f1, f2, voice), "source": SOURCE}
    if close:
        out["tip_ru"] = f"Хорошо! «{vowel}» звучит близко к носителю."
        return out
    axis, z = ("f1", z1) if abs(z1) >= abs(z2) else ("f2", z2)
    out["tip_ru"] = TIP_RU[(axis, "high" if z > 0 else "low")].format(
        v=vowel, round=ROUND_RU.get(vowel, ""), unround=UNROUND_RU.get(vowel, ""))
    if out["sounds_like"] != vowel:
        out["tip_ru"] += f" Сейчас больше похоже на «{out['sounds_like']}»."
    return out


def measure(wav: bytes, voice: str = "low") -> Optional[dict]:
    """F1 / F2 (Hz, mean over the middle half of the voiced part) and the voiced duration of a WAV
    recording; None when there is not enough voiced sound. Needs Parselmouth."""
    import numpy as np
    import parselmouth

    with tempfile.NamedTemporaryFile(suffix=".wav") as f:   # Parselmouth reads files; deleted on close
        f.write(wav)
        f.flush()
        snd = parselmouth.Sound(f.name)
    if snd.n_channels > 1:
        snd = snd.convert_to_mono()
    pitch = snd.to_pitch(time_step=0.01)
    freq = pitch.selected_array["frequency"]
    times = pitch.xs()
    voiced = times[freq > 0]
    if len(voiced) < 2 or voiced[-1] - voiced[0] < MIN_VOICED:
        return None
    start, end = voiced[0], voiced[-1]
    a, b = start + (end - start) / 4, end - (end - start) / 4
    formant = snd.to_formant_burg(time_step=0.01, max_number_of_formants=5, maximum_formant=CEILING[voice])
    f1s, f2s = [], []
    for t in np.arange(a, b, 0.01):
        f1, f2 = formant.get_value_at_time(1, t), formant.get_value_at_time(2, t)
        if not (math.isnan(f1) or math.isnan(f2)):
            f1s.append(f1)
            f2s.append(f2)
    if len(f1s) < 3:
        return None
    return {"f1": float(np.median(f1s)), "f2": float(np.median(f2s)), "duration": round(end - start, 3)}


def analyse(wav: bytes, vowel: str, voice: str = "low") -> dict:
    """Measure + compare; `{"ok": False, "reason_ru"}` when nothing could be measured."""
    m = measure(wav, voice)
    if m is None:
        return {"ok": False, "vowel": vowel,
                "reason_ru": "Не расслышал гласную — запиши ещё раз: протяни её примерно полсекунды, ближе к микрофону."}
    return {"ok": True, "duration": m["duration"], **compare(m["f1"], m["f2"], vowel, voice)}
