# Eval 2026-12-20 — gemini / gemini-flash-lite-latest

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 51, answered: 50 (43 with errors, 7 correct). Provider failures: 1 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 91% |
| Category recall | 77% |
| Category precision | 85% |
| Corrected text matches gold | 70% |
| False positives on correct input | 0% |
| Transfer source right | 37% |
| Transfer flagged (gold transfer, detected) | 47% |
| Transfer claimed where gold has none (lower is better) | 18% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 0.964 / 0.857 / 6.462 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 75% | 75% | 3 | 1 | 1 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 86% | 86% | 6 | 1 | 1 |
| lexical | 100% | 46% | 5 | 0 | 6 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 75% | 100% | 3 | 1 | 0 |
| register | 33% | 33% | 1 | 2 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 4 | 0 | 0 |
| tense_aspect | 67% | 67% | 2 | 1 | 1 |
| word_order | 100% | 50% | 1 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-mood-2` gold ['mood']: Cuando llego a casa, te llamaré. → Cuando llegue a casa, te llamaré. [tense_aspect]
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno → muy buen [gender]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me deja pasar hacia la ventana? [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → démelo [register]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: presume que → presume que / dice que [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `syn-lexical-en-devolver` gold ['lexical']: Perdone → Perdona [register]

## Provider failures (not scored)

- `syn-lexical-2`: fallback
