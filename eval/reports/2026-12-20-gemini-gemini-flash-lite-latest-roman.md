# Eval 2026-12-20 — gemini / gemini-flash-lite-latest — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 51/51 cases match its target language).

Cases: 51, answered: 51 (44 with errors, 7 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 84% |
| Category recall | 77% |
| Category precision | 92% |
| Corrected text matches gold | 66% |
| False positives on correct input | 0% |
| Transfer source right | 50% |
| Transfer flagged (gold transfer, detected) | 59% |
| Transfer claimed where gold has none (lower is better) | 15% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.651 / 1.141 / 12.793 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 75% | 75% | 3 | 1 | 1 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 86% | 86% | 6 | 1 | 1 |
| lexical | 100% | 54% | 7 | 0 | 6 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 75% | 75% | 3 | 1 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 100% | 67% | 2 | 0 | 1 |
| word_order | 100% | 100% | 1 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [gender]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿me lo puede dar? [register]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para captar la atención de la audiencia [lexical]
- `syn-lexical-en-4` gold ['lexical']: presume que → presume de que [preposition]
- `syn-lexical-ru-overhaul` gold ['lexical']: reparación capital → reparación importante [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
