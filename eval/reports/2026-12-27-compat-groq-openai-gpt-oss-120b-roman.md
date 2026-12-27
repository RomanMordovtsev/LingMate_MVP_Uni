# Eval 2026-12-27 — compat:groq / openai/gpt-oss-120b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 62 (43 with errors, 19 correct). Provider failures: 1 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 79% |
| Category recall | 65% |
| Category precision | 78% |
| Corrected text matches gold | 65% |
| False positives on correct input | 10% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 0% |
| … of them: other varieties (4.12) | 17% |
| Transfer source right | 35% |
| Transfer flagged (gold transfer, detected) | 57% |
| Transfer claimed where gold has none (lower is better) | 35% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 1.785 / 1.621 / 5.139 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 29% | 100% | 2 | 5 | 0 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 100% | 17% | 1 | 0 | 5 |
| lexical | 100% | 50% | 6 | 0 | 6 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 80% | 4 | 0 | 1 |
| register | 0% | 0% | 0 | 1 | 1 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 75% | 75% | 3 | 1 | 1 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 100% | 3 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: ¿puedo? → ¿puedo entrar? [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a cero [article]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: primeros → primero [lexical]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: absolutamente no interesantes → absolutamente poco interesantes [lexical]
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: El → La [article]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad. → Busco un piso cerca de la universidad. [article]
- `syn-gender-2` gold ['gender']: El calefacción → La calefacción [article]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: llego → llegue [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: aplicar para la beca → aplicar a la beca [preposition]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-clean-aproveche` gold none: Que → Qué [spelling_accent]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-matematica` gold ['gender']: El matemática → La matemática [article]
- `syn-gender-same-ru-calle` gold ['gender']: el calle Mayor → la calle Mayor [article]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `var-voseo` gold none: Vos sabés → tú sabes [register]

## Provider failures (not scored)

- `syn-register-2`: fallback
