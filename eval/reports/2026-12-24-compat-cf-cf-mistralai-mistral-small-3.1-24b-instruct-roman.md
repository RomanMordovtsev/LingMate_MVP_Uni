# Eval 2026-12-24 — compat:cf / @cf/mistralai/mistral-small-3.1-24b-instruct — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 73% |
| Category recall | 48% |
| Category precision | 57% |
| Corrected text matches gold | 48% |
| False positives on correct input | 32% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 75% |
| … of them: other varieties (4.12) | 33% |
| Transfer source right | 25% |
| Transfer flagged (gold transfer, detected) | 43% |
| Transfer claimed where gold has none (lower is better) | 33% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 1 turns (2%) |
| Latency mean / median / max, s | 3.034 / 2.96 / 11.068 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 50% | 2 | 0 | 2 |
| article | 33% | 33% | 1 | 2 | 2 |
| clitic | 100% | 100% | 1 | 0 | 0 |
| gender | 50% | 40% | 2 | 2 | 3 |
| lexical | 46% | 42% | 5 | 6 | 7 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 67% | 2 | 0 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 50% | 50% | 1 | 1 | 1 |
| spelling_accent | 100% | 40% | 2 | 0 | 3 |
| tense_aspect | 20% | 33% | 1 | 4 | 2 |
| word_order | 75% | 100% | 3 | 1 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a la medianoche [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [None]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: De cosas que son absolutamente no interesantes. → De cosas que no son absolutamente interesantes. [word_order]
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: El matematica → el matemática [article]
- `syn-article-1` gold ['article', 'gender']: de la máster → de un máster [article]
- `syn-article-2` gold ['article']: no correction
- `syn-gender-2` gold ['gender']: El calefacción → El calentador / la calefacción [lexical]
- `syn-agreement-2` gold ['agreement', 'article']: la máster → el máster [gender]
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: tienes → tengas [tense_aspect]
- `syn-mood-2` gold ['mood']: Cuando llego → Cuando llegue [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-lexical-2` gold ['lexical']: embarazado → embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-accent-2` gold ['spelling_accent']: Donde esta la estacion de autobuses? → Dónde está la estación de autobuses? [ser_estar]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → démelo [register]
- `syn-clean-cola` gold none: ¿quién es el último? → ¿quién es el último en la fila? [lexical]
- `syn-mood-3` gold ['mood']: haga cero grados → haga cero grados [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: sale bien → vaya bien [tense_aspect]
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-matematica` gold ['gender']: El matemática → Las matemáticas [article]
- `syn-lexical-ru-servilletas` gold ['lexical']: servilletas húmedas → pañuelos húmedos [lexical]
- `var-carro` gold none: el carro → el coche [lexical]
- `var-voseo` gold none: vos sabés → tú sabes [word_order]
- `cs-ru-word` gold none: банк → banco [lexical]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: un poco tired → un poco cansado [lexical]

## Tone issues (docs/persona-yuji.md)

- `var-regalas`: condescending «es facil»
