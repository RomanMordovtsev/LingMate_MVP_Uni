# Eval 2026-12-13 — ollama / gemma4:e2b

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 50, answered: 50 (44 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 46% |
| Category recall | 32% |
| Category precision | 70% |
| Corrected text matches gold | 34% |
| False positives on correct input | 0% |
| Transfer source right | 5% |
| Transfer flagged (gold transfer, detected) | 11% |
| Transfer claimed where gold has none (lower is better) | 0% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 35.055 / 35.105 / 43.87 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | 100% | 100% | 2 | 0 | 0 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 100% | 50% | 3 | 0 | 3 |
| lexical | 0% | 0% | 0 | 2 | 12 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 40% | 2 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 25% | 1 | 0 | 3 |
| tense_aspect | 100% | 67% | 2 | 0 | 1 |
| word_order | 40% | 50% | 2 | 3 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: Sí, a la cero. → Sí, a cero. [word_order]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [word_order]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: De cosas que son absolutamente no interesantes. → No me interesan las cosas absolutamente. [word_order]
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-2` gold ['clitic']: A mi hermana gusta la música → A mi hermana le gusta la música [agreement]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: no correction
- `syn-lexical-3` gold ['lexical']: Me deja pasar a la ventana? → ¿Me dejas pasar a la ventana? [word_order]
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-spelling-en-direccion` gold ['spelling_accent']: direción → dirección [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: salía a tirar la basura → ibas a tirar la basura [tense_aspect]
- `syn-gender-same-ru-calle` gold ['gender']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: no correction
