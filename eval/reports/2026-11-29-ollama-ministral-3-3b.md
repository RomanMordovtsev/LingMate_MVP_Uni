# Eval 2026-11-29 — ollama / ministral-3:3b

Profile: none (legacy prompts, no profile context or transfer hints).

Cases: 42, answered: 42 (36 with errors, 6 correct). Provider failures: 0 (excluded from the metrics below).

| Metric | Value |
|---|---|
| Detection (error cases) | 36% |
| Category recall | 14% |
| Category precision | 33% |
| Corrected text matches gold | 3% |
| False positives on correct input | 33% |
| Transfer source right | 6% |
| Transfer flagged (gold transfer, detected) | 33% |
| transfer_source filled when flagged | 100% |
| Latency mean / median / max, s | 15.826 / 15.22 / 28.706 |

## Per category

| Category | P | R | tp | fp | fn |
|---|---|---|---|---|---|
| agreement | 100% | 33% | 1 | 0 | 2 |
| article | 100% | 33% | 1 | 0 | 2 |
| clitic | — | 0% | 0 | 0 | 2 |
| gender | — | 0% | 0 | 0 | 4 |
| lexical | 33% | 10% | 1 | 2 | 9 |
| mood | 0% | 0% | 0 | 1 | 4 |
| preposition | — | 0% | 0 | 0 | 4 |
| register | — | 0% | 0 | 0 | 3 |
| ser_estar | 0% | 0% | 0 | 2 | 2 |
| spelling_accent | 50% | 25% | 1 | 1 | 3 |
| tense_aspect | 0% | 0% | 0 | 2 | 2 |
| word_order | 33% | 33% | 1 | 2 | 2 |

## Misses

- `roman-2026-10-31-bus` gold ['register', 'lexical']: no correction
- `roman-2026-10-queue` gold ['lexical']: no correction
- `roman-2026-10-compliment` gold ['preposition', 'spelling_accent']: no correction
- `roman-2026-11-14-lift` gold ['gender', 'lexical']: no correction
- `roman-2026-11-27-checkout` gold ['agreement', 'lexical']: no correction
- `syn-article-1` gold ['article', 'gender']: no correction
- `syn-article-2` gold ['article']: no correction
- `syn-gender-1` gold ['gender']: no correction
- `syn-gender-2` gold ['gender']: no correction
- `syn-agreement-1` gold ['agreement']: mis compañeros...simpático → mis compañeros son simpáticos [agreement]
- `syn-agreement-2` gold ['agreement', 'article']: las clases de la máster → las clases de **el** máster [article]
- `syn-serestar-1` gold ['ser_estar']: no correction
- `syn-serestar-2` gold ['ser_estar']: no correction
- `syn-tense-1` gold ['tense_aspect']: no correction
- `syn-tense-2` gold ['tense_aspect']: Moscú → Moscú (es ciudad de Rusia; en es correcto como tal) [spelling_accent]
- `syn-mood-1` gold ['mood']: Espero que tienes un buen día. → Espero que **estés** con buen día. [ser_estar]
- `syn-mood-2` gold ['mood']: no correction
- `syn-prep-1` gold ['preposition']: ceno → ¿comeré? [tense_aspect]
- `syn-prep-2` gold ['preposition']: no correction
- `syn-clitic-1` gold ['clitic', 'word_order']: no correction
- `syn-clitic-2` gold ['clitic']: no correction
- `syn-order-1` gold ['word_order']: la parada → el puesto de parada [word_order]
- `syn-order-2` gold ['word_order', 'agreement']: muy bueno → bueno [lexical]
- `syn-lexical-1` gold ['lexical', 'preposition']: Necesito aplicar → Voy a aplicar [word_order]
- `syn-lexical-2` gold ['lexical']: no correction
- `syn-lexical-3` gold ['lexical']: no correction
- `syn-accent-1` gold ['spelling_accent']: no correction
- `syn-accent-2` gold ['spelling_accent']: no correction
- `syn-register-1` gold ['register']: dejas → dejes [ser_estar]
- `syn-register-2` gold ['register']: dámelo → por favor, ¿me lo dan? [mood]
- `syn-clean-cola` gold none: el último → el último actor/famoso (dependiendo del contexto) [word_order]
- `syn-clean-avena` gold none: leche de avena → avena **no es un alimento**, sino un aditivo: usa **leche vegetal de avena** [lexical]
- `syn-mood-3` gold ['mood']: Abro la ventana todos los días, incluso si hace cero grados fuera. → Abro la ventana todos los días, incluso si hace frío fuera. [tense_aspect]
- `syn-lexical-en-3` gold ['lexical']: no correction
- `syn-mood-4` gold ['mood']: no correction
- `syn-lexical-en-4` gold ['lexical']: no correction
- `syn-lexical-ru-overhaul` gold ['lexical']: una reparación capital → una reparación **grande** [lexical]
