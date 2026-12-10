# Curriculum es-ES: sources and how references are checked

Units: `units/*.yaml` (shape and validation in `core/curriculum.py`, roadmap C.1).

## Plan Curricular del Instituto Cervantes (PCIC)
- Online: https://cvc.cervantes.es/ensenanza/biblioteca_ele/plan_curricular/ (inventories by band A1-A2, B1-B2, C1-C2).
- Every unit cites PCIC items by **inventory + band + item name**. A **section number** is written only with `verified: true`, i.e. after it was checked on the PCIC page itself. Unchecked numbers are never guessed.
- Checked 2026-11-19 on *5. Funciones. Introducción* (`05_funciones_introduccion.htm`):
  - 3.8 *Expresar deseos*: A1 *Quiero + SN / inf.*, B1 *Quiero que + pres. subj.*
  - 4.3 *Pedir objetos*: A2 (*¿Me traes + SN?*)
  - 5.17 *Formular buenos deseos*: A2 *¡Que aproveche!* as a fixed formula; the generative *que + presente de subjuntivo* only at B1, when the present subjunctive is introduced.
- Not checked yet (the grammar and nociones inventory pages refuse automated reading): section numbers in *Gramática*, *Nociones generales*, *Nociones específicas*, *Saberes y comportamientos socioculturales*. Item names in the units follow the PCIC wording as far as known; **Roman, if you open the PCIC pages, add the numbers and set `verified: true`.**

## CEFR Companion Volume (2020)
- `can_do` lines are short Russian paraphrases of the illustrative descriptors; `cefr_scale` is the CV scale name, `cefr_level` its level. Not official translations.

## Roman's real situations
- `situations.learner` = heading prefixes in `docs/learner/roman-spanish.md` (tests check they exist). Units are chosen from what Roman actually needed (syllabus-design §1: backward design from real needs).

## Order of units (Roman 2026-12-07)
Unit order and level follow the PCIC, standard ELE textbooks or developmental stages. Checked so far:
- imperfecto (habits, description) and the imperfecto / indefinido contrast at **A2**, before the present subjunctive of wishes: *Frecuencias A2* (Edinumen) unit 6 «¿Cómo era antes?» (contraste imperfecto/perfecto/indefinido) vs unit 9 (presente de subjuntivo, desear/esperar que); *Club Prisma A2* (Edinumen) units 7–8 vs unit 10. Indexes: edinumen.es (Indice_Frecuencias_A2.pdf, Intro_indice_ClubPrismaA2.pdf).
- Processability Theory (morphosyntax §10): subjunctive in subordinate clauses belongs to the latest stage → `es-b1-buenos-deseos` stays last.
- `es-b1-aunque` (aunque + subjuntivo / indicativo, incluso si) at **B1, after `es-b1-buenos-deseos`**: it needs the present subjunctive forms taught there; Pacagnini (2019, «Aunque + subjuntivo», Universidad Nacional de Río Negro, rid.unrn.edu.ar) on ELE manuals: concessive aunque with the indicative/subjunctive alternation is introduced at B1/B2, hypothetical (semi-factual) uses from B1+, the factual/thematic subjunctive (*aunque sea caro, lo compro* = «пусть и дорого») from B2 → left out of this unit. Processability (morphosyntax §10): subjunctive in subordinate clauses is the latest stage. PCIC section number for *oraciones concesivas* not checked (Gramática pages refuse automated reading).
- `es-a2-me-lo-llevo` (lo / la / los / las, le / les, fixed chunks me lo llevo / ¿me lo envía?) at **A2, order 8**, after the workshop unit (les dejé) and before the subjunctive units: unstressed object pronouns are PCIC A1–A2 grammar and part of the DELE A2 grammar scope (e.g. open-exam-prep.com DELE A2 study guide «Direct & Indirect Object Pronouns», a commercial guide, not official); two-pronoun chunks are taught whole (semantic-analysis §1: clitic + verb as one chunk), while the generative le → se combination (*se lo doy*) stays **B1**, matching the existing placement item `b1-se-lo` (PCIC B1). No subjunctive involved → before `es-b1-buenos-deseos` (Processability, morphosyntax §10). PCIC section numbers not checked (Gramática pages refuse automated reading). The B1 units moved to order 9 and 10 (files renamed 09-, 10-).
- `es-a2-centro-de-salud` (me duele / me duelen, tengo fiebre / estoy resfriado, desde hace + present) at **A2, order 9**, second relocation unit (roadmap 4.3 seed «centro de salud»): expressing pain and physical sensations is an A1–A2 function in the PCIC (*expresar sensaciones físicas*, *me duele + SN*), doler is a gustar-type verb (A1–A2 grammar), *desde hace* + present is an A1–A2 temporal marker, health / the body is a standard A2 textbook topic. No subjunctive → before `es-b1-buenos-deseos` (Processability, morphosyntax §10); «¡Que se mejore!» appears only as a heard fixed formula. Prerequisites `es-a2-tramites` (empadronamiento → tarjeta sanitaria) and `es-a2-como-esta` (estar + state). PCIC section numbers not checked (pages refuse automated reading); textbook unit numbers not checked either. B1 units moved to order 10 and 11 (files renamed 10-, 11-). Placement: 3 generic A2 items; with 9 A2 units `COVER_MAX` = 9, so a clear A2 pass now takes 13 questions.
