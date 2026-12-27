# Eval 2026-12-27 — compat:cf / @cf/google/gemma-4-26b-a4b-it — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 58 (40 with errors, 18 correct). Provider failures: 5 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 85% |
| Category recall | 80% |
| Category precision | 94% |
| Corrected text matches gold | 65% |
| False positives on correct input | 0% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 0% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 50% |
| Transfer flagged (gold transfer, detected) | 69% |
| Transfer claimed where gold has none (lower is better) | 17% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 39.68 / 37.641 / 59.811 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 67% | 2 | 1 | 1 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 83% | 5 | 0 | 1 |
| lexical | 89% | 73% | 8 | 1 | 3 |
| mood | 100% | 100% | 4 | 0 | 0 |
| preposition | 100% | 100% | 3 | 0 | 0 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 2 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 67% | 2 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: pagar primeros → pagar primero [lexical]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: son absolutamente no interesantes → no son absolutamente interesantes [word_order]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad. → Busco un piso cerca de la universidad. [article]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: un muy bueno profesor → un muy buen profesor [lexical]
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Tengo vergüenza / Me siento avergonzado [lexical]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿Podría dármelo? [register]
- `syn-lexical-en-3` gold ['lexical']: comprometer a la audiencia → captar la atención de la audiencia [lexical]
- `syn-lexical-ru-overhaul` gold ['lexical']: una reparación capital → una reparación importante [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-matematica` gold ['gender']: El matemática es → Las matemáticas son [agreement]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction

## Provider failures (not scored)

- `roman-2026-10-compliment`: fallback
- `roman-2026-11-14-lift`: fallback
- `syn-clitic-1`: fallback
- `syn-clean-cola`: fallback
- `syn-spelling-en-direccion`: fallback
