# Eval 2026-12-27 — compat:cohere / command-a-03-2025 — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 77% |
| Category recall | 70% |
| Category precision | 89% |
| Corrected text matches gold | 66% |
| False positives on correct input | 5% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 25% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 20% |
| Transfer flagged (gold transfer, detected) | 31% |
| Transfer claimed where gold has none (lower is better) | 22% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 2.843 / 2.721 / 6.645 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 50% | 33% | 1 | 1 | 2 |
| article | 100% | 67% | 2 | 0 | 1 |
| clitic | 100% | 50% | 1 | 0 | 1 |
| gender | 83% | 83% | 5 | 1 | 1 |
| lexical | 88% | 54% | 7 | 1 | 6 |
| mood | 75% | 75% | 3 | 1 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 100% | 100% | 3 | 0 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 67% | 2 | 0 | 1 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → pueden pagar primero [mood]
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: De cosas que son absolutamente no interesantes. → De cosas que son absolutamente poco interesantes. [lexical]
- `syn-agreement-2` gold ['agreement', 'article']: Las clases de la máster son interesante. → Las clases del máster son interesantes. [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la → encendiste la [agreement]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → necesitas ir al ayuntamiento [register]
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: volver este billete → devolver el billete [lexical]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
