# Eval 2026-12-24 — compat:nvidia / z-ai/glm-5.3-flash — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 8 (5 with errors, 3 correct). Provider failures: 55 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 80% |
| Category recall | 60% |
| Category precision | 75% |
| Corrected text matches gold | 60% |
| False positives on correct input | 0% |
| Transfer source right | 0% |
| Transfer flagged (gold transfer, detected) | 0% |
| Transfer claimed where gold has none (lower is better) | 0% |
| transfer_source filled when flagged | — |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 137.496 / 161.344 / 171.372 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 0% | — | 0 | 1 | 0 |
| gender | — | 0% | 0 | 0 | 1 |
| register | 100% | 50% | 1 | 0 | 1 |
| spelling_accent | 100% | 100% | 1 | 0 | 0 |
| word_order | 100% | 100% | 1 | 0 | 0 |

## Misses

- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿Me lo puede dar, por favor? [register]
- `syn-gender-same-ru-matematica` gold ['gender']: El matemática → Las matemáticas [agreement]

## Provider failures (not scored)

- `roman-2026-10-31-bus`: fallback
- `roman-2026-10-queue`: fallback
- `roman-2026-10-compliment`: fallback
- `roman-2026-11-14-lift`: fallback
- `roman-2026-11-27-checkout`: fallback
- `roman-2026-12-05-boring`: fallback
- `roman-2026-12-05-matematica`: fallback
- `syn-article-1`: fallback
- `syn-article-2`: fallback
- `syn-gender-1`: fallback
- `syn-gender-2`: fallback
- `syn-agreement-1`: fallback
- `syn-agreement-2`: fallback
- `syn-serestar-1`: fallback
- `syn-serestar-2`: fallback
- `syn-tense-1`: fallback
- `syn-tense-2`: fallback
- `syn-mood-1`: fallback
- `syn-mood-2`: fallback
- `syn-prep-1`: fallback
- `syn-prep-2`: fallback
- `syn-clitic-2`: fallback
- `syn-order-1`: fallback
- `syn-order-2`: fallback
- `syn-lexical-1`: fallback
- `syn-lexical-2`: fallback
- `syn-lexical-3`: fallback
- `syn-accent-1`: fallback
- `syn-accent-2`: fallback
- `syn-clean-cola`: fallback
- `syn-clean-calefaccion`: fallback
- `syn-clean-aproveche`: fallback
- `syn-mood-3`: fallback
- `syn-lexical-en-3`: fallback
- `syn-mood-4`: fallback
- `syn-lexical-en-4`: fallback
- `syn-lexical-ru-overhaul`: fallback
- `syn-aspect-ru-basura`: fallback
- `syn-gender-same-ru-calle`: fallback
- `syn-lexical-ru-servilletas`: fallback
- `syn-lexical-en-devolver`: fallback
- `syn-preposition-ru-miedo`: fallback
- `syn-clean-chaval`: fallback
- `var-ustedes`: fallback
- `var-carro`: fallback
- `var-celular`: fallback
- `var-voseo`: fallback
- `var-regalas`: fallback
- `var-tome-hoy`: fallback
- `cs-ru-word`: fallback
- `cs-ru-question`: fallback
- `cs-en-meeting`: fallback
- `cs-en-tired`: fallback
- `asr-cola`: fallback
- `asr-vale`: fallback
