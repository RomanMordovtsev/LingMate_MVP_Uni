# Eval 2026-12-06 — languagetool / public

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 43, answered: 43 (37 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 22% |
| Category recall | 16% |
| Category precision | 75% |
| Corrected text matches gold | 8% |
| False positives on correct input | 0% |
| Transfer source right | 0% |
| Transfer flagged (gold transfer, detected) | 0% |
| transfer_source filled when flagged | — |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 3.424 / 3.498 / 3.58 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 50% | 25% | 1 | 1 | 3 |
| article | — | 0% | 0 | 0 | 2 |
| clitic | — | 0% | 0 | 0 | 2 |
| gender | 67% | 50% | 2 | 1 | 2 |
| lexical | — | 0% | 0 | 0 | 10 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | — | 0% | 0 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 75% | 3 | 0 | 1 |
| tense_aspect | — | 0% | 0 | 0 | 3 |
| word_order | — | 0% | 0 | 0 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: Gracias, me esfuerzo practicar lo más possible. → Gracias, me esfuerzo practicar lo más posible. [spelling_accent]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: Soy estudiante de la máster en Vitoria. → Soy estudiante de el máster en Vitoria. [gender]
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-agreement-1` gold ['agreement']: no correction
- `syn-agreement-2` gold ['agreement', 'article']: Las clases de la máster son interesante. → Las clases de el máster son interesante. [gender]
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
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-2` gold ['spelling_accent']: Donde esta la estacion de autobuses? → ¿Donde está la estación de autobuses? [spelling_accent]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-spelling-en-direccion` gold ['spelling_accent']: Mi direción es calle Mayor 12, tercero izquierda. → Mi dirección es calle Mayor 12, tercera izquierda. [agreement]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
