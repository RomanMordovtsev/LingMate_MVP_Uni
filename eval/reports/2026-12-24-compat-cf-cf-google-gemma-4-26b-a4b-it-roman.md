# Eval 2026-12-24 — compat:cf / @cf/google/gemma-4-26b-a4b-it — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 56 (39 with errors, 17 correct). Provider failures: 7 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 85% |
| Category recall | 85% |
| Category precision | 100% |
| Corrected text matches gold | 69% |
| False positives on correct input | 0% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 0% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 59% |
| Transfer flagged (gold transfer, detected) | 80% |
| Transfer claimed where gold has none (lower is better) | 22% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 37.243 / 36.685 / 59.904 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 100% | 70% | 7 | 0 | 3 |
| mood | 100% | 100% | 4 | 0 | 0 |
| preposition | 100% | 100% | 3 | 0 | 0 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 2 | 0 | 0 |
| tense_aspect | — | 0% | 0 | 0 | 2 |
| word_order | 100% | 100% | 3 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: son absolutamente no interesantes → no son absolutamente interesantes [word_order]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad → Busco un piso cerca de la universidad [article]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿me lo puede dar? [register]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia → Para captar la atención de la audiencia [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction

## Provider failures (not scored)

- `roman-2026-10-compliment`: fallback
- `roman-2026-11-14-lift`: fallback
- `syn-agreement-2`: fallback
- `syn-tense-1`: fallback
- `syn-spelling-en-direccion`: fallback
- `var-regalas`: fallback
- `asr-vale`: fallback
