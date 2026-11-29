# Eval 2026-11-29 — gemini / gemini-3.1-flash-lite — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 42/42 cases match its target language).

Cases: 42, answered: 42 (36 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 94% |
| Category recall | 89% |
| Category precision | 94% |
| Corrected text matches gold | 72% |
| False positives on correct input | 0% |
| Transfer source right | 75% |
| Transfer flagged (gold transfer, detected) | 94% |
| transfer_source filled when flagged | 100% |
| Latency mean / median / max, s | 12.3 / 2.095 / 179.002 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 100% | 3 | 0 | 0 |
| lexical | 90% | 90% | 9 | 1 | 1 |
| mood | 100% | 100% | 4 | 0 | 0 |
| preposition | 67% | 67% | 2 | 1 | 1 |
| register | 100% | 50% | 1 | 0 | 1 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 75% | 3 | 0 | 1 |
| tense_aspect | 100% | 50% | 1 | 0 | 1 |
| word_order | 100% | 100% | 3 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: Perdona, ¿puedo? → Perdona, ¿puedo pasar? [lexical]
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: esfuerzo practicar lo más possible → me esfuerzo por practicar lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad. → Busco un piso cerca de la universidad. [article]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-lexical-3` gold ['lexical']: a la ventana → por la ventana [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿me podría dar... por favor? [register]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para captar la atención de la audiencia [lexical]
