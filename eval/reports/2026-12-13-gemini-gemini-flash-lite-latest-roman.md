# Eval 2026-12-13 — gemini / gemini-flash-lite-latest — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 50/50 cases match its target language).

Cases: 50, answered: 50 (44 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 84% |
| Category recall | 75% |
| Category precision | 89% |
| Corrected text matches gold | 64% |
| False positives on correct input | 0% |
| Transfer source right | 35% |
| Transfer flagged (gold transfer, detected) | 47% |
| Transfer claimed where gold has none (lower is better) | 15% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.245 / 1.032 / 6.773 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 80% | 100% | 4 | 1 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 100% | 86% | 6 | 0 | 1 |
| lexical | 100% | 50% | 6 | 0 | 6 |
| mood | 100% | 50% | 2 | 0 | 2 |
| preposition | 75% | 75% | 3 | 1 | 1 |
| register | 50% | 33% | 1 | 1 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 67% | 67% | 2 | 1 | 1 |
| word_order | 100% | 100% | 1 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero [agreement]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿me lo da, por favor? [register]
- `syn-mood-3` gold ['mood']: incluso si haga cero grados → incluso si hacen cero grados [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para captar la atención de la audiencia [lexical]
- `syn-lexical-en-4` gold ['lexical']: presume que → presume de que [preposition]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: Perdone → Perdona [register]
