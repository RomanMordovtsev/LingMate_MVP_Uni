# Agent log

Newest entries at the top. Each scheduled run appends one entry: date, roadmap item, PR link, decisions made, open questions.

---

## 2026-12-05 — C.6 slice 1: Yuji's voice — persona guide, prompts, tone check (scheduled run)
- Branch `agent/yuji-tone` → PR into `agent/dev`. Open PRs: #35 (C.5 tutor memory), no comments from Roman → 1 open PR, so a new feature is allowed; C.6 is independent of #35. docs/feedback: nothing new after 2026-11-21. Notion: no new entries (page last edited 03.12, the 03.12 entry is already synced). Saturday, ISO week 49 (odd) → not a scouting day.
- Task: C.6 slice 1. `docs/persona-yuji.md` (voice: tú/ты, "we", curious, concrete effort praise, short explanations, owns technical failures, honest AI; never: guilt, streak threats, condescension, one-word verdicts; rubric of 5 criteria for an LLM judge and Roman). `core/persona.py`: `persona_prompt` appended to the free-talk prompt (now «You are Yuji, the AI study buddy in LingMate») and to the lesson prompt with the note that role-plays stay in character (persona only for `progress_note` / `correction.explanation`); `tone_issues` — conservative rule-based check (ru/en/es). Grounding: engagement.md rules 3 and 5, sla §2, multilingual-education §5–6.
- Eval: every answered turn gets `tone_issues` (reply, encouragement, progress_note, explanation); summary `tone_flagged(_rate)`, markdown row «Tone issues (Yuji guide, C.6)» + list of flagged turns.
- UI: the scan of all Russian strings in `static/index.html` found no rule breach; by reading, two catch-messages blamed the learner for a network/server error («можно сформулировать чуть подробнее и яснее», «сформулировать просьбу яснее и вежливее») → «Ой, у меня сбой — … Это не из-за тебя».
- Found while self-testing: offline (no keys) free talk answered a Spanish learner in English with the same lecture every turn («Now try to say the same idea in a slightly more structured way…») → `FREE_TALK_FALLBACK["es"]`: first turn says honestly that nothing is checked without the AI, then varied short Spanish questions, never the same line twice in a row. English keeps the legacy coach.
- Tests: 403 → 439. Playwright (no keys, fresh DB): chat with Roman's lines «No estoy en la línea.», «Gracias, me esfuerzo practicar lo más possible.» → Spanish Yuji replies; `/api/chat` keys unchanged; aborted request → new error message; only console error is the deliberately aborted request.
- Open for Roman: does the voice sound right (tú/ты, "we", humour); persona prompt adds ~250 tokens per call — OK for local models?; next slice = LLM-judge script for the rubric.

## 2026-12-03 — C.4 slice 1: mastery on evidence + spiral review (scheduled run)
- Branch `agent/mastery` → PR into `agent/dev`. No open PRs, no comments (#33 merged). docs/feedback: nothing new after 2026-11-21. Notion: new entry 03.12 «Я выходил выбросить мусор» → `docs/learner/roman-spanish.md` (+ recurrent pattern: RU imperfective for a finished there-and-back action) and synthetic eval case `syn-aspect-ru-basura` (a question, no utterance). Thursday, ISO week 49 → ordinary day.
- Task: C.3 is complete enough that a unit can be «пройден по шагам»; C.4 says a unit is done only on evidence. `core/mastery.py` (pure): free-production evidence per grammar point (role-play targets matched without an LLM + the turn's correction category), unit status not_started / in_progress / lesson_done / mastered / review, first mastery stamped, spiral review suggestion. Grounding: sla §5–6 (free production, fossilization), morphosyntax §10 (per-form accuracy, MSI: sometimes correct = automatise), multilingual-education §4 (spacing).
- Decisions (reversible, additive settings keys `free_use`, `mastery`): one correct checked use per grammar point (the latest checked use must be correct) + role-play outcome + no persistent error = mastered; offline (fallback) uses are `unchecked` and never count; in a unit role-play only that unit's targets count (patterns overlap across units: «me pones» vs «pones»), free chat counts for all units; spiral review after 21 days without a correct use.
- Found while self-testing: (1) a bar role-play message «¿Me pones una Coca-Cola?» also counted for unit 4 («pones» = poner la calefacción) and put that unit «в процессе» → role-play counts only its unit, and chat evidence alone never makes a unit «в процессе»; (2) offline the line said «сказать самому» for forms the learner did say → separate line «сказал, но без ИИ-собеседника правильность не проверить»; (3) pre-existing race: two overlapping `loadProgram` calls rendered every unit twice → generation token.
- Tests: 391 → 401. Playwright (no keys, fresh DB, profile ru+en, Vitoria-Gasteiz): bar role-play with Roman's lines («¿Me pones una Coca-Cola, por favor?», «Perdona, ¿puedo?», «¿Me cobras? Gracias») → outcome, «Программа» shows the offline-unchecked line, no false progress on unit 4; a seeded learner with the bar unit mastered 32 days ago → chip «повторить», «Вернёмся к пройденному … Повторить в ролевой игре» in «Сегодня»; 390 px no horizontal scroll; no console errors. «Освоено» with a real model is covered by API tests only (mocked correction) → Roman.
- Open for Roman: is one correct free use per form enough for «освоен» (or 2 on different days); 21 days for spiral review; should free chat count as evidence.
- Follow-up 2026-12-03 (Roman in the session): (1) «как в Anki, множество повторений с увеличивающимся интервалом; если структура не усвоена или забыта — повторный урок по ней»; (2) spiral review follows SRS rules; (3) chat counts. → each grammar point carries an SRS state (`core/srs.schedule`): correct use when due = review, error = lapse; mastered = 3 spaced reviews per form; review = a form due (role-play / chat) or `relearn` after an error / persistent category → «Повторить урок» (opens the dialogue); also for a lesson done with an error. Fixed 21-day rule removed. Tests 401 → 403 (API test with a fake clock: day 0 role-play, day 1 and day 4 chat → mastered; error → relearn). Playwright: «Повторить урок» for a lesson with an error, «пора повторить по интервалу» for a unit mastered a month ago; 390 px ok; no console errors.

## 2026-12-02 — C.3 slice 5 / 3.1 slice 1: items into SRS + warm-up review (scheduled run)
- Branch `agent/srs-warmup` → PR into `agent/dev`. No open PRs, no comments (#32 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries (page last edited 27.11, all synced). Wednesday, ISO week 49 → ordinary day.
- Task: the first and last steps of the C.3 lesson cycle — warm-up review and «items into SRS». `core/srs.py` (pure) + `GET /api/srs/{user}`, `POST /api/srs/{user}/check|review`; `lesson-flow` returns `review`. Grounding: multilingual-education §4 (spacing), engagement.md rule 6 (1–2 min warm-up), semantic-analysis §1 (cards = chunks), morphosyntax §10 / sla §5 (re-practice the learner's own slips).
- Decisions (reversible, no schema change; state in `settings.srs[lang]`, cards derived from content): deck = chunks of every unit the learner has met in any lesson step + practice exercises not right at the first try (`missed` ids now stored in the practice record; older records have none → only chunks); first review the next local day; SM-2-lite with 3 self-grades; typed answer optional, it only suggests a grade (Roman can say it aloud); warm-up = 5 cards, «Ещё карточки» for the rest (no cap). Warm-up minutes do not count toward the daily goal yet (next slice).
- Found while self-testing: a gap card expected the whole sentence (typing «pones» was «different») → gap word accepted; the chunk «¿Me pones un café con leche?» and the missed exercise with the same sentence came in one warm-up → chunk dropped; the suggested grade was not highlighted (`.choice-row` overrides `.primary`) → `on` style.
- Tests: 378 → 389. Playwright (no keys, fresh DB, learner did unit 1 dialogue + practice yesterday with 2 slips): «Разминка: 5 карточек (~2 мин)» in «Сегодня»; exercise cards first, «pones» → «Верно!» + Помню highlighted; «Quiero un cortado» → diff + suggestion «Не вспомнил» → card returns at the end; wrap-up «Повторено: 6 … Ещё к повторению: 2», «К уроку: Ролевая игра»; after closing, «Сегодня» shows the remaining 2; 390 px no horizontal scroll; no console errors.
- Open for Roman: self-grading vs strict typed check; warm-up size 5; should warm-up minutes count toward the daily goal.
- Follow-up 2026-12-02 (Roman in the session): (1) «разминка — тоже часть занятий» → reviews logged per local day (`settings.srs_log`), 20 s each, added to today's minutes in `lesson_flow.plan`; (2) «лучше строго проверять, в том числе произношение и ввод… по developmental stages; серьёзную ошибку не по этапу — указывать и говорить, что разберём позже» → self-grading removed, the server grades (`/check` merged into `/review`), «🎤 Сказать» via browser SpeechRecognition (es-ES), stage feedback from card level vs learner level (morphosyntax §10, sla §5–6); rule written into roadmap 3.2 as general. Found and fixed: «Не помню» on a B1 card gave the full explanation to an A2 learner; a typed gap word was diffed against the whole sentence. Tests 389 → 391. Playwright: «pones» → good; «Quiero un cortado» → diff + tip of the grammar point; B1 card for an A2 learner → diff + «тема уровня B1 … разберём позже»; 9 reviews → 3 min counted, «Сегодня» plan shrank to the dialogue; no console errors; 390 px ok. Speech recognition not testable headless (no microphone) → Roman.

## 2026-12-01 — C.3 slice 4: one lesson flow + daily-session split (scheduled run)
- Branch `agent/lesson-flow` → PR into `agent/dev`. No open PRs, no comments (#31 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries after 27.11 (page last edited 27.11, all synced). Tuesday, ISO week 49 → ordinary day.
- Task: the three lesson steps (dialogue, practice, role-play) existed as separate buttons; now one tutor lesson with a plan per day. `core/lesson_flow.py` (pure) + `GET /api/lesson-flow/{user}`: current unit, step statuses, today's steps within the learner's daily goal, later sessions. Grounding: engagement.md rules 1 (never more than chosen) and 6 (session shape: wrap-up + teaser), syllabus-design §3 (task cycle order).
- Decisions (reversible, no schema change; reads existing `settings.input|practice|roleplay`): time estimates from content size (units come out 20–23 min); a fresh day always gets ≥ 1 whole step, even if longer than a 5–10 min goal; steps can still be done in any order (role-play first is allowed, the plan just shows what is left).
- UI: block «Сегодня» at the top of «Программа»; wrap-up line after dialogue / practice / role-play summaries («На сегодня по плану всё ✓ (8 из 10 мин). В следующий раз: Упражнения — а если хочется, можно и сейчас»).
- Tests: 363 → 378. Playwright (no keys, fresh DB, profile ru+en, Vitoria-Gasteiz): goal 10 → «Диалог (~8 мин)» today, then «Упражнения», then «Ролевая игра»; after the dialogue: goal met, «Ещё шаг» opens practice; goal 30 → all three today; role-play first with «Perdona, ¿puedo?» / «¿Me pones una Coca-Cola, por favor?» / «Muchas gracias» → outcome, summary + «Дальше по плану на сегодня: Диалог → Упражнения»; 390 px no horizontal scroll; no console errors. Found and fixed: duplicated «завтра» line and a calendar promise («через 2 дн.») where sessions are practice days.
- Open for Roman: are the time estimates realistic for him; should a 10-minute goal split a unit over 3 days or allow one longer day.
- Follow-up 2026-12-01 (Roman in the session: estimates realistic; «незачем накладывать ограничения на урок максимальное»): the daily goal is now a minimum, not a cap — a session takes whole steps until the goal is reached (10-min goal: dialogue + practice today, role-play next time), and after the goal the next step is a primary «Дальше: …» button («можно сразу, ограничения нет»). Also fixed: «цель выполнена» was shown at 8 of 10 min. Tests stay 378; Playwright re-run, no console errors.
- Roman confirmed (2026-12-01): «goal = minimum, no cap» is a general rule → written into roadmap 2.1 and 2.2.

## 2026-11-30 — C.3 slice 3: role-play hand-off (scheduled run)
- Branch `agent/lesson-roleplay` → PR into `agent/dev`. No open PRs, no comments (#29, #30 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries after 27.11 (all synced). Monday, ISO week 49 → ordinary day.
- Task: the role-play step of the lesson (C.3), all 7 units. `curriculum/es/roleplay/*.yaml`: bar de pintxos (tú), compañera after class, taller de arreglos (usted), casero on the phone (mixed), rental viewing with an agent, bank account (usted), compañera eating before an exam. Each: outcome, hidden facts (info gap), opening line, unit chunks, form targets.
- `core/roleplay.py`: schema + validation, lesson in SCENARIOS shape (`unit:<id>`) so the existing lesson turn + error log work unchanged; pre-task form tip from the learner's error log (morphosyntax §5); target matching without an LLM (sla §6: evidence of free production); summary in `settings.roleplay[unit]`. Grounding: syllabus-design §3, morphosyntax §3–5, sla §6.
- Offline fallback for unit role-plays answers in Spanish («Vale, entiendo. ¿Y qué más?») and closes on «gracias» etc. — so offline «Задача выполнена» means only «the learner closed», not a checked outcome.
- Tests: 349 → 363. Playwright (no keys, fresh DB, profile city Vitoria-Gasteiz): unit 3 role-play from «Программа» (city in the setting, tip, chunks, chips ✓ after «ayer les dejé…» / «vengo a recoger…», closes on «muchas gracias», button «Ролевая игра ✓»); unit 1 via practice → «К ролевой игре» (tip chosen from practice slips), «Quiero una Coca-Cola» → no chip, «¿Me pones…?» → chip, «Закончить разговор» → summary with «пока не прозвучало»; 390 px no horizontal scroll; no console errors. Found and fixed: one word *dejé* lit both targets of unit 3 (patterns overlapped); legacy «Начни новый сверху» banner after a unit role-play.
- Open for Roman: live check with Gemini / local model — does it keep the role, reveal hidden facts only when asked, finish on the outcome; naturalness of the 7 tasks.

## 2026-11-29 — C.3 slice 2: input dialogue + noticing step (scheduled run)
- Branch `agent/lesson-input` → PR into `agent/dev`. No open PRs, no comments (#27, #28 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries after 27.11. Sunday, ISO week 48 → ordinary day.
- Task: the input + noticing step of the lesson (C.3), for all 7 units (uniform, as Roman asked on 28.11). `curriculum/es/input/*.yaml`: short es-ES dialogue per unit (bar, classmate after classes, repair shop, flat + lift, rental viewing, empadronamiento, lunch before an exam) built on the unit's chunks; spans of target forms; 1 meaning + 2 form questions; transfer rules per grammar point.
- `core/lesson_input.py`: schema + validation (every grammar point highlighted, spans exist and do not overlap, meaning question first, ≥ 2 unit chunks in the dialogue, transfer ids exist); rule cards filtered by the learner's repertoire (ru only → only RU contrast; ru+en+it → three). API `GET …/units/{id}/input?user_id=`, `POST …/input/check`, `…/input/finish`; `/api/practice/{user}` also returns `input`. Grounding: morphosyntax §1, §6, §7; syllabus-design §3, §5; sla §4.
- UI: «Диалог» per unit, ▶ per line + whole dialogue (speechSynthesis, es-ES voice when present, slow 0.7), translation toggle, highlights + cards after the meaning question, summary → «К упражнениям».
- Found and fixed: on page load the program could render for the form defaults (en/B1 → «Для этого языка программы пока нет») when the placement request finished before the profile filled the form → `applyProfileToQuickForm` reloads the program when language/level changed. Also renamed the dialogue TTS helper (clashed with the existing `speak`).
- Tests: 331 → 349. Playwright: fresh DB, profile ru/en/it, unit 5: wrong meaning answer → answer + note, highlights and 2 cards appear, form questions, summary, «Диалог ✓», «К упражнениям» opens practice; 390 px (fixed: ▶ buttons stretched to full width); no console errors.
- Open for Roman: naturalness of the 7 dialogues (his ear); how TTS voices sound on his laptop/phone.

## 2026-11-28 — 5.7 Model scouting (scheduled run, Saturday of even ISO week 48)
- Branch `agent/model-scouting-2026-11-28` → PR into `agent/dev` «Модели: кандидаты на 28.11». No open PRs, no comments (#26 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries since 27.11 (22.11 overhaul, 23.11 address, 27.11 checkout already in `docs/learner`).
- `docs/models/scouting-2026-11-28.md`: 22.11 reports reviewed. Drop qwen3.5:4b-q4_K_M (18% / 6% detection, 28–34 s); replace granite4.1:3b (9% / 15%) by granite4.2:3b (2.2 GB Q4_K_M, Apache 2.0, Spanish listed); keep gemma4:e2b (best local, 48% with profile, but 0% on ser_estar / mood / clitic / preposition) and ministral-3:3b for one more night (42% detection, but category recall 6–9%); aya-expanse:8b pull failed (R2 error), retried. Not added: lfm3:1.7b (≤ 2B, LFM licence with a revenue threshold), mimo-v2.6 9B / inkling-2-mini 20 GB (over the limit).
- Found: the 22.11 night ran the **previous** `nightly_eval.ps1` (PowerShell parses the file before the script's own `git pull`): no LanguageTool run, no hybrid table, pull before the Ollama models. Fix: the script restarts itself once (`LINGMATE_NIGHTLY_RESTARTED`) with the same parameters when the pull changed it. Not run on Windows (no PowerShell in the cloud).
- `OLLAMA_THINK=auto` now also sends `think: false` for `granite4.2` (thinking on by default per IBM docs).
- Free APIs for 5.8: Groq's real cap is 200K tokens/day (+ 8K TPM); Cerebras now listed as free by third parties (14.11 said $5 trial) → unverified; SambaNova needs a card.
- Tests: 328 → 331. No UI change → no Playwright pass.
- Open for Roman: merge before Sunday 19:00; flash-lite with profile turns *Que aproveche* into *¿Qué aproveche?* (prompt work needs the held-out set first).

## 2026-11-27 — C.3 slice 1: controlled practice per unit (scheduled run)
- Branch `agent/lesson-practice` → PR into `agent/dev`. No open PRs (#25 merged, no comments). docs/feedback: nothing new after 2026-11-21. Friday, ISO week 48 → ordinary day.
- Notion: new 27.11 «Пропустить людей вперёд на кассе» → `docs/learner` (+ pattern row) + real case `roman-2026-11-27-checkout` (*pagar primeros* → *primero*, *objetos* → *cosas*); new RU→ES rule `ru_es.adverb_primero` (RU «первыми» agrees, ES adverb *primero* does not) so the case gets a transfer note.
- Task: C.3 first slice — the controlled-practice step of the lesson, auto-checked without an LLM (quota strategy). `core/practice.py` + `curriculum/es/practice/*.yaml` for units 1–3 (20 exercises: gap, choose, order, transform). Graded hints (syllabus-design §6), diff + short explanation on reveal (morphosyntax §2, §6), accent-only slips accepted with a note, result = `practised` not done (sla §6), summary sends the learner to the role-play.
- UI: «Упражнения» button per unit in «Программа», practice panel (one task at a time, word chips for order), summary «N из M с первой попытки» + «стоит повторить», result line under the unit.
- Tests: 285 → 309. Playwright: fresh DB, es, unit 2 — wrong ×2 on a gap (hint, then cue «h_ i__»), right on the 3rd; accent slip *movil* accepted with diff; order task via chips; summary + stored line in «Программа»; phone width 390 px; no console errors. Found: renderCorrection printed «✓ undefined» without `corrected` → server now returns `full_answer`.
- Open for Roman: naturalness of the exercises (his judgement).
- Follow-up 2026-11-28 (Roman in the session: «Да, надо записывать ошибки»): `practice/check` takes `user_id`; the first slip per exercise (attempt 1, non-empty answer) → error log `mode=practice` with the full sentence → corrected sentence. `error_log.summarize`: practice entries count per category (+ `practice` count, tooltip «Из них в упражнениях»), but persistence (days / span / recent / same form) uses free production only (sla §6). Optional per-exercise `error_category` (se me han → agreement). Tests 309 → 313; Playwright: unit 2 run → chips «время / вид · 3», «согласование», «орфография», no console errors.
- Follow-up 2026-11-28 (Roman: «Сделай, чтобы единообразие было»): practice for units 4–7 too (`es-a2-en-casa`, `es-a2-como-esta`, `es-a2-tramites`, `es-b1-buenos-deseos`, 7 each) → all 7 units, 48 exercises; same logging (tests: every unit has practice, every exercise of every unit logs a first slip with a valid category). Tests 313 → 328. Playwright 390 px: 7 «Упражнения» buttons, first task of units 4–7 opens and checks, no console errors.

## 2026-11-26 — C.2 slice 3: placement covers every unit (scheduled run)
- Branch `agent/placement-coverage` → PR into `agent/dev`. No open PRs (#24 merged, no comments). docs/feedback: nothing new after 2026-11-21. Notion: no new entries after 23.11. Thursday, ISO week 48 → ordinary day.
- Task: the defect found on 23.11 — the staircase asked the first 4 items of a level in YAML order, so a clear A2 pass probed only units 2–3 and never units 1, 4, 5, 6.
- `core/placement.py`: `_pick` (unprobed unit → new grammar point → new category at this level → YAML order), `grammar_units`, `COVER_UNITS`: a pass after the first block asks the 2 extra items while units of the level are unprobed; decision then by the 6-item rule (≥ 2/3). Stateless: the path depends only on the answers. `diagnose` → `unit_evidence` {unit: gap | right | untested}. Grounding: research-methods §3, §10 (content validity), §8 (item pools).
- Effect: clear A2 pass 8 → 10 questions, all 6 A2 units probed; A1 learner unchanged (8); B2 from A1 16 → 18. Side effect: units 2–3 no longer come out «похоже, знаешь» for a clear A2 pass (1 item per unit instead of 2; «known» still needs every grammar point right) → question for Roman.
- UI «Программа»: per-unit note «В тесте ответил верно — этот урок может пойти быстрее» / «В тесте этой темы не было — проверим в начале урока».
- Roman's answer in the session (option 3): «known» stays strict; units answered right are `unlocked` (open at once, not known). Clear A2 pass → start unit 1, units 2–6 «открыт», B1 «позже».
- Tests: 276 → 285. Playwright: fresh DB, es, A2 learner (10 questions, all A2 units probed, notes rendered), A1 learner (8 questions); phone width; no console errors.

## 2026-11-23 — C.1 slice 2: ser/estar + first relocation unit + «Программа» card (scheduled run)
- Branch `agent/curriculum-a2-slice2` → PR into `agent/dev`. No open PRs (#20–#23 merged, no comments). docs/feedback: nothing new after 2026-11-21 (handled in #22). Monday, ISO week 48 → ordinary day.
- Notion: new 23.11 «Адрес» → `docs/learner` (+ pattern row) + synthetic case `syn-spelling-en-direccion` (*direción* under EN *direction*).
- `curriculum/es/units/05-a2-como-esta.yaml` (ser = quality / estar = state; estar + participio with agreement; rental-ad culture note) and `06-a2-tramites.yaml` (¿Cuál es…? for data, su with usted, address format, empadronamiento / cita previa). B1 «Buenos deseos» renumbered to order 7 (file 07-…) so all A2 units come first.
- `placement.yaml`: +4 generic A2 items (PCIC-sourced) for the 4 new grammar points (test: every unit grammar point is diagnosable). Found: the staircase takes the first 4 items of a level in file order, so on a clear pass the new items are never shown → roadmap C.2 next slice (item selection covering unit grammar points).
- UI: card «Программа» (units in order, status chips «начать здесь» / «похоже, знаешь» / «открыт» / «позже» from the stored placement result), reloads on target-language change.
- Tests: 274 → 276. Playwright: fresh DB, es, placement as an A2 learner (8 questions) → program card shows «начать здесь» on unit 1, units 2–3 «похоже, знаешь»; no console errors; phone width: chips wrapped over the title → fixed (inline-block chips).
- Open for Roman: naturalness of the two units (his judgement), unit order on his path.

## 2026-11-22 — C.2 slice 2: generic placement test (docs/feedback/2026-11-21) (scheduled run)
- Branch `agent/placement-generic` → PR into `agent/dev`. Open PR #21 (research import, Roman's weekly task, no comments) — independent, not touched. Sunday, ISO week 47 → ordinary day. Feedback 2026-11-21 is this run's task (findings before features).
- `curriculum/es/placement.yaml`: the 12 items from Roman's situations replaced by generic ones written from PCIC inventories / CEFR CV 2020 (se le ha roto el móvil, vino, ¿puedes traer el postre?, ¿qué te pongo?, Disculpe…, el problema, ¿quitas el aire?, que tengas buen viaje, espero que te guste, me alegré de que vinieran, por lo tanto, tomar una decisión); A1/B2 contexts neutralised (no Roman / Rusia / pintxos / euskera); meaning item now Spanish-only (valid for any L1). +2 items (a1 ir al, b1 es importante que) → 31 items, ≥7 per level, ≥3 categories per level. Unit grammar points stay linked (units are curriculum topics; only the item contexts changed).
- `core/placement.py`: `Item.source` required (`PCIC <band> …` / `CEFR …`), `extra="forbid"` (stale `from_learner` fails), bank `calibration: provisional` → `provisional` in the diagnosis, UI line «Оценка предварительная…».
- Found while self-testing: the key sat at option 2 in 22/31 items, so "always click the 2nd button" placed a learner at B1. `Item.shown_options()` = stable per-item shuffle (salted sha256); now every fixed-position strategy ends as beginner (test).
- Notion: new 22.11 «overhaul» → `docs/learner` + synthetic case `syn-lexical-ru-overhaul` (RU calque *reparación capital* → *reforma integral*).
- Tests: 264 → 273. Playwright: fresh DB, es, 14 questions → B1 with provisional note; "always 2nd option" → A1 beginner; no console errors.
- Open for Roman: item wording and level placement (his and a teacher's judgement); calibration needs real users.
## 2026-11-22 — Research import: new course materials (scheduled run)
- Branch `agent/research-2026-11-22` → PR into `agent/dev`. 34 new files (Pragmatics 18, Research Methods 11, Semantic Analysis 3, Multilingual Education 1, Morphosyntax 1); 11 Pragmatics PDFs and the RM Unit 6 extra copies were scans → OCR (tesseract eng+spa).
- New `docs/research/pragmatics.md`, `docs/research/semantic-analysis.md`; `research-methods.md` §7–13 (Units 5–6), `multilingual-education.md` §8 (CLIL), `morphosyntax.md` further reading.
- ROADMAP: Pedagogy list + new 3.6 (vocabulary as chunks), 4.10 (speech-act lessons + pragmatic feedback), 5.9 (written CAF trends + feature-switch log).
- Skipped: Roman's own TBLT unit (Travel_TBLT_B1_Unit_Design.docx, Travelling_in_English_TBLT.pptx) → `excluded` in `_sources.json`.
- Notion «Чтения»: 34 cards; new options Курс = Pragmatics, Semantic Analysis; Темы = Pragmatics, Speech acts, Politeness, Culture, Vocabulary, Phraseology.
- Open for Roman: RU→ES pragmatic transfer points in pragmatics §6 are hypotheses to check.

## 2026-11-21 — C.2 Placement + diagnosis, slice 1 (scheduled run)
- Branch `agent/placement` → PR into `agent/dev`. No open PRs, no comments; #18, #19 merged. docs/feedback: nothing new after 2026-11-16. Notion: no new entries since 19.11. Saturday of odd ISO week 47 → ordinary day. Roman's 20.11 note: C.2 before more units, never assume a level.
- `curriculum/es/placement.yaml`: 29 receptive items (A1 6, A2 9, B1 7, B2 7; gap-fill + "what does it mean"), 12 built from `docs/learner` (se me han olvidado, traje/dejé in the repair shop, ¿me pones…?, Perdone with an older woman, la calefacción, quitar la calefacción, que te vaya bien, espero que haga, aunque llueva, presuntamente, implicar al público); each item → error category (1.3 contract) and, when a unit exists, its grammar point. 4 production prompts A1–B2.
- `core/placement.py` (pure): staircase 4 items/level, +2 when 2/4, pass ≥ 3/4 (or ≥ 4/6) → up, fail → down, stop between passed and failed level; start = profile level (only a starting point). Diagnosis: gaps up to the next stage (morphosyntax §10), suggested-known units (below the placed level or all their grammar answered right; receptive ≠ production, sla §6 → only suggested), start unit = first open unit with a gap at/below the placed level, else the next open unit. Stored in `settings.placement` with answers and production texts; `apply_level` is explicit.
- API: `POST /api/placement/{lang}/next` (stateless, answer key never sent), `/finish`, `GET /api/placement/{user}`. UI: card «Тест уровня» (options + «Не знаю», production textareas, checkbox «Поставить уровень в профиль»).
- Tests: 232 → 264 (staircase finds every level from every start, beginner, borderline block, gap → unit 2, API keeps the profile level unless asked).
- Playwright: A2-like learner who misses *se me han olvidado* → 8 questions, A2, start «Что случилось сегодня», no console errors; phone width checked.
- Open for Roman: item wording/level placement (his judgement), the production answers are stored but not scored yet (needs LLM → next slice).

## 2026-11-19 — C.1 Curriculum map, slice 1 (scheduled run)
- Branch `agent/curriculum-a2` → PR into `agent/dev`. Open PR #18 (eval night fixes, Roman's session, no comments) — independent, not touched. docs/feedback: 2026-11-16 handled in #17/#18; nothing else new.
- `core/curriculum.py`: pydantic `Unit` (id `es-a2-topic`, level, order, RU/ES titles, 1–3 can-do lines with CEFR CV 2020 scale + level, PCIC refs by inventory + band + item name, grammar points with one RU form tip + error categories from the 1.3 contract, 3–8 chunks, vocabulary, situations = existing scenario ids / headings in `docs/learner/` / seeds for 4.3, culture note, prerequisites). Cross checks: unique ids/orders, prerequisites earlier and not higher level. `next_units(done, level)` = open units up to the learner's next stage (morphosyntax §10); `units_for_category` links the error log (1.6) to units for C.4.
- Content: 5 units A2→B1 built from Roman's Notion situations: *En el bar* (¿me pones…?, tú/usted), *¿Qué has hecho hoy?* (perfecto for today, se me ha olvidado), *Ayer dejé una mochila* (indefinido irregular, dejar/traer/llevar), *En casa* (gender -ción / floors, poner/quitar la calefacción), *¡Que te vaya bien!* (B1: que + subjuntivo, espero que, ojalá).
- PCIC: grammar/nociones pages are blocked for automated reading (robots.txt); only *Funciones* (3.8, 4.3, 5.17) verified → section numbers only there (`verified: true`), others cited by name; `curriculum/es/SOURCES.md` says what is checked.
- New dependency: PyYAML (small, pure-Python fallback; the roadmap asks for YAML units).
- API: `GET /api/curriculum/{lang}?done=&level=`, `GET /api/curriculum/{lang}/units/{id}`. No UI yet → checked with uvicorn + curl, not Playwright.
- Notion: 2 new entries 19.11 («allegedly» → presuntamente/supuestamente; «надеюсь» → espero que + subj.) → `docs/learner` + synthetic eval cases `syn-mood-4`, `syn-lexical-en-4` (37 → 39) + transfer rule `en_es.presumir` (presumir = to boast).
- Tests: 202 → 222.
- Open for Roman: unit order and choice (is this the right A2→B1 path?), PCIC grammar numbers.
## 2026-11-16 — docs/feedback/2026-11-16 (eval night 15.11) fixes (scheduled run)
- Branch `agent/eval-night-fixes` → PR into `agent/dev`. No open PRs, no comments; #16 and #17 merged. Feedback 2026-11-16 is the task of this run (before new features). Notion: no new entries since 15.11.
- **§5** the 17% false positives of gemini-3.1-flash-lite (with and without profile) are one case, `syn-clean-aproveche`: the model "adds" the `¡` that `¡Que aproveche!` already has (original `Que aproveche!` / `Que` → `¡Que`). New `core.feedback.is_phantom_correction`: the `corrected` span is in the learner's message and every occurrence of `original` sits inside it → correction dropped in `LLMService._finish` (chat, lesson and eval). Replayed on all 163 saved corrections in `eval/reports/`: drops exactly these 2, no real detection lost; gold pairs of all eval cases are never flagged.
- **§3** `scripts/pull_candidates.ps1`: downloads missing candidates (list read from `origin/agent/dev`), `Start-Process` (no NativeCommandError noise), output through `python -m eval.logfilter` (keeps status lines and one 100% line per layer) into `pull-<date>.log`. The nightly no longer pulls first: it evaluates installed candidates, logs `not installed yet`, and calls the pull script at the end (`-PullFirst` = old order).
- **§1** `-MaxHours 9`: no new model run starts after the budget, compare/hybrid still written. **§4** archive moves only untracked reports that `origin/agent/dev` already has; `eval.run --date` + `compare/hybrid --date` keep one date per night.
- Not run on Windows (no PowerShell in the cloud) — needs Roman's next Sunday run. §2 (pause slow models) was already done in #17.
- Tests: 202 → 212. No UI change → no Playwright pass.

## 2026-11-15 — 5.7 LanguageTool pre-check + Roman's scouting answers (scheduled run)
- Branch `agent/languagetool` → PR into `agent/dev`. No open PRs; PR #15 merged. docs/feedback/2026-11-14 handled: §1 and §4 already done by Roman/Claude on agent/dev; **§3** `aya-expanse:8b` added to `eval/model_candidates.txt` with «NC licence — comparison only, not for production»; **§2** LanguageTool (this PR).
- `core/checkers/languagetool.py`: `LanguageToolChecker` (httpx, `LANGUAGETOOL_URL`, default public API; waits 3.5 s between calls on the public API, local server no wait; ≤2000 chars, only the sentence + `language` + `motherTongue`); `classify` maps LT rule/category + changed words to our categories (accent/¿¡/typos → spelling_accent, el↔la / a la↔al → gender, ser↔estar, articles, prepositions, clitics, other grammar → agreement, false friends → lexical + transfer), drops style/typography/colloquialisms; `combine` = policy "fill" (LLM wins, LT fills).
- `eval.run`: `--provider languagetool` (alone) and `--precheck languagetool` (live hybrid; LT failure does not fail the case; report counts filled turns; file `…-lt`). `eval/hybrid.py`: LLM alone → hybrid table from one night's saved reports (no extra model calls) with spelling_accent / agreement / gender recall and FP guard. `eval.compare` keeps precheck runs apart. Nightly: one LT run after Gemini + `hybrid-<date>.md` at the end (`-NoLanguageTool` to skip).
- The public LT API is not reachable from the cloud (proxy 403): mapping checked against LT's documented response shape + a local fake server; real rule ids may need tuning after Monday's report.
- Notion: 2 new entries 15.11 («even if» → aunque + subjuntivo; «engage the audience» → implicar al público, comprometer false friend) → `docs/learner` + 2 synthetic eval cases (`syn-mood-3`, `syn-lexical-en-3`; eval set 35 → 37) + transfer rule `en_es.comprometer`.
- Tests: 177 → 202. No UI change → no Playwright pass; CLI run by hand against a fake LT server.

## 2026-11-14 — 5.7 Model scouting (scheduled run, Saturday of even ISO week 46)
- Branch `agent/model-scouting-2026-11-14` → PR into `agent/dev` «Модели: кандидаты на 14.11». No open PRs, no comments; PR #14 merged → 1.6 marked `[x]`. docs/feedback: nothing new.
- `docs/models/scouting-2026-11-14.md`: 09.11 reports reviewed (flash-lite 86% detection / 0.9 s is the reference; qwen2.5:7b 14% / 13 s → dropped; gemini-2.5-flash answered 6/34 on the free quota). Local candidates (≤ 6.1 GB, Apache 2.0): gemma4:e2b, gemma4:e4b-it-qat, qwen3.5:4b-q4_K_M, ministral-3:3b, granite4.1:3b, ministral-3:8b. Skipped: aya-expanse (CC-BY-NC), Salamandra (not in the Ollama library), over-size tags. Evidence: 2505.06004 (Gemma line best small GEC), 2609.10810 (minimal-edit + few-shot), La Leaderboard. Free no-card APIs for 5.8: Groq and GitHub Models look best; Gemini/Mistral free tiers use prompts for training. Hybrid designs (LanguageTool pre-check, local dialogue + cloud correction) written down, not built.
- Tags/sizes came from the `registry.ollama.ai` mirror (ollama.com is not reachable from the cloud); not pulled here.
- `core/llm/ollama_provider.py`: `OLLAMA_THINK` (auto → `think: false` for qwen3*/deepseek-r1/magistral, otherwise field not sent); exact tag match in `_ping` (family-only match made `gemma4:e2b` look installed when only `gemma4:e4b-it-qat` was).
- Notion: new 14.11 «¿Abajo?» in the lift (*Sí, a la cero.*) → `docs/learner` + eval case `roman-2026-11-14-lift` (gender, lexical) + transfer rule `ru_es.gender_numbers_floors` (al cero / a la primera, planta baja = RU 1st floor); 06.11 heating entry got a 14.11 addition (*poner / quitar la calefacción*).
- Tests: 161 → 177. No UI change → no Playwright pass.
- Open: held-out set (5.7) before any prompt tuning; Roman's choice on gemini-2.5-flash in the nightly and on LanguageTool.

## 2026-11-13 — 1.6 Error log as learner corpus (scheduled run)
- Branch `agent/error-log` → PR into `agent/dev`. No open PRs, no comments; PR #13 merged. docs/feedback: nothing new (2026-11-11 handled in #13).
- Storage: new `error_log` table (`user_id`, `error_category`, `created_at`, JSON payload; index on user+category), `SCHEMA_VERSION` 2 — additive, v1 databases get the table on start; `JsonStore` gets `error_log.json`; JSON→SQLite migration copies it. `add_error` / `get_errors` on both stores (parity test). One-time backfill: mistake lines written since 1.3 (`orig → corr — expl [category]`) are parsed into the log; pre-1.3 free text is skipped; `mistakes` untouched.
- `main.py`: chat + lesson log the full structured correction (category, cf_type, transfer source, message, mode, scenario) — not fallback replies. `GET /api/progress/{user}/errors?window_days=7`.
- `core/error_log.py` (pure): per-category counts, trend (last window vs previous: up/down/flat/new), transfer sources, examples; **persistent** (sla §5): ≥3 distinct days, span ≥7 days, seen in the last 14 days — or the same original→corrected form on ≥2 days; **possibly avoided** (sla §4): A2/B1 structures (perfecto, indefinido, imperfecto, clitics, future, subjuntivo, condicional) with no surface marker in the learner's messages; only after ≥30 messages and only up to the learner's next stage (morphosyntax §10). Markers err towards "used" (false alarms are worse than misses).
- UI: card «Над чем поработать» under the dashboard: top categories with count + trend, a friendly "повторяется — потренируем отдельно" line, ≤3 possibly avoided structures (engagement §3: no guilt).
- Notion: 5 new entries 13.11 (Kinder labels, backpack repair, la percha, fíjate, se me ha olvidado) → `docs/learner/roman-spanish.md`; no utterances of Roman's own → no eval cases (the *me olvidé el paraguas* error on the page is a candidate synthetic case).
- Tests: 147 → 161. Playwright: seeded DB (5 errors over 12 days + 32 messages), 2 messages from `es_roman.jsonl` via the rule fallback, card rendered, no console errors.
- Open: thresholds (3 days / 7 days / 30 messages) are a first guess — Roman's judgement after a couple of weeks of real use.

## 2026-11-12 — docs/feedback/2026-11-11: eval with a learner profile (scheduled run)
- Branch `agent/eval-profile` → PR into `agent/dev`. No open PRs, no comments; PR #12 merged. Feedback 2026-11-11 (§1–3) is the task of this run, before 1.6.
- **§1** `eval.run --profile <name|path>`: `eval/profiles/roman.json` (ru L1, en C1, es-ES A2, relocated, Vitoria-Gasteiz, no Italian) validated as `LearnerProfile` → settings with `onboarding_completed`, so prompts get `profile_context` + `prompt_hints` and corrections get `transfer_note`, exactly as in the app. Cases in another target language keep their own settings. Report: header line «Profile: roman / none», `meta.profile`, file name `…-<model>-roman.json` (no-profile file unchanged, both kept). Unknown profile → exit 2 listing the available ones.
- **§2** `scripts/nightly_eval.ps1`: `-Profiles @("", "roman")` — every model runs without and with the profile; at the end `eval.compare` writes `eval/reports/compare-<date>.md`. Not run on Windows here (no PowerShell in the cloud) — needs Roman's next nightly.
- **§3** `eval/compare.py`: pairs reports of one date by provider/model, table without → with (detection, category recall, text match, false positives, transfer source, `lexical` + `register` recall, answered) with ↑/↓ direction. Caveat in the table: the `en` hints name *línea*, so `roman-*` cases are partly taught to the test.
- Notion: new entry 12.11 «abrigo / abogado / aguacate» → `docs/learner/roman-spanish.md` (vocabulary, no utterance → no eval case; SRS with pictures, candidate RU false-friend rule).
- docs/feedback: 2026-11-11 handled (this PR). 1.5 marked `[x]`.
- Tests: 138 → 147. No UI changes → no Playwright pass; CLI run by hand with `--provider rule` with/without profile + `eval.compare`.

## 2026-11-11 — 1.5 Transfer maps (scheduled run)
- Branch `agent/transfer-maps` → PR into `agent/dev`. No open PRs, no comments; PR #11 merged. Notion: no new entries since 07.11. docs/feedback: nothing new. Roman's C.8 hosting decisions (commit 5065a78) read; not started this run (roadmap order: 1.5 first).
- `core/pedagogy/l1_maps/`: `TransferRule` (category, RU title, source/target example, note per L1, prompt hint, markers on accent-folded text, kind `negative` | `bridge`). Maps: `ru_es` (articles, ser/estar, gender -ma and mismatches, aspect, subjunctive, clitics, pensar en, meal verbs + bridge ты/вы → tú/usted), `en_es` (línea/cola, embarazada, actualmente, realizar, librería, double consonants, esforzarse por, depender de, pensar en, to be, calques — from Roman's real errors), `it_es` (burro, salire + bridges stare, articles, congiuntivo, imperfetto, clitics). Another pair = one module.
- Matching: word-marker rules first; category-level contrast only from the source the model flagged, or the L1 when nothing was flagged (no guessing "English" for an unflagged error); bridges from any known language. `is_transfer` stays the model's call.
- `LLMService._finish` adds `correction.transfer_note`; prompts get `prompt_hints` (≤3 per language, ≤7 lines) only for onboarded learners — legacy and eval prompts unchanged.
- UI: contrast line ("по-английски «stand in line» → la cola" + note) and "Подсказка" line under the correction (chat + lesson share `renderCorrection`).
- Tests: 116 → 138 (all 3 real Roman errors get a note). Playwright with a fake provider: 3 messages from eval cases, notes rendered, no console errors.
- Grounding: morphosyntax §7, sla §4, multilingual-education §1.

## 2026-11-10 — 1.4 Noticeable feedback: diff view (scheduled run)
- Branch `agent/correction-diff` → PR into `agent/dev`. No open PRs, no comments; PRs #8–#10 merged. Notion: no new entries since 07.11. docs/feedback: nothing new.
- `core/feedback.correction_diff(original, corrected)` → segments `equal/del/ins`. Words are aligned ignoring case and accents (so `Donde esta` → `¿Dónde está` marks only `¿`, `ó`, `á`); a word with the same stem is refined to letters (`cansado` → `cansada` marks `o`→`a`); different words are swapped whole (`la` → `el`, `Soy` → `Estoy`). Grounding: morphosyntax §2 (recasts of morphosyntax go unnoticed unless the changed morpheme is marked), §6 (textual enhancement).
- `LLMService._finish` adds `correction["diff"]` (empty for legacy string corrections); the progress log is unchanged (one text line).
- UI: correction block under the reply with struck red deletions, bold green insertions, full corrected sentence, category/transfer tags and explanation; legacy corrections keep the old text.
- Tests: 72 → 116 (diff reconstructs both sides on all 34 eval cases). Playwright: rule fallback + 3 mocked corrections, no console errors.
- Decision: 1.4 left `[~]` — the "consistently highlight target forms in bot replies over weeks" half of §6 needs the error log (1.6) to know the learner's target forms.

## 2026-11-09 (2) — C.8 step 1: hosting comparison (same scheduled run)
- Branch `agent/hosting-comparison` → PR #10 into `agent/dev` (docs only, independent of PR #9).
- `docs/hosting/comparison-2026-11-09.md`: Render+Neon, Hetzner VPS, Fly.io, Oracle Always Free, Render+Supabase, Koyeb — cost, card, sleep/cold start, EU, backups, code changes, ops. Facts from vendor docs + 2026 third-party write-ups (some pages blocked: Fly docs, Render regions — marked as unverified).
- Recommendation: €0 start = Render free web + Neon free Postgres (Frankfurt) + own nightly export (needs a `PostgresStore`); always-on ≈€3–8/month = Hetzner/Fly + SQLite as is. Not: Oracle (idle reclaim, 2026 cut), Supabase (weekly pause), Render Postgres (deleted after 30 days).
- C.8 marked `[?]`: 4 questions for Roman in the doc.

## 2026-11-09 — Daily-quota stop for eval + app (scheduled run)
- Branch `agent/eval-quota-stop` → PR #9 into `agent/dev`. Open PR #8 (Roman's nightly reports, no comments) read: its finding 2 (gemini-2.5-flash: 20 req/day free tier, then 28 cases × ~51 s of useless retries) handled here.
- `core/llm_service.quota_pause_s()`: a 429 whose RetryInfo/`retry in …` is > 5 min, or a per-day quota, is not retried; the provider is skipped until the reset time (default 1 h). Short per-minute 429s and 503s keep the old backoff. In the app: no wasted call per message once the daily quota is gone (next provider in the chain / fallback).
- `eval.run`: after a per-day quota the remaining cases are marked `skipped` (provider failures, not scored), summary `quota_stopped`, Markdown says "Stopped early".
- Not done (later, needs live check): PR #8 finding 3 (all models miss `register` + `lexical`) → prompt examples; PowerShell `NativeCommandError` noise in `nightly_eval.ps1`.
- Notion: no new entries since 07.11. docs/feedback: nothing new.
- Tests: 69 → 72. No UI changes → no Playwright pass; CLI run by hand with `--provider rule`.

## 2026-11-08 — docs/feedback/2026-11-08 (first local eval) fixes (scheduled run)
- Branch `agent/eval-fixes` → PR #7 into `agent/dev`. 1.3a marked `[x]` (PR #6 merged). No open PRs, no comments.
- Feedback 2026-11-08 handled: **§1** report names: extensions appended as text (no `with_suffix`), `:`/`/` → `-`, dots kept: `2026-11-08-gemini-gemini-2.5-flash.json`, `…-ollama-qwen2.5-7b-instruct.json`; test with 4 model names. **§2** provider failures are excluded from all quality metrics (summary has `answered` + `provider_failures`; Markdown lists failures in their own section); `--sleep` between cases (default 4 s gemini, 0 otherwise); eval-only backoff 5/15/30 s on 429/503 (`LLMService.retry_delays`; the app keeps one 1.5 s retry). So the 08.11 Gemini numbers (14–17 failures scored as misses) were understated: re-run needed. **§3** noted: qwen2.5:7b-instruct = 7% detection, 18 s/answer → not usable for corrections; replacement is 5.7 scouting (next even Saturday). **§4** `eval.run` reconfigures stdout/stderr to utf-8 (`errors=replace`); test with a cp1251 console. **§5** new diagnostics `transfer_flagged_rate` / `transfer_source_filled` to see whether models set `is_transfer` and name the language at all; contract now says `transfer_source` is required when `is_transfer` is true (needs live check).
- Notion: no new entries since 07.11.
- Tests: 62 → 69. No UI changes → no Playwright pass; CLI run by hand with `--provider rule`.

## 2026-11-07 — 1.3a Evaluation harness (scheduled run)
- Branch `agent/eval-harness` → PR #6 into `agent/dev`. 1.3 marked `[x]` (PR #5 merged). No open PRs, no new comments.
- `eval/run.py` CLI: `python -m eval.run --provider gemini|ollama|rule [--model M] [--id CASE] [--cases F] [--out DIR]`. Uses `LLMService.free_talk` with the real prompts + `normalize_correction`, so the eval measures what the app does. Writes `eval/reports/<date>-<provider>-<model>.json` + `.md`. Exit 2 with a hint if the provider is not configured. Keys only from env/.env; scrubbed from error strings.
- `eval/scoring.py` (pure): detection, case-level category recall, category precision (wrong category / correction on correct input = FP), corrected-text match vs `acceptable` (punctuation-insensitive, accent-sensitive; fragment substitution), false-positive rate on correct input, transfer-source accuracy, latency; provider failures counted separately.
- Dataset: `es_synthetic.jsonl` — 25 error cases (every category ≥2) built from Roman's situations + 6 correct utterances (`expect_correction: false`, e.g. *porfa* in a café, feedback §5). Schema check extended. Total 34 cases.
- Rule baseline: 0% detection (expected: fallback never corrects) — the floor for comparisons.
- Notion: new entry 07.11 «Виды молока» → `docs/learner/roman-spanish.md` (vocabulary; feeds 4.1 café chunks).
- Docs/feedback 2026-11-05: all items already handled or moved (see 2026-11-06); nothing new.
- Tests: 51 → 62. No UI changes, so no Playwright pass this run; CLI run by hand (rule OK, ollama → exit 2).
- Open: real-model runs + weekly night task on Roman's computer (his decision).

## 2026-11-06 — 1.3 Structured corrective feedback + Roman's test findings (scheduled run)
- Branch `agent/structured-feedback` → PR into `agent/dev`. 1.2 marked `[x]` (PR #2 merged). No open PRs / comments.
- `core/feedback.py`: contract (`original`, `corrected`, `error_category` ×12, `cf_type` ×5, `is_transfer`, `transfer_source`, `explanation` in L1) + tolerant `normalize_correction` (legacy strings, aliases like "spelling"→`spelling_accent`, bad enums → safe defaults, self-identical "corrections" dropped). Both system prompts get the same contract block.
- Feedback 2026-11-05 handled: **§1** one retry with 1.5 s backoff on 503/429/UNAVAILABLE before the next provider; responses carry `source` + `model`; UI label under replies with `?debug=1`. **§4** prompt: correct only the current `message`, never earlier turns. **§5** prompt: colloquial forms (*porfa*, tú with a barman) are not register errors. **§3** partly: free-talk prompt asks to respond to the learner's content, not repeat itself, not assert unsure cultural facts (needs live check). **§2** covered by contract (EN calques as lexical transfer) — needs live check. **§6, §7** moved into roadmap 4.1 / 4.2.
- Progress log still stores one readable line per correction (`original → corrected — explanation [category]`); the structured error log is 1.6.
- Notion: 3 new entries (05.11 cenar, 06.11 postal, 06.11 calefacción) → `docs/learner/roman-spanish.md`; vocabulary questions, no eval cases.
- Tests: 36 → 51.
- Open: whether real models follow the contract (Gemini / qwen2.5) — Roman's local check; then 1.3a.

## 2026-11-04 — 1.2 Learner profile + onboarding (scheduled run)
- Branch `agent/learner-profile` → PR into `agent/dev`. 1.1 marked `[x]` (PR #1 merged).
- `core/profile.py`: `LearnerProfile` (whole repertoire with levels incl. L1, target + variant + level, goal enum, country/city, interests, daily goal 5–60 min, feedback timing, "who do you want to be" ≤300 chars). Stored inside the existing `user_settings` JSON (no schema change); legacy keys kept so prompts/old endpoints work.
- API: `GET /api/profile/{user}`, `POST /api/profile`; `/api/setup` now **merges** into existing settings so the quick form does not wipe the profile.
- Prompts: `profile_context()` appends repertoire (other languages as possible transfer sources), goal, place, interests and ideal self to free-talk and lesson system prompts; empty for users without onboarding (prompts unchanged).
- UI: onboarding card (Russian labels) shown on first visit / until completed; «Мой профиль» button reopens it. Self-tested with Playwright: no console errors.
- `feedback_timing` is stored but not yet acted on: the feedback policy (3.2) will use it.
- Notion: new entry 03.11 «adelante» added to `docs/learner/roman-spanish.md` (comprehension question, no eval case).
- Tests: 22 → 36 passing.
- Open: none blocking; see PR «Что проверить руками».

## 2026-11-02 — 1.1 SQLite storage (scheduled run)
- Branch `agent/sqlite-storage` → PR into `agent/dev`.
- `SqliteStore` in `core/storage.py` with the exact `JsonStore` interface; `make_store()` picks SQLite by default (`LINGMATE_STORAGE=json` keeps the old files, `LINGMATE_DB_PATH` moves the DB). Auto-imports old JSON on first start with an empty DB; JSON files are only read. Manual: `python -m core.migrate_json`.
- Decision: mistakes/vocabulary/settings/lessons stored as JSON payload columns, so structured corrections (1.3) and the richer profile (1.2) need no schema change; 1.6 can add indexed category columns later. `schema_version` table for future migrations.
- Notion: new situation 02.11 «¡Que aproveche!» added to `docs/learner/roman-spanish.md` (no utterance → no eval case).
- Tests: 15 → 22 passing (parity test JsonStore vs SqliteStore, migration, CLI, auto-import).
- Open: none.

## 2026-11-01 — Learner data, reminders decision, model comparison (manual session with Roman)
- Added `docs/learner/roman-spanish.md` (from Notion page 40afd66e…, plus errors from chats) and `eval/cases/es_roman.jsonl` (3 gold cases) with `tests/test_eval_cases.py`. 15 tests passing.
- Roman decided reminders (2.4, `[?]` removed): browser push 3–4/day + one daily email (~15:00 or ~20:00).
- New 5.6 model comparison; Research Methods project note (Roman writes it himself).
- Finding: many of Roman's errors transfer from English, not Russian.

## 2026-11-01 — More research (manual session with Roman)
- Added `docs/research/multilingual-education.md`, `phonetics.md`, `research-methods.md`.
- Roadmap: repertoire drop-in (3.5), real-life missions (4.8), intercultural notes (4.9), data ethics (5.5), new Phase 6 pronunciation.
- These three courses are still running; more material may come.

## 2026-11-01 — Research + roadmap update (manual session with Roman)
- Added `docs/research/sla.md`, `docs/research/syllabus-design.md`, `docs/research/engagement.md`.
- Roadmap restructured: product vision for general users (Roman = reference user), new Phase 1.2 learner profile/onboarding, Phase 2 daily habit + Yuji, scenario templates parametrised by place/goal.
- Roman's decisions: keep Yuji; Spanish/Roman path first, generalisation later but designed in.
- Open: reminder delivery channel (roadmap 2.4); Multilingual Education and Phonetics material still to come.

## 2026-11-01 — Setup (manual session with Roman)
- Created `agent/dev` from `main` (main = defended bachelor's thesis version, frozen).
- Added `CLAUDE.md` (agent rules), `ROADMAP.md`, `docs/research/morphosyntax.md` (distilled from the LAMS course *The Acquisition of Morphosyntax*).
- Baseline: 14 tests passing.
- Schedule: Mon/Wed/Fri 22:00 Europe/Madrid.
- Open: material from the other LAMS courses (SLA, Syllabus Design, Multilingual Education, Phonetics) still to be added to `docs/research/`.
