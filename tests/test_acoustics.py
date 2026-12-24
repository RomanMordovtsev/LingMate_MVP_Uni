"""Vowel production feedback (roadmap 6.2 slice 1): norms, comparison, measurement on synthetic vowels."""
import io
import math
import wave

import pytest

from core import acoustics

SR = 16000


def _synth(f1, f2, f3=None, f0=120, dur=0.6, silence=0.2):
    """A vowel-like sound: impulse train at f0 through five formant resonators (Klatt-style cascade)."""
    np = pytest.importorskip("numpy")
    f3 = f3 or max(2600, f2 + 800)
    n = int(SR * dur)
    src = np.zeros(n)
    src[:: int(SR / f0)] = 1.0
    out = src
    for _ in range(2):   # glottal source tilt (−12 dB/oct), as in a real voice
        y = np.zeros(n)
        for i in range(n):
            y[i] = out[i] + 0.97 * (y[i - 1] if i else 0)
        out = y
    for f, bw in ((f1, 80), (f2, 100), (f3, 150), (3600, 200), (4400, 250)):   # F4, F5 as in real voices
        c = -math.exp(-2 * math.pi * bw / SR)
        b = 2 * math.exp(-math.pi * bw / SR) * math.cos(2 * math.pi * f / SR)
        a = 1 - b - c
        y = np.zeros(n)
        for i in range(n):
            y[i] = a * out[i] + b * (y[i - 1] if i else 0) + c * (y[i - 2] if i > 1 else 0)
        out = y
    out = out / np.max(np.abs(out)) * 0.8 * np.hanning(n) ** 0.1
    pad = np.zeros(int(SR * silence))
    pcm = (np.concatenate([pad, out, pad]) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return buf.getvalue()


def test_norms_are_the_published_table():
    assert acoustics.NORMS["low"]["a"] == (658, 1.022, 1389, 1.041)
    assert acoustics.NORMS["high"]["i"] == (400, 1.090, 2560, 1.064)
    for voice in acoustics.NORMS.values():          # vowel triangle: i highest F2, a highest F1, u lowest F2
        assert max(voice, key=lambda v: voice[v][2]) == "i"
        assert max(voice, key=lambda v: voice[v][0]) == "a"
        assert min(voice, key=lambda v: voice[v][2]) == "u"


def test_compare_at_the_norm_and_off_it():
    ok = acoustics.compare(464, 1832, "e")
    assert ok["close"] and ok["score"] == 100 and ok["sounds_like"] == "e"
    # Russian-like reduced / centralised unstressed o (phonetics §3): F2 too high, sounds like «a»
    off = acoustics.compare(640, 1350, "o")
    assert not off["close"] and off["sounds_like"] == "a" and "«a»" in off["tip_ru"]
    assert "Рот слишком открыт" in off["tip_ru"] or "назад" in off["tip_ru"]
    front = acoustics.compare(488, 1500, "o")
    assert "назад" in front["tip_ru"] and "округли губы" in front["tip_ru"]
    with pytest.raises(ValueError):
        acoustics.compare(500, 1500, "y")


def test_female_norms_used_for_a_high_voice():
    assert acoustics.compare(801, 1691, "a", "high")["close"]
    assert not acoustics.compare(801, 1691, "a", "low")["close"]


@pytest.mark.skipif(not acoustics.available(), reason="Parselmouth not installed")
@pytest.mark.parametrize("voice,f0", [("low", 120), ("high", 210)])
@pytest.mark.parametrize("vowel", list(acoustics.VOWELS))
def test_measure_synthetic_vowels(vowel, voice, f0):
    f1, _, f2, _ = acoustics.NORMS[voice][vowel]
    wav = _synth(f1, f2, f0=f0)
    m = acoustics.measure(wav, voice)
    assert m and abs(m["f1"] / f1 - 1) < 0.08 and abs(m["f2"] / f2 - 1) < 0.08
    assert 0.4 < m["duration"] < 0.7
    res = acoustics.analyse(wav, vowel, voice)
    assert res["ok"] and res["sounds_like"] == vowel and res["close"]


@pytest.mark.skipif(not acoustics.available(), reason="Parselmouth not installed")
def test_silence_is_not_measured():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(b"\x00\x00" * SR)
    res = acoustics.analyse(buf.getvalue(), "a")
    assert res["ok"] is False and res["reason_ru"]


@pytest.mark.skipif(not acoustics.available(), reason="Parselmouth not installed")
def test_api_vowel_analysis_stores_nothing(monkeypatch):
    import importlib, os, tempfile
    from fastapi.testclient import TestClient
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tempfile.mkdtemp(), "t.db"))
    import main
    importlib.reload(main)
    c = TestClient(main.app)
    f1, _, f2, _ = acoustics.NORMS["low"]["o"]
    r = c.post("/api/pronunciation/vowel?vowel=o&voice=low", content=_synth(f1, f2),
               headers={"Content-Type": "audio/wav"})
    assert r.status_code == 200 and r.json()["ok"] and r.json()["sounds_like"] == "o"
    assert c.post("/api/pronunciation/vowel?vowel=y", content=b"x").status_code == 400
    assert c.post("/api/pronunciation/vowel?vowel=a", content=b"not a wav").status_code == 400
    assert c.post("/api/pronunciation/vowel?vowel=a", content=b"x" * (acoustics.MAX_BYTES + 1)).status_code == 413


def test_page_chart_uses_the_same_norms():
    import re
    from pathlib import Path
    page = Path(__file__).resolve().parent.parent.joinpath("static", "index.html").read_text(encoding="utf-8")
    for voice, vowels in acoustics.NORMS.items():
        block = re.search(voice + r": \{([^}]*)\}", page[page.index("const VOWEL_NORMS"):]).group(1)
        for v, (f1, _, f2, _) in vowels.items():
            assert f"{v}: [{f1}, {f2}]" in block, (voice, v)
