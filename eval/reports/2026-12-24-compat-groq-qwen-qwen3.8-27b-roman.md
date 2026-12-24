# Eval 2026-12-24 — compat:groq / qwen/qwen3.8-27b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 66% |
| Category recall | 59% |
| Category precision | 81% |
| Corrected text matches gold | 55% |
| False positives on correct input | 16% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 25% |
| … of them: other varieties (4.12) | 33% |
| Transfer source right | 35% |
| Transfer flagged (gold transfer, detected) | 77% |
| Transfer claimed where gold has none (lower is better) | 12% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 5.914 / 1.064 / 51.857 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 67% | 2 | 1 | 1 |
| article | 100% | 100% | 2 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 80% | 67% | 4 | 1 | 2 |
| lexical | 67% | 31% | 4 | 2 | 9 |
| mood | 100% | 50% | 2 | 0 | 2 |
| preposition | 100% | 67% | 2 | 0 | 1 |
| register | 50% | 33% | 1 | 1 | 2 |
| ser_estar | 100% | 50% | 1 | 0 | 1 |
| spelling_accent | 100% | 75% | 3 | 0 | 1 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 100% | 2 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente sin interés [lexical]
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la ayer → encendí la calefacción ayer [clitic]
- `syn-lexical-2` gold ['lexical']: Embarazado → Embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-2` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿me lo puedes dar? [register]
- `syn-mood-3` gold ['mood']: haga → hace [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-calle` gold ['gender']: el calle → la calle [agreement]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: quería volver este billete → quisiera devolver este billete [lexical]
- `var-carro` gold none: el carro → el autobús [lexical]
- `var-voseo` gold none: ¿Vos sabés dónde está la parada? → ¿Sabes dónde está la parada? [register]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
