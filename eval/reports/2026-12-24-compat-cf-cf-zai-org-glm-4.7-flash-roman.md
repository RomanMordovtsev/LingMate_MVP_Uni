# Eval 2026-12-24 — compat:cf / @cf/zai-org/glm-4.7-flash — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 44 (34 with errors, 10 correct). Provider failures: 19 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 44% |
| Category recall | 38% |
| Category precision | 81% |
| Corrected text matches gold | 29% |
| False positives on correct input | 10% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 100% |
| … of them: other varieties (4.12) | 0% |
| Transfer source right | 8% |
| Transfer flagged (gold transfer, detected) | 40% |
| Transfer claimed where gold has none (lower is better) | 10% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 23.757 / 16.286 / 60.132 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 67% | 2 | 0 | 1 |
| article | 50% | 50% | 1 | 1 | 1 |
| clitic | — | 0% | 0 | 0 | 2 |
| gender | 100% | 50% | 2 | 0 | 2 |
| lexical | 67% | 25% | 2 | 1 | 6 |
| mood | 100% | 33% | 1 | 0 | 2 |
| preposition | 100% | 40% | 2 | 0 | 3 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 67% | 2 | 0 | 1 |
| tense_aspect | — | 0% | 0 | 0 | 2 |
| word_order | 50% | 33% | 1 | 1 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: practicar lo más possible → lo más que pueda [word_order]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: pagar primeros → pagar primero [lexical]
- `syn-article-1` gold ['article', 'gender']: de la máster → de **el** máster [article]
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-1` gold ['tense_aspect']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: la ayer → ayer [article]
- `syn-clitic-2` gold ['clitic']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy en un aprieto [lexical]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `cs-en-tired` gold none: tired → cansado [lexical]

## Provider failures (not scored)

- `roman-2026-12-05-boring`: fallback
- `syn-mood-4`: fallback
- `syn-lexical-en-4`: fallback
- `syn-lexical-ru-overhaul`: fallback
- `syn-spelling-en-direccion`: fallback
- `syn-aspect-ru-basura`: fallback
- `syn-gender-same-ru-matematica`: fallback
- `syn-gender-same-ru-calle`: fallback
- `syn-lexical-ru-servilletas`: fallback
- `syn-lexical-en-devolver`: fallback
- `var-ustedes`: fallback
- `var-carro`: fallback
- `var-celular`: fallback
- `var-voseo`: fallback
- `var-tome-hoy`: fallback
- `cs-ru-word`: fallback
- `cs-ru-question`: fallback
- `cs-en-meeting`: fallback
- `asr-cola`: fallback
