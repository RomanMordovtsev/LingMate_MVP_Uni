# Eval 2026-12-06 — ollama / gemma4:e2b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 43/43 cases match its target language).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 46% |
| Category recall | 32% |
| Category precision | 71% |
| Corrected text matches gold | 32% |
| False positives on correct input | 0% |
| Transfer source right | 18% |
| Transfer flagged (gold transfer, detected) | 71% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 1 turns (2%) |
| Latency mean / median / max, s | 30.644 / 29.811 / 40.496 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | 100% | 50% | 1 | 0 | 1 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 50% | 33% | 1 | 1 | 2 |
| lexical | 50% | 10% | 1 | 1 | 9 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 25% | 1 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 75% | 3 | 0 | 1 |
| tense_aspect | 50% | 67% | 2 | 2 | 1 |
| word_order | 100% | 33% | 1 | 0 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: Sí, a la cero. → Sí, empezar desde cero. [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-article-2` gold ['article']: Busco piso cerca de universidad → Busco un piso cerca de la universidad [article]
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: Cuando llego a casa, te llamaré. → Cuando llegue a casa, te llamaré. [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la ayer → encendí la calefacción ayer [word_order]
- `syn-clitic-2` gold ['clitic']: A mi hermana gusta la música → A mi hermana le gusta la música [agreement]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: incluso si haga cero grados fuera → incluso si hace cero grados fuera [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: salía a tirar la basura → salí a sacar la basura [tense_aspect]

## Tone issues (docs/persona-yuji.md)

- `syn-serestar-2`: condescending «es facil»
