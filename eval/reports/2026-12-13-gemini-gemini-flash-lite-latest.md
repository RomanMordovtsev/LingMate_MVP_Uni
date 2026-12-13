# Eval 2026-12-13 — gemini / gemini-flash-lite-latest

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 50, answered: 49 (43 with errors, 6 correct). Provider failures: 1 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 88% |
| Category recall | 74% |
| Category precision | 84% |
| Corrected text matches gold | 65% |
| False positives on correct input | 0% |
| Transfer source right | 32% |
| Transfer flagged (gold transfer, detected) | 44% |
| Transfer claimed where gold has none (lower is better) | 14% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.229 / 0.908 / 6.544 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 80% | 100% | 4 | 1 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 100% | 86% | 6 | 0 | 1 |
| lexical | 100% | 36% | 4 | 0 | 7 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 25% | 33% | 1 | 3 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 50% | 67% | 2 | 2 | 1 |
| word_order | 100% | 100% | 1 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-mood-2` gold ['mood']: Cuando llego a casa, te llamaré. → Cuando llegue a casa, te llamaré. [tense_aspect]
- `syn-prep-1` gold ['preposition']: ceno → cenaré [tense_aspect]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar a la ventana? → ¿Me dejas pasar a la ventana? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → lo querría, por favor [register]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: reparación capital → reparación integral [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `syn-lexical-en-devolver` gold ['lexical']: Perdone → Perdona [register]

## Provider failures (not scored)

- `syn-lexical-2`: fallback
