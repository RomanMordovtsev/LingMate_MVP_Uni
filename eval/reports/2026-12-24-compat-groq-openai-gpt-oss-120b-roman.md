# Eval 2026-12-24 — compat:groq / openai/gpt-oss-120b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 82% |
| Category recall | 68% |
| Category precision | 77% |
| Corrected text matches gold | 59% |
| False positives on correct input | 16% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 40% |
| Transfer flagged (gold transfer, detected) | 62% |
| Transfer claimed where gold has none (lower is better) | 40% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.372 / 1.286 / 6.56 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 33% | 50% | 1 | 2 | 1 |
| article | 50% | 67% | 2 | 2 | 1 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 67% | 33% | 2 | 1 | 4 |
| lexical | 73% | 67% | 8 | 3 | 4 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 60% | 3 | 0 | 2 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 75% | 60% | 3 | 1 | 2 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 100% | 2 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: possible → posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las cero horas [article]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [lexical]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → totalmente poco interesantes [lexical]
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: El matematica → La matemática [agreement]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [article]
- `syn-gender-1` gold ['gender']: un postal → una postal [agreement]
- `syn-gender-2` gold ['gender']: El calefacción → La calefacción [article]
- `syn-agreement-2` gold ['agreement', 'article']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: aplicar para la beca → aplicar a la beca [preposition]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → ¿Podrías darme el certificado de empadronamiento? [register]
- `syn-clean-aproveche` gold none: ¡Que aproveche! → ¡Qué aproveche! [spelling_accent]
- `syn-lexical-en-3` gold ['lexical']: Para comprometer a la audiencia, empiezo con una pregunta. → Para captar la audiencia, empiezo con una pregunta. [lexical]
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: capital → importante [lexical]
- `syn-spelling-en-direccion` gold ['spelling_accent']: Mi direción es calle Mayor 12, tercero izquierda. → Mi dirección es la calle Mayor 12, tercero a la izquierda. [spelling_accent]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `cs-en-meeting` gold none: un meeting → una reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]
