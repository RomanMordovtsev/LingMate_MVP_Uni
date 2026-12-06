# Eval 2026-12-06 — gemini / gemini-flash-lite-latest

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 81% |
| Category recall | 73% |
| Category precision | 87% |
| Corrected text matches gold | 62% |
| False positives on correct input | 17% |
| Transfer source right | 41% |
| Transfer flagged (gold transfer, detected) | 86% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 1 turns (2%) |
| Latency mean / median / max, s | 1.277 / 1.004 / 6.393 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 80% | 100% | 4 | 1 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 75% | 3 | 0 | 1 |
| lexical | 100% | 44% | 4 | 0 | 5 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 67% | 67% | 2 | 1 | 1 |
| register | 50% | 33% | 1 | 1 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 100% | 2 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: No estoy en la línea. → No estoy en línea. [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: ceno → cenaré [tense_aspect]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me deja pasar hacia la ventana? [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → necesito solicitarlo [register]
- `syn-clean-cola` gold none: Perdone → Perdona [register]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction

## Tone issues (docs/persona-yuji.md)

- `syn-lexical-2`: guilt «стыдно»
