# Eval 2026-12-13 — gemini / gemini-3.1-flash-lite

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 50, answered: 50 (44 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 89% |
| Category recall | 82% |
| Category precision | 92% |
| Corrected text matches gold | 73% |
| False positives on correct input | 0% |
| Transfer source right | 35% |
| Transfer flagged (gold transfer, detected) | 39% |
| Transfer claimed where gold has none (lower is better) | 10% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 2.732 / 1.383 / 10.525 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 67% | 2 | 0 | 1 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 91% | 77% | 10 | 1 | 3 |
| mood | 100% | 100% | 4 | 0 | 0 |
| preposition | 100% | 67% | 2 | 0 | 1 |
| register | 33% | 33% | 1 | 2 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 4 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 67% | 2 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → puedes pagar primero [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno profesor → muy buen profesor [lexical]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar...? → ¿Me dejas pasar...? [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿podrías ayudarme? [register]
- `syn-lexical-en-3` gold ['lexical']: comprometer → atraer [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
