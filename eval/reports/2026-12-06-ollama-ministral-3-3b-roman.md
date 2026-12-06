# Eval 2026-12-06 — ollama / ministral-3:3b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 43/43 cases match its target language).

Cases: 43, answered: 41 (35 with errors, 6 correct). Provider failures: 2 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 14% |
| Category recall | 6% |
| Category precision | 40% |
| Corrected text matches gold | 9% |
| False positives on correct input | 0% |
| Transfer source right | 6% |
| Transfer flagged (gold transfer, detected) | 67% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 16.656 / 16.651 / 27.051 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 33% | 1 | 0 | 2 |
| article | — | 0% | 0 | 0 | 2 |
| clitic | — | 0% | 0 | 0 | 2 |
| gender | 0% | 0% | 0 | 1 | 4 |
| lexical | — | 0% | 0 | 0 | 9 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | — | 0% | 0 | 0 | 4 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 25% | 1 | 0 | 3 |
| tense_aspect | — | 0% | 0 | 0 | 3 |
| word_order | 0% | 0% | 0 | 2 | 3 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: No estoy en la línea. → No estoy en la cola. [word_order]
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-gender-2` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: Soy cansado → Soy cansado/a [gender]
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-1` gold ['tense_aspect']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: no correction
- `syn-clitic-2` gold ['clitic']: no correction
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-accent-2` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: Abro → Abre [word_order]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: no correction
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction

## Provider failures (not scored)

- `syn-agreement-2`: fallback
- `syn-lexical-2`: fallback
