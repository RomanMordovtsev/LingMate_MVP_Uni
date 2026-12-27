# Eval 2026-12-27 — gemini / gemini-flash-lite-latest — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 82% |
| Category recall | 77% |
| Category precision | 87% |
| Corrected text matches gold | 68% |
| False positives on correct input | 16% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 17% |
| Transfer source right | 55% |
| Transfer flagged (gold transfer, detected) | 65% |
| Transfer claimed where gold has none (lower is better) | 10% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 2.096 / 1.302 / 8.077 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 75% | 3 | 0 | 1 |
| article | 100% | 50% | 1 | 0 | 1 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 86% | 86% | 6 | 1 | 1 |
| lexical | 70% | 58% | 7 | 3 | 5 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 67% | 67% | 2 | 1 | 1 |
| word_order | 100% | 100% | 2 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-agreement-2` gold ['agreement', 'article']: la máster son interesante → el máster es interesante [gender]
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: ceno → cenaré [tense_aspect]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo podría dar? [register]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `var-carro` gold none: carro → coche [lexical]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]
