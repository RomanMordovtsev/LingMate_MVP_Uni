# Eval 2026-12-13 — gemini / gemini-3.1-flash-lite — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 50/50 cases match its target language).

Cases: 50, answered: 50 (44 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 91% |
| Category recall | 84% |
| Category precision | 90% |
| Corrected text matches gold | 68% |
| False positives on correct input | 17% |
| Transfer source right | 50% |
| Transfer flagged (gold transfer, detected) | 58% |
| Transfer claimed where gold has none (lower is better) | 14% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 2.385 / 1.531 / 8.432 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 100% | 75% | 9 | 0 | 3 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 100% | 3 | 0 | 0 |
| register | 25% | 33% | 1 | 3 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 80% | 100% | 4 | 1 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 100% | 4 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → puedes pagar primero [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad. → Busco un piso cerca de la universidad. [article]
- `syn-tense-2` gold ['tense_aspect']: Cuando era niño → Cuando era niño [spelling_accent]
- `syn-mood-2` gold ['mood']: no correction
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me dejas pasar a la ventana? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿podría dármelo? [register]
- `syn-clean-cola` gold none: Perdone → Perdona [register]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para captar la atención de la audiencia [lexical]
- `syn-lexical-en-4` gold ['lexical']: presume → dice [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
