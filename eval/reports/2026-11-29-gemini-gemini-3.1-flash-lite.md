# Eval 2026-11-29 — gemini / gemini-3.1-flash-lite

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 42, answered: 42 (36 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 92% |
| Category recall | 78% |
| Category precision | 82% |
| Corrected text matches gold | 72% |
| False positives on correct input | 17% |
| Transfer source right | 50% |
| Transfer flagged (gold transfer, detected) | 88% |
| transfer_source filled when flagged | 100% |
| Latency mean / median / max, s | 10.553 / 1.224 / 186.926 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 75% | 3 | 0 | 1 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 50% | 1 | 0 | 1 |
| gender | 100% | 100% | 3 | 0 | 0 |
| lexical | 67% | 67% | 6 | 3 | 3 |
| mood | 100% | 100% | 4 | 0 | 0 |
| preposition | 50% | 67% | 2 | 2 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 75% | 75% | 3 | 1 | 1 |
| tense_aspect | 100% | 50% | 1 | 0 | 1 |
| word_order | 100% | 33% | 1 | 0 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: esfuerzo practicar lo más possible → me esfuerzo por practicar lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: la cero → las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [agreement]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: la ayer → ayer [lexical]
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno profesor → muy buen profesor [lexical]
- `syn-lexical-3` gold ['lexical']: a la ventana → por la ventana [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿podría dármelo? [register]
- `syn-clean-aproveche` gold none: Que → ¡Qué [spelling_accent]
- `syn-lexical-en-4` gold ['lexical']: presume → presume de [preposition]
