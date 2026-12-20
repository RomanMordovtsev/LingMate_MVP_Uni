# Eval 2026-12-20 — gemini / gemini-3.1-flash-lite

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 51, answered: 51 (44 with errors, 7 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 89% |
| Category recall | 82% |
| Category precision | 88% |
| Corrected text matches gold | 64% |
| False positives on correct input | 29% |
| Transfer source right | 35% |
| Transfer flagged (gold transfer, detected) | 44% |
| Transfer claimed where gold has none (lower is better) | 14% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.06 / 1.0 / 5.254 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 100% | 75% | 9 | 0 | 3 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 20% | 33% | 1 | 4 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 100% | 4 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: en la línea → en línea [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → pueden pagar primero [lexical]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente aburridas [word_order]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: Cuando llego → Cuando llegue [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: la ayer → ayer la [word_order]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me dejas pasar a la ventana? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿podrías ayudarme a conseguirlo? [register]
- `syn-clean-cola` gold none: Perdone → Perdona [register]
- `syn-lexical-en-3` gold ['lexical']: comprometer → atraer [lexical]
- `syn-lexical-en-4` gold ['lexical']: presume → dice [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `syn-clean-chaval` gold none: Su → Tu [register]
