# Eval 2026-12-06 — gemini / gemini-flash-lite-latest — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 43/43 cases match its target language).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 84% |
| Category recall | 78% |
| Category precision | 94% |
| Corrected text matches gold | 65% |
| False positives on correct input | 0% |
| Transfer source right | 71% |
| Transfer flagged (gold transfer, detected) | 88% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.234 / 1.049 / 6.319 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 75% | 75% | 3 | 1 | 1 |
| article | 100% | 50% | 1 | 0 | 1 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 75% | 75% | 3 | 1 | 1 |
| lexical | 100% | 67% | 6 | 0 | 3 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 100% | 3 | 0 | 0 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 100% | 1 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [agreement]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-agreement-2` gold ['agreement', 'article']: Las clases de la máster son interesante → Las clases del máster son interesantes [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy acomplejado [lexical]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo puede dar? [register]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para conectar con la audiencia [lexical]
- `syn-lexical-en-4` gold ['lexical']: presume que → dice que [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
