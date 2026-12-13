# Eval 2026-12-13 — ollama / aya-expanse:8b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 50/50 cases match its target language).

Cases: 50, answered: 50 (44 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 0% |
| Category recall | 0% |
| Category precision | — |
| Corrected text matches gold | 0% |
| False positives on correct input | 0% |
| Transfer source right | 0% |
| Transfer flagged (gold transfer, detected) | — |
| Transfer claimed where gold has none (lower is better) | — |
| transfer_source filled when flagged | — |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 28.191 / 27.419 / 41.295 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | — | 0% | 0 | 0 | 4 |
| article | — | 0% | 0 | 0 | 3 |
| clitic | — | 0% | 0 | 0 | 2 |
| gender | — | 0% | 0 | 0 | 7 |
| lexical | — | 0% | 0 | 0 | 13 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | — | 0% | 0 | 0 | 5 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | — | 0% | 0 | 0 | 5 |
| tense_aspect | — | 0% | 0 | 0 | 3 |
| word_order | — | 0% | 0 | 0 | 4 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: no correction
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: no correction
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-gender-2` gold ['gender']: no correction
- `syn-agreement-1` gold ['agreement']: no correction
- `syn-agreement-2` gold ['agreement', 'article']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-1` gold ['tense_aspect']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: no correction
- `syn-clitic-2` gold ['clitic']: no correction
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-accent-2` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-spelling-en-direccion` gold ['spelling_accent']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-matematica` gold ['gender']: no correction
- `syn-gender-same-ru-calle` gold ['gender']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: no correction
- `syn-preposition-ru-miedo` gold ['preposition']: no correction
