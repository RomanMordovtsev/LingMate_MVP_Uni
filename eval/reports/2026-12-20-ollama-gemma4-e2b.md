# Eval 2026-12-20 — ollama / gemma4:e2b

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 51, answered: 51 (44 with errors, 7 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 34% |
| Category recall | 25% |
| Category precision | 73% |
| Corrected text matches gold | 27% |
| False positives on correct input | 0% |
| Transfer source right | 5% |
| Transfer flagged (gold transfer, detected) | 20% |
| Transfer claimed where gold has none (lower is better) | 0% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 27.022 / 26.499 / 40.576 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | — | 0% | 0 | 0 | 2 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 75% | 43% | 3 | 1 | 4 |
| lexical | 0% | 0% | 0 | 1 | 13 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 40% | 2 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 75% | 75% | 3 | 1 | 1 |
| tense_aspect | — | 0% | 0 | 0 | 3 |
| word_order | 100% | 25% | 1 | 0 | 3 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: máster → máster [spelling_accent]
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-1` gold ['tense_aspect']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: Pienso de mudarme a otro piso. → Estoy pensando en mudarme a otro piso. [preposition]
- `syn-clitic-2` gold ['clitic']: A mi hermana gusta la música. → A mi hermana le gusta la música. [agreement]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-calle` gold ['gender']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: no correction
