# LLM + GECToR 2026-12-27: LLM alone → hybrid (policy "fill")

GECToR alone (bert-es): detection 18%, category recall 18%, text match 16%, false positives 10%, `spelling_accent` recall 50%, `agreement` recall 50%, `gender` recall 57%.

Cells: LLM alone → LLM + GECToR (difference in points; ↑ better). *Filled* = turns where only GECToR gave a correction.

| Model | Profile | Filled | Detection | Category recall | Text match | False positives | `spelling_accent` recall | `agreement` recall | `gender` recall |
|---|---|---|---|---|---|---|---|---|---|
| compat:cf/@cf/google/gemma-4-26b-a4b-it | roman | 2 | 85% → 85% (=) | 80% → 80% (=) | 65% → 65% (=) | 0% → 11% (+11 ↓) | 100% → 100% (=) | 67% → 67% (=) | 83% → 83% (=) |
| compat:cohere/command-a-03-2025 | roman | 2 | 77% → 77% (=) | 70% → 70% (=) | 66% → 66% (=) | 5% → 16% (+11 ↓) | 100% → 100% (=) | 33% → 33% (=) | 83% → 83% (=) |
| compat:groq/openai/gpt-oss-120b | roman | 2 | 79% → 79% (=) | 65% → 65% (=) | 65% → 65% (=) | 10% → 21% (+11 ↓) | 75% → 75% (=) | 100% → 100% (=) | 17% → 17% (=) |
| compat:nvidia/qwen/qwen4-35b-a3b | roman | 2 | 84% → 84% (=) | 80% → 80% (=) | 68% → 68% (=) | 0% → 10% (+10 ↓) | 100% → 100% (=) | 67% → 67% (=) | 71% → 71% (=) |
| compat:openrouter/google/gemma-4-31b-it:free | roman | 0 | — → — | — → — | — → — | — → — | — → — | — → — | — → — |
| gemini/gemini-3.1-flash-lite | none | 1 | 86% → 86% (=) | 82% → 82% (=) | 70% → 70% (=) | 26% → 32% (+5 ↓) | 100% → 100% (=) | 100% → 100% (=) | 100% → 100% (=) |
| gemini/gemini-3.1-flash-lite | roman | 1 | 82% → 82% (=) | 77% → 77% (=) | 70% → 70% (=) | 32% → 37% (+5 ↓) | 100% → 100% (=) | 50% → 50% (=) | 100% → 100% (=) |
| gemini/gemini-flash-lite-latest | none | 2 | 86% → 86% (=) | 77% → 77% (=) | 68% → 68% (=) | 10% → 21% (+11 ↓) | 100% → 100% (=) | 100% → 100% (=) | 86% → 86% (=) |
| gemini/gemini-flash-lite-latest | roman | 2 | 82% → 82% (=) | 77% → 77% (=) | 68% → 68% (=) | 16% → 26% (+11 ↓) | 100% → 100% (=) | 75% → 75% (=) | 86% → 86% (=) |
| ollama/gemma4:e2b | none | 3 | 32% → 34% (+2 ↑) | 25% → 27% (+2 ↑) | 25% → 27% (+2 ↑) | 16% → 26% (+11 ↓) | 50% → 50% (=) | 50% → 50% (=) | 43% → 57% (+14 ↑) |
| ollama/gemma4:e2b | roman | 3 | 46% → 49% (+2 ↑) | 28% → 30% (+2 ↑) | 35% → 37% (+2 ↑) | 21% → 32% (+11 ↓) | 0% → 33% (+33 ↑) | 50% → 50% (=) | 71% → 71% (=) |

Watch *False positives*: GECToR also flags correct colloquial turns; a hybrid that gains detection but loses here is not better for the learner.
