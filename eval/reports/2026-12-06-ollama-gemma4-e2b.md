# Eval 2026-12-06 — ollama / gemma4:e2b

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 35% |
| Category recall | 22% |
| Category precision | 62% |
| Corrected text matches gold | 24% |
| False positives on correct input | 0% |
| Transfer source right | 6% |
| Transfer flagged (gold transfer, detected) | 40% |
| transfer_source filled when flagged | 67% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 27.989 / 27.301 / 41.033 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | — | 0% | 0 | 0 | 2 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 50% | 25% | 1 | 1 | 3 |
| lexical | 0% | 0% | 0 | 1 | 10 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 25% | 1 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 50% | 2 | 0 | 2 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 50% | 33% | 1 | 1 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: Sí, a la cero. → Sí, a cero. [word_order]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: llego → llegue [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: Pienso de mudarme a otro piso. → Estoy pensando en mudarme a otro piso. [preposition]
- `syn-clitic-2` gold ['clitic']: gusta → le gusta [agreement]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-accent-2` gold ['spelling_accent']: Donde esta la estacion de autobuses? → Donde está la estación de autobuses? [spelling_accent]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
