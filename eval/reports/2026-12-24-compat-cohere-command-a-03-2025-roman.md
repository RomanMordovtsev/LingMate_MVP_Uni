# Eval 2026-12-24 — compat:cohere / command-a-03-2025 — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 77% |
| Category recall | 66% |
| Category precision | 81% |
| Corrected text matches gold | 59% |
| False positives on correct input | 10% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 20% |
| Transfer flagged (gold transfer, detected) | 31% |
| Transfer claimed where gold has none (lower is better) | 33% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 1 turns (2%) |
| Latency mean / median / max, s | 3.468 / 2.604 / 42.229 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 33% | 1 | 0 | 2 |
| article | 67% | 67% | 2 | 1 | 1 |
| clitic | 100% | 50% | 1 | 0 | 1 |
| gender | 80% | 67% | 4 | 1 | 2 |
| lexical | 78% | 54% | 7 | 2 | 6 |
| mood | 75% | 75% | 3 | 1 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 67% | 100% | 2 | 1 | 0 |
| spelling_accent | 100% | 67% | 2 | 0 | 1 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 100% | 67% | 2 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → pueden pagar primero [mood]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: De cosas que son absolutamente no interesantes. → De cosas que son absolutamente poco interesantes. [lexical]
- `roman-2026-12-05-matematica` gold ['gender', 'spelling_accent']: El matematica → El matemáticas [gender]
- `syn-article-2` gold ['article']: Busco piso cerca de universidad. → Busco un piso cerca de la universidad. [article]
- `syn-agreement-2` gold ['agreement', 'article']: Las clases de la máster son interesante. → Las clases del máster son interesantes. [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la → encendiste la [tense_aspect]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: Esta bien → Estoy bien [ser_estar]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → podrías dármelo [register]
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-gender-same-ru-calle` gold ['gender']: el calle Mayor → la calle Mayor [article]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: volver este billete → devolver el billete [lexical]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: Estoy un poco tired hoy → Estoy un poco cansado hoy [lexical]

## Tone issues (docs/persona-yuji.md)

- `roman-2026-10-queue`: condescending «es facil»
