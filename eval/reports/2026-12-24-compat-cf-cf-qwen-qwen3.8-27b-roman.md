# Eval 2026-12-24 — compat:cf / @cf/qwen/qwen3.8-27b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 2 (2 with errors, 0 correct). Provider failures: 61 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 50% |
| Category recall | 0% |
| Category precision | 0% |
| Corrected text matches gold | 0% |
| False positives on correct input | — |
| Transfer source right | — |
| Transfer flagged (gold transfer, detected) | — |
| Transfer claimed where gold has none (lower is better) | 100% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 38.068 / 38.068 / 54.831 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| article | 0% | — | 0 | 1 | 0 |
| gender | — | 0% | 0 | 0 | 1 |
| lexical | — | 0% | 0 | 0 | 2 |
| register | — | 0% | 0 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [article]

## Provider failures (not scored)

- `roman-2026-10-queue`: fallback
- `roman-2026-10-compliment`: fallback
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
- `syn-clitic-1`: fallback
- `syn-clitic-2`: fallback
- `syn-order-1`: fallback
- `syn-order-2`: fallback
- `syn-lexical-1`: fallback
- `syn-lexical-2`: fallback
- `syn-lexical-3`: fallback
- `syn-accent-1`: fallback
- `syn-accent-2`: fallback
- `syn-register-1`: fallback
- `syn-register-2`: fallback
- `syn-clean-porfa`: fallback
- `syn-clean-mepones`: fallback
- `syn-clean-cola`: fallback
- `syn-clean-calefaccion`: fallback
- `syn-clean-aproveche`: fallback
- `syn-clean-avena`: fallback
- `syn-mood-3`: fallback
- `syn-lexical-en-3`: fallback
- `syn-mood-4`: fallback
- `syn-lexical-en-4`: fallback
- `syn-lexical-ru-overhaul`: fallback
- `syn-spelling-en-direccion`: fallback
- `syn-aspect-ru-basura`: fallback
- `syn-gender-same-ru-matematica`: fallback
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
