# Eval 2026-12-27 — gemini / gemini-3.1-flash-lite — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 82% |
| Category recall | 77% |
| Category precision | 81% |
| Corrected text matches gold | 70% |
| False positives on correct input | 32% |
| … of them: voice transcripts (4.13) | 50% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 33% |
| Transfer source right | 50% |
| Transfer flagged (gold transfer, detected) | 71% |
| Transfer claimed where gold has none (lower is better) | 16% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 7.737 / 1.12 / 304.147 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 50% | 2 | 0 | 2 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 69% | 69% | 9 | 4 | 4 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 67% | 2 | 0 | 1 |
| register | 25% | 33% | 1 | 3 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 80% | 100% | 4 | 1 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 67% | 2 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → puedes pagar primero [register]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-agreement-2` gold ['agreement', 'article']: la máster son interesante → el máster son interesantes [agreement]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno profesor → muy buen profesor [lexical]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo podría dar? [register]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-clean-chaval` gold none: Su → Tu [register]
- `var-ustedes` gold none: Ustedes → Vosotros [register]
- `var-carro` gold none: carro → coche [lexical]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]
- `asr-cola` gold none: no estoy en la cola es que estoy esperando → No estoy en la cola; es que estoy esperando [spelling_accent]
