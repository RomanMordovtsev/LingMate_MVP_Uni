# Learner corpora for L.8 (licence check)

Roadmap L.8 (a). Roman 2026-12-27: training data should come from learner corpora, not only from generated sentences.
The first version of this note was written in the live session on 2026-12-27 and did not reach the repository; it was rebuilt on 2026-12-28 (scheduled run). What was checked again on 28.12 is marked.

| Corpus | What it has | Licence | Use for training |
|---|---|---|---|
| **COWS-L2H** (UC Davis), github.com/ucdaviscl/cowsl2h | ~2,900 short essays (8 prompts) of university learners with a holistic correction by an instructor (`corrected1`, some `corrected2`), error annotations (gender / number, *a* personal, articles, subject pronouns, prepositions, ser / estar, adjective position), course + L1 metadata; anonymised (`*CITY*`, `*NAME*` …) | **Apache-2.0** — checked 28.12 in the clone (commit `ebb1172`, 2025-09-23): `LICENSE` = Apache License 2.0, no `NOTICE` file | **Yes**, with attribution; the licence text goes with any shared dataset or model built from it |
| **CEDEL2** (Univ. Granada) | large L1 → L2 Spanish corpus, incl. L1 Russian | CC BY-NC-ND 3.0 ES (27.12 session, not re-checked 28.12) | **No**: no commercial use, no derivatives |

## How COWS-L2H is used (finetune/cows_l2h.py)
- Roman clones the repository locally (160 MB); nothing of the corpus is committed. `python -m finetune.dataset --cows <clone> --out finetune/data/es.jsonl`.
- Only essays of L2 courses (SPA 1–24) with L1 English: their L1 is known, and Roman's errors often come from English. Heritage courses (SPA 31–33) and other L1s are skipped.
- Only course and L1 are read from the metadata (no age, gender, home languages). Sentences with anonymisation placeholders are dropped (unnatural, and nothing personal goes into examples).
- One error per example: an essay sentence and its corrected sentence are aligned; a pair with exactly one word-level edit that a rule can put into a contract category becomes an error example. Everything else is dropped and counted (rewrites, two or more edits, dropped subject pronouns, word choice that may be style).
- Numbers 2026-12-28: 2,881 essays → 1,642 used → 34,050 aligned sentence pairs → **2,421 error examples** (spelling_accent 708, preposition 584, agreement 466, article 351, gender 135, ser_estar 130, tense_aspect 32, clitic 15) + the same number of clean sentences; split by essay: train 4,351 rows, dev 491. With the curriculum rows: 5,946 rows, 2,829 with an error (was 1,104 / 408).

## Known limits
- Holistic corrections are not perfect: an unchanged sentence is taken as correct, but instructors sometimes leave an error (or an English word: *fish oil*) in place. The model will then see a few errors as correct.
- `is_transfer` stays false: the corpus says what was wrong, not why.
- The learners are US students writing essays, not adults living in Spain talking in a café: topics and register differ from Roman's situations. The curriculum sentences and eval cases stay the target domain.

## Later
- COWS-L2H-SA (`SA/`): request emails to a professor and a peer written during study abroad in Madrid and Mendoza — material for speech-act feedback (4.10, *pedir*). Check whether they have corrections before using them.
