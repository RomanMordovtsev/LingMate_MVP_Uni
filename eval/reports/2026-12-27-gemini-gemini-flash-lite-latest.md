# Eval 2026-12-27 — gemini / gemini-flash-lite-latest

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 86% |
| Category recall | 77% |
| Category precision | 85% |
| Corrected text matches gold | 68% |
| False positives on correct input | 10% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 30% |
| Transfer flagged (gold transfer, detected) | 41% |
| Transfer claimed where gold has none (lower is better) | 10% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 1 turns (2%) |
| Latency mean / median / max, s | 1.633 / 1.217 / 7.981 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 80% | 100% | 4 | 1 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 100% | 86% | 6 | 0 | 1 |
| lexical | 75% | 50% | 6 | 2 | 6 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 67% | 2 | 0 | 1 |
| register | 50% | 33% | 1 | 1 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 4 | 0 | 0 |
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
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy acomplejado [lexical]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo podría dar? [register]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]

## Tone issues (docs/persona-yuji.md)

- `syn-lexical-2`: guilt «стыдно»
