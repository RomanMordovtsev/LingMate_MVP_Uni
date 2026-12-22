# LLM + GECToR 2026-12-20: LLM alone → hybrid (policy "fill")

GECToR alone (bert-es): detection 18%, category recall 18%, text match 16%, false positives 0%, `spelling_accent` recall 50%, `agreement` recall 50%, `gender` recall 57%.

Cells: LLM alone → LLM + GECToR (difference in points; ↑ better). *Filled* = turns where only GECToR gave a correction.

| Model | Profile | Filled | Detection | Category recall | Text match | False positives | `spelling_accent` recall | `agreement` recall | `gender` recall |
|---|---|---|---|---|---|---|---|---|---|
| gemini/gemini-3.1-flash-lite | none | 0 | 89% → 89% (=) | 82% → 82% (=) | 64% → 64% (=) | 29% → 29% (=) | 100% → 100% (=) | 100% → 100% (=) | 100% → 100% (=) |
| gemini/gemini-3.1-flash-lite | roman | 0 | 91% → 91% (=) | 86% → 86% (=) | 73% → 73% (=) | 29% → 29% (=) | 100% → 100% (=) | 100% → 100% (=) | 100% → 100% (=) |
| gemini/gemini-flash-lite-latest | none | 0 | 91% → 91% (=) | 77% → 77% (=) | 70% → 70% (=) | 0% → 0% (=) | 100% → 100% (=) | 75% → 75% (=) | 86% → 86% (=) |
| gemini/gemini-flash-lite-latest | roman | 0 | 84% → 84% (=) | 77% → 77% (=) | 66% → 66% (=) | 0% → 0% (=) | 100% → 100% (=) | 75% → 75% (=) | 86% → 86% (=) |
| ollama/gemma4:e2b | none | 1 | 34% → 36% (+2 ↑) | 25% → 27% (+2 ↑) | 27% → 30% (+2 ↑) | 0% → 0% (=) | 75% → 75% (=) | 50% → 50% (=) | 43% → 57% (+14 ↑) |
| ollama/gemma4:e2b | roman | 2 | 43% → 48% (+4 ↑) | 30% → 34% (+5 ↑) | 25% → 30% (+4 ↑) | 0% → 0% (=) | 25% → 75% (+50 ↑) | 50% → 50% (=) | 57% → 57% (=) |

Watch *False positives*: GECToR also flags correct colloquial turns; a hybrid that gains detection but loses here is not better for the learner.
