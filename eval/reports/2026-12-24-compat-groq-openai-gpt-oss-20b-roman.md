# Eval 2026-12-24 — compat:groq / openai/gpt-oss-20b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 70% |
| Category recall | 48% |
| Category precision | 60% |
| Corrected text matches gold | 57% |
| False positives on correct input | 21% |
| … of them: voice transcripts (4.13) | 50% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 17% |
| Transfer source right | 25% |
| Transfer flagged (gold transfer, detected) | 57% |
| Transfer claimed where gold has none (lower is better) | 59% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.277 / 1.127 / 6.265 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 100% | 2 | 1 | 0 |
| article | 38% | 100% | 3 | 5 | 0 |
| clitic | 100% | 50% | 1 | 0 | 1 |
| gender | — | 0% | 0 | 0 | 6 |
| lexical | 50% | 42% | 5 | 5 | 7 |
| mood | 100% | 25% | 1 | 0 | 3 |
| preposition | 67% | 40% | 2 | 1 | 3 |
| register | 0% | 0% | 0 | 1 | 3 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 40% | 2 | 0 | 3 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 50% | 2 | 0 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: possible → posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las 0 [article]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: puedes pagar primeros → pueden pagar primero [agreement]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: no correction
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: El matematica → la matemática [article]
- `syn-gender-1` gold ['gender']: no correction
- `syn-gender-2` gold ['gender']: El calefacción → la calefacción [article]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la ayer → encendí la calefacción ayer [lexical]
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-3` gold ['lexical']: a la ventana → por la ventana [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: si haga → si hace [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: El piso necesita una reparación capital. → El piso necesita una reparación urgente. [lexical]
- `syn-spelling-en-direccion` gold ['spelling_accent']: tercero izquierda → tercera izquierda [agreement]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-matematica` gold ['gender']: El matemática → La matemática [article]
- `syn-gender-same-ru-calle` gold ['gender']: el calle → la calle [article]
- `var-voseo` gold none: ¿Vos sabés dónde está la parada? → ¿Tú sabes dónde está la parada? [register]
- `cs-en-meeting` gold none: un meeting → una reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]
- `asr-cola` gold none: es que → estoy [lexical]
