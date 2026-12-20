# Eval 2026-12-20 — gemini / gemini-3.1-flash-lite — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 51/51 cases match its target language).

Cases: 51, answered: 51 (44 with errors, 7 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 91% |
| Category recall | 86% |
| Category precision | 90% |
| Corrected text matches gold | 73% |
| False positives on correct input | 29% |
| Transfer source right | 55% |
| Transfer flagged (gold transfer, detected) | 63% |
| Transfer claimed where gold has none (lower is better) | 19% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.223 / 1.057 / 4.298 |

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
| register | 20% | 33% | 1 | 4 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 4 | 0 | 0 |
| tense_aspect | 100% | 67% | 2 | 0 | 1 |
| word_order | 100% | 100% | 4 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros. Solo tenéis 2 objetos. → puedes pagar primero. Solo tienes 2 artículos. [lexical]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente aburridas [word_order]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-mood-2` gold ['mood']: no correction
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me dejas pasar a la ventana? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿Me lo podría dar, por favor? [register]
- `syn-clean-cola` gold none: Perdone → Perdona [register]
- `syn-lexical-en-3` gold ['lexical']: comprometer → atraer [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `syn-clean-chaval` gold none: Su hermano → Tu hermano [register]
