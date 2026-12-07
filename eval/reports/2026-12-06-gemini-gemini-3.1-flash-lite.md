# Eval 2026-12-06 — gemini / gemini-3.1-flash-lite

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 86% |
| Category recall | 76% |
| Category precision | 85% |
| Corrected text matches gold | 68% |
| False positives on correct input | 17% |
| Transfer source right | 53% |
| Transfer flagged (gold transfer, detected) | 94% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.74 / 1.144 / 14.167 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 75% | 3 | 0 | 1 |
| lexical | 86% | 60% | 6 | 1 | 4 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 100% | 3 | 0 | 0 |
| register | 33% | 33% | 1 | 2 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 67% | 67% | 2 | 1 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → pueden pagar primero [word_order]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno → buen [lexical]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar...? → ¿Me dejas pasar...? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿podría dármelo? [register]
- `syn-clean-cola` gold none: Perdone → Perdona [register]
- `syn-lexical-en-4` gold ['lexical']: presume → presume [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
