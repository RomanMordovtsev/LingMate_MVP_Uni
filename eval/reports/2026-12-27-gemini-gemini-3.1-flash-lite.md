# Eval 2026-12-27 — gemini / gemini-3.1-flash-lite

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 63, answered: 63 (44 with errors, 19 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 86% |
| Category recall | 82% |
| Category precision | 84% |
| Corrected text matches gold | 70% |
| False positives on correct input | 26% |
| … of them: voice transcripts (4.13) | 50% |
| … of them: code-switching (4.13) | 50% |
| … of them: other varieties (4.12) | 17% |
| Transfer source right | 30% |
| Transfer flagged (gold transfer, detected) | 44% |
| Transfer claimed where gold has none (lower is better) | 15% |
| transfer_source filled when flagged | 100% |
| Tone issues (Yuji guide, C.6) | 0 turns (0%) |
| Latency mean / median / max, s | 5.651 / 1.218 / 163.428 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 100% | 2 | 0 | 0 |
| article | 100% | 100% | 1 | 0 | 0 |
| clitic | 100% | 100% | 2 | 0 | 0 |
| gender | 100% | 100% | 6 | 0 | 0 |
| lexical | 83% | 77% | 10 | 2 | 3 |
| mood | 100% | 75% | 3 | 0 | 1 |
| preposition | 100% | 75% | 3 | 0 | 1 |
| register | 20% | 33% | 1 | 4 | 2 |
| ser_estar | 100% | 100% | 2 | 0 | 0 |
| spelling_accent | 75% | 100% | 3 | 1 | 0 |
| tense_aspect | 100% | 33% | 1 | 0 | 2 |
| word_order | 100% | 100% | 2 | 0 | 0 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: a la cero → a las doce [lexical]
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: podéis pagar primeros → podéis pagar primero [lexical]
- `syn-article-1` gold ['article', 'gender']: la máster → el máster [gender]
- `syn-tense-2` gold ['tense_aspect']: no correction
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: la ayer → ayer [clitic]
- `syn-lexical-3` gold ['lexical']: ¿Me deja pasar → ¿Me dejas pasar [register]
- `syn-register-1` gold ['register']: no correction
- `syn-register-2` gold ['register']: dámelo → me lo das, por favor [register]
- `syn-aspect-ru-basura` gold ['tense_aspect']: no correction
- `syn-lexical-ru-servilletas` gold ['lexical']: Perdone → Perdona [register]
- `syn-clean-chaval` gold none: Su hermano → Tu hermano [register]
- `var-ustedes` gold none: Ustedes → Vosotros [register]
- `cs-en-meeting` gold none: meeting → reunión [lexical]
- `cs-en-tired` gold none: tired → cansado [lexical]
- `asr-cola` gold none: no estoy en la cola es que estoy esperando a mi amigo → ¿No estoy en la cola? Es que estoy esperando a mi amigo. [spelling_accent]
