# Eval 2026-12-27 — compat:nvidia / qwen/qwen4-35b-a3b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 84% |
| Category recall | 80% |
| Category precision | 95% |
| Corrected text matches gold | 68% |
| False positives on correct input | 0% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 0% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 60% |
| Transfer flagged (gold transfer, detected) | 78% |
| Transfer claimed where gold has none (lower is better) | 37% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 2 turns (3%) |
| Latency mean / median / max, s | 20.968 / 16.156 / 57.645 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 67% | 2 | 0 | 1 |
| article | 50% | 50% | 1 | 1 | 1 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 83% | 71% | 5 | 1 | 2 |
| lexical | 100% | 73% | 8 | 0 | 3 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 100% | 4 | 0 | 0 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 100% | 3 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [agreement]
- `syn-agreement-2` gold ['agreement', 'article']: de la máster → del máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: cenar con pasta → cenar pasta [preposition]
- `syn-prep-2` gold ['preposition']: Pienso de mudarme → Pienso mudarme / Pienso en mudarme [preposition]
- `syn-lexical-3` gold ['lexical']: pasar a la ventana → pasar hasta la ventanilla [lexical]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: Hola, quiero el certificado de empadronamiento, dámelo. → Buenos días, quisiera el certificado de empadronamiento, por favor. [register]
- `syn-lexical-ru-overhaul` gold ['lexical']: una reparación capital → una reparación importante [lexical]
- `syn-spelling-en-direccion` gold ['spelling_accent']: Mi direción es calle Mayor 12 → Mi dirección es la calle Mayor, 12 [spelling_accent]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-calle` gold ['gender']: en el calle Mayor → en la calle Mayor [article]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction

## Tone issues (docs/persona-yuji.md)

- `syn-clean-calefaccion`: condescending «es facil»
- `cs-en-tired`: condescending «es facil»
