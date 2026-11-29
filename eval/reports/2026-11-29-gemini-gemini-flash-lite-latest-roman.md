# Eval 2026-11-29 — gemini / gemini-flash-lite-latest — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 42/42 cases match its target language).

Cases: 42, answered: 42 (36 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 89% |
| Category recall | 83% |
| Category precision | 94% |
| Corrected text matches gold | 72% |
| False positives on correct input | 0% |
| Transfer source right | 88% |
| Transfer flagged (gold transfer, detected) | 100% |
| transfer_source filled when flagged | 100% |
| Latency mean / median / max, s | 1.018 / 1.002 / 1.344 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 50% | 2 | 0 | 2 |
| article | 100% | 50% | 1 | 0 | 1 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 60% | 100% | 3 | 2 | 0 |
| lexical | 100% | 78% | 7 | 0 | 2 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 100% | 2 | 0 | 0 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 4 | 0 | 0 |
| tense_aspect | 100% | 100% | 2 | 0 | 0 |
| word_order | 100% | 50% | 1 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero horas [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-agreement-2` gold ['agreement', 'article']: la máster son interesante → el máster es interesante [gender]
- `syn-mood-2` gold ['mood']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno → muy buen [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo puede dar? [register]
- `syn-lexical-en-3` gold ['lexical']: comprometer → conectar [lexical]
