# Eval 2026-12-27 — ollama / gemma4:e2b — profile roman

Profile: **roman** (prompts include the profile context and transfer hints; 63/63 cases match its target language).

Cases: 63, answered: 62 (43 with errors, 19 correct). Provider failures: 1 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 46% |
| Category recall | 28% |
| Category precision | 52% |
| Corrected text matches gold | 35% |
| False positives on correct input | 21% |
| … of them: voice transcripts (4.13) | 0% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 33% |
| Transfer source right | 10% |
| Transfer flagged (gold transfer, detected) | 33% |
| Transfer claimed where gold has none (lower is better) | 9% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 39.771 / 39.168 / 61.343 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 67% | 50% | 2 | 1 | 2 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | — | 0% | 0 | 0 | 1 |
| gender | 83% | 71% | 5 | 1 | 2 |
| lexical | 17% | 8% | 1 | 5 | 12 |
| mood | — | 0% | 0 | 0 | 4 |
| preposition | 100% | 20% | 1 | 0 | 4 |
| register | 0% | 0% | 0 | 1 | 3 |
| ser_estar | — | 0% | 0 | 0 | 2 |
| spelling_accent | — | 0% | 0 | 0 | 3 |
| tense_aspect | 50% | 33% | 1 | 1 | 2 |
| word_order | 33% | 25% | 1 | 2 | 3 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: lo más possible → lo más posible [lexical]
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → desde cero [word_order]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `roman-2026-12-05-boring` gold ['word_order', 'lexical']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-1` gold ['mood']: no correction
- `syn-mood-2` gold ['mood']: Cuando llego a casa → Cuando llegue a casa [tense_aspect]
- `syn-prep-1` gold ['preposition']: no correction
- `syn-prep-2` gold ['preposition']: Pienso de mudarme a otro piso. → Estoy pensando en mudarme a otro piso. [word_order]
- `syn-clitic-2` gold ['clitic']: A mi hermana gusta la música → A mi hermana le gusta la música [agreement]
- `syn-order-1` gold ['word_order']: no correction
- `syn-order-2` gold ['word_order', 'agreement']: no correction
- `syn-lexical-1` gold ['lexical', 'preposition']: no correction
- `syn-lexical-2` gold ['lexical']: Estoy embarazado → Estoy embarazada [gender]
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: no correction
- `syn-mood-3` gold ['mood']: no correction
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: una reparación capital → una reforma importante [lexical]
- `syn-spelling-en-direccion` gold ['spelling_accent']: Mi direción es calle Mayor 12, tercero izquierda. → Mi dirección es calle Mayor 12, tercero izquierda. [lexical]
- `syn-aspect-ru-basura` gold ['tense_aspect']: salía a tirar la basura → iba a sacar la basura [lexical]
- `syn-lexical-ru-servilletas` gold ['lexical']: no correction
- `syn-lexical-en-devolver` gold ['lexical']: no correction
- `var-ustedes` gold none: Ustedes van a venir a la fiesta? → Ustedes van a venir a la fiesta? [register]
- `var-regalas` gold none: Me regalas un café → Me traes un café [None]
- `cs-ru-word` gold none: банк → banco [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]

## Provider failures (not scored)

- `syn-accent-2`: fallback
