# Eval 2026-11-29 — ollama / gemma4:e2b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 42/42 cases match its target language).

Cases: 42, answered: 42 (36 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 42% |
| Category recall | 28% |
| Category precision | 67% |
| Corrected text matches gold | 28% |
| False positives on correct input | 0% |
| Transfer source right | 25% |
| Transfer flagged (gold transfer, detected) | 86% |
| transfer_source filled when flagged | 90% |
| Latency mean / median / max, s | 35.208 / 33.236 / 54.166 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 50% | 2 | 0 | 2 |
| article | 100% | 50% | 1 | 0 | 1 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 100% | 25% | 1 | 0 | 3 |
| lexical | 25% | 10% | 1 | 3 | 9 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 25% | 1 | 0 | 3 |
| register | 100% | 33% | 1 | 0 | 2 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | 100% | 25% | 1 | 0 | 3 |
| tense_aspect | 100% | 50% | 1 | 0 | 1 |
| word_order | 33% | 33% | 1 | 2 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [word_order]
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: Pienso de mudarme a otro piso. → Estoy pensando en mudarme a otro piso. [preposition]
- `syn-clitic-1` gold ['clitic', 'word_order']: encendí la ayer → encendí la calefacción ayer [word_order]
- `syn-clitic-2` gold ['clitic']: A mi hermana gusta la música → A mi hermana le gusta la música [word_order]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: quiero el certificado de empadronamiento, dámelo → ¿podría darme el certificado de empadronamiento, por favor? [register]
- `syn-mood-3` gold ['mood']: incluso si haga cero grados fuera → incluso si hace cero grados [lexical]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: una reparación capital → una reparación importante [lexical]
- `syn-spelling-en-direccion` gold ['spelling_accent']: direción → dirección [lexical]
