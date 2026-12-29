# Agent log

Newest entries at the top. Each scheduled run appends one entry: date, roadmap item, PR link, decisions made, open questions.

---

## 2026-12-29 (41) — 3.5 slice 2: the learner's own words into the warm-up (scheduled run)
- Branch `agent/own-words` from `agent/dev`. No open PRs, no comments. Tuesday → ordinary day. Notion: page last edited 27.12, all entries already in `docs/learner`. docs/feedback: nothing new.
- L.8 waits for Roman's first teacher run (`--limit 50`), so the next roadmap slice that needs no live model: 3.5 «В повторение».
- Decisions: always form recall (L1 cue → Spanish), so «что значит X» is turned round; the article stays part of the answer (gender is a frequent RU→ES error, semantic-analysis §1); variants split on « / », «;», «или», «o» before an article; > 8 words = a sentence, refused rather than cut; list full (300) → refused, never drop the learner's words; a removed card comes back with its review history when added again.
- Self-test: app without keys, Chromium 412 px: answer card from «¿Cómo se dice салфетки?» (injected — offline there is no `say`), «В повторение» → «✓ В повторении — спрошу в разминке с завтра», deck +1, due tomorrow; card made due → warm-up shows «твоё слово из разговора», *servilletas* without the article → again with diff + example; «Убрать карточку» shown. No console errors. Seen: a fresh browser shows target language «en» in the form though the profile says es (not changed here).
- Tests 931 → 939.

---

## 2026-12-28 (40) — L.8 (a) slice 3: teacher for Yuji's replies (live)
- Branch `agent/teacher-replies` **from `agent/cows-importer` (PR #122)**. Roman (live): «Какие у нас есть варианты? Давай исследовать и найдём учителя» → options sent; answer: «тот, который ты считаешь лучше, или комбинация».
- Terms read today (`docs/models/teacher-2026-12-28.md`): Gemini API forbids developing competing models → out; Gemma 4 Apache 2.0; Cloudflare defers to model licences; NVIDIA evaluation licence bars training other models on outputs; Groq does not restrict outputs; gpt-oss Apache 2.0 but mostly English.
- Choice: Gemma 4 26B-A4B on Cloudflare (best in our 24.12 eval: 85 % / 0 % false positives), Kaggle fallback. Teacher writes only the reply; the correction stays our label.
- `finetune/teacher.py` + tests (fake teacher). Training examples use the app's free-talk prompt without profile parts (codes «es» / «ru» as in the app). Tests 918 → 931. No UI change → no browser self-test.
- Open: replies per day on the Cloudflare quota (Roman's first `--limit 50` run); fit of Gemma 4 26B in Kaggle GPU memory.

---

## 2026-12-28 (39) — L.8 (a) slice 2: real learner errors from COWS-L2H (scheduled run)
- Branch `agent/cows-importer` from `agent/dev`. No open PRs, no comments. Monday → ordinary day. Notion: page last edited 27.12, all entries (incl. 19.11 allegedly, 22.11 overhaul, 27.12 тихий) already in `docs/learner`. docs/feedback: nothing new.
- `docs/models/learner-corpora-2026-12-27.md` was referenced in ROADMAP / log but not in the repo (lost from the 27.12 live session) → rebuilt; COWS-L2H licence re-checked in a clone (Apache-2.0, no NOTICE); CEDEL2 line kept from 27.12, not re-checked.
- Cause found: `.gitignore` had `models/` (for GECToR in the repo root), which also matched `docs/models/` → the 26.12 scouting note (`docs/models/scouting-2026-12-26.md`) never reached the repo either. Rule narrowed to `/models/`; the scouting note stays on Roman's computer only if the live session saved it there.
- GitHub is reachable from the cloud, so the importer was built and measured on the real corpus (clone in the scratchpad, nothing committed).
- Decisions (precision over volume, false-positive target ≤ 5 %): one edit per sentence pair or drop; rules only, no guessing — dropped subject pronouns (*Ella es* → *Es*), word swaps (style or lexical?), *me → le* / *nos → me* (who is meant), conditional ↔ future and *gana → ganó* (tense, not agreement) are not labelled; sentences with `*CITY*` placeholders dropped; only L1 English + L2 courses; `is_transfer` false.
- Numbers: 2,881 essays → 1,642 used → 34,050 sentence pairs → 2,421 error + 2,421 clean examples; whole dataset 5,946 rows, 2,829 with an error (was 1,104 / 408). spelling_accent still the largest (974 total).
- Tests 896 → 918. No UI change → no browser self-test.
- Open: where Yuji's replies for (b) come from (teacher model + its terms) — Roman.

---

## 2026-12-27 (38) — nightly eval: pull candidates at the start (Roman, live)
- Branch `agent/nightly-pull-first` from `agent/dev`. Found while collecting the 27.12 reports (PR #119): `gemma4:e2b-it-qat` was "not installed yet" for the third Sunday; the last `pull-*.log` is 06.12. The pull step ran only at the very end and the long nights (compat providers, OpenRouter retrying 429 for ~1 h) did not reach it. Roman pulled the model by hand on 27.12.
- Roman: «можешь поставить в начало». `scripts/nightly_eval.ps1`: `pull_candidates.ps1` now runs before the Ollama runs (after the self-update restart), log `pull-<date>.log`; only missing models are pulled, so a normal night loses seconds. `-PullFirst` → `-PullLast` (old order). `scripts/README.md` updated; test in `tests/test_eval_night_fixes.py`. Tests 895 → 896.
- Open: Task Scheduler limit should stay above `-MaxHours 9` (README says 10 h); Roman may raise it himself.

---

## 2026-12-27 (37) — L.8 (a) slice 1: dataset builder for a small correction model (scheduled run)
- Branch `agent/finetune-dataset` from `agent/dev`. Open PRs: only #117 (research notes, no comments); no comments on #115 / #116. Sunday, ISO week 52 → ordinary day.
- Notion: new entry 27.12 «Тихий / тихо» → `docs/learner/roman-spanish.md` (+ pattern row), synthetic eval case `syn-lexical-ru-silencioso` (*Habla más silencioso* → *más bajo*), map rule `ru_es.tikho` (marker only for speaking verbs: *habla tranquilo* = calmly is correct).
- docs/feedback/2026-12-24 (chain decision): task 3 done — `/privacy` names Gemini → Groq → Cohere, facts from console.groq.com/docs/your-data and cohere.com/enterprise-data-commitments (read today), version 2026-12-27, still a draft for Roman. Task 1 noted in 5.8: no background job calls a model yet, so the setting would be dead code. Task 2 waits for eval numbers.
- L.8 (a): injectors instead of free generation — every error is deterministic, one per example, with the map's note as explanation; universal slips (accents, ¿, agreement) get one learner each so they do not swamp transfer. Found while checking samples: *¿Ya es lista?* is grammatical (ser listo = clever) → *list-* out of the estar→ser trigger; *más grande de el otro* → contraction *del*; RU and EN ser/estar gave Roman the same sentence twice with different sources → one label per (sentence, learner).
- Numbers: 348 sentences (354 minus 6 eval cases) → 1,104 rows, 408 with an error (spelling_accent 306, article 77, ser_estar 51, preposition 18, gender 16). Too small and skewed for a LoRA; reported instead of padding.
- Self-test: `/privacy` in Chromium (412 px): 3 providers, version 2026-12-27, no console errors. Tests 873 → 895.
- Roman (live, after the PR): on-device model = same as on the computer (reply + correction); data from corpora. Licence check → `docs/models/learner-corpora-2026-12-27.md`: COWS-L2H Apache-2.0 → next importer; CEDEL2 CC BY-NC-ND → not for training.

---

## 2026-12-26 (36) — 5.7 model scouting (scheduled run, Saturday of even ISO week 52)
- Branch `agent/model-scouting-2026-12-26` from `agent/dev` (no open PRs). Notion: page last edited 18.12, all entries already synced. docs/feedback: nothing new (2026-12-24 chain decision tasks still open, task 5 done here).
- `docs/models/scouting-2026-12-26.md`: no new local candidate (nothing ≤ 8B with Spanish evidence; no small Qwen4) → `eval/model_candidates.txt` unchanged apart from a note; gemma4:e2b-it-qat has no report on 13.12 or 20.12 though the tag exists → Roman checks `ollama list`.
- Read from the 20.12 reports: Gemini 3.1 Flash-Lite's 29 % false positives are `syn-clean-cola` (*Perdone* → *Perdona*) and `syn-clean-chaval` (*Su* → *Tu*): register "corrections" of correct sentences → input for decision task 2, no prompt change before the held-out set.
- Groq free tier 10 RPM / 100 RPD / 200K TPD per model, confirmed on console.groq.com/docs/rate-limits (organization-wide). Eval pace (7 s) fits. Cost of the paid tier for later: ≈ $0.0005 per chat turn (prices.yaml × L.1 tokens).
- Code: `_retry_after_s` also reads "try again in 14m24s" (Groq 429 body) → a daily-limit pause lasts the real window instead of the 1 h default; `compare_free_models.ps1` model lists trimmed (Cloudflare: 5 not-yet-run models first; NVIDIA timeouts + OpenRouter out). Tests 869 → 871. No UI change, so no browser self-test.

---

## 2026-12-25 (35) — L.3 slice 1: daily spend cap for the instance (scheduled run)
- Branch `agent/daily-budget-cap` from `agent/dev` (no open PRs, no comments on #112–#114). Notion: page last edited 18.12, all entries already synced. docs/feedback: nothing new.
- Built on L.1's token log: today's spend is rebuilt from `llm_usage` once a day, then grows with each stored call; over `LINGMATE_LLM_DAILY_BUDGET_USD` the model is off for everyone until the next UTC day (lessons, practice, warm-up unaffected).
- Decisions (reversible, default off): unpriced models (Cohere) count at the highest known price so a missing price cannot leak the cap; the owner is not exempt (it is a money cap, unlike the per-learner limit); `/healthz` shows only ok / paused and never reads the database (Neon scale-to-zero). The value is Roman's: commented out in render.yaml.
- Self-test: app with a local fake OpenAI-compatible server (model priced as gemini-3.1-flash-lite), cap $0.0008, Pixel 7, 3 messages from `es_roman.jsonl` → 2 model replies, the 3rd in simple mode with the pause note; `/healthz` → paused; one ALERT line in the log (the cap printed as $0.00 → now 4 decimals). No console errors. ≈ $0.00045 per chat turn, matches L.1.
- Tests 861 → 869.
- Roman (live, 26.12): cap $1 a day, «чтобы приложение окупалось практически на каждом этапе» → set in render.yaml, principle noted in L.3.

---

## 2026-12-24 (34) — L.1 slice 1: token log + cost report (scheduled run)
- Branch `agent/cost-per-learner` from `agent/dev` (no open PRs, no comments). Notion: no new entries since 18.12 (already in `docs/learner`). docs/feedback: nothing new (2026-12-24 chain decision is handled / in the roadmap).
- Counts only, never texts: one row per model call (kind, provider, model, tokens in / out, estimated). Kept per thread in `LLMService` because the service and the providers are shared by FastAPI's threadpool; main.py stores them after each chat / lesson / warm-up judge call and a storage error never breaks a reply.
- Prices looked up 2026-12-24: Gemini 3.1 Flash-Lite $0.25 / $1.50 (ai.google.dev pricing), Groq gpt-oss-120b $0.33 / $0.71 (console.groq.com, raised 01.12), 3.6 / 3.8 Flash $0.75 / $3.75 until 31.12 then $1.50 / $7.50. Not found: gemini-2.5-flash, Cohere Command A (no per-token price on cohere.com) → the report lists them as «нет цены».
- Self-test: app with a local fake OpenAI-compatible server (real prompts, usage = prompt chars / 4), 2 chat messages from `es_roman.jsonl` in Chromium → 2 rows, ≈1,200 input tokens per chat turn; report OK; no console errors. At Flash-Lite prices that is ≈ $0.0005 per turn, ≈ $1 / month at 60 turns a day — matches the rough estimate, to be checked on real logs.
- Privacy draft: one line about the usage record; version 2026-12-24. Tests 847 → 861.

---

## 2026-12-24 (33) — 3.11 slice 8: the remaining dialogues use their chunks (live)
- Branch `agent/dialogue-chunks-3` from `agent/dev` (all of #99–#109 merged). Roman (live): «можешь сделать» — option 1 of the three proposed (content, no new feature).
- Six dialogues edited within the 12-line limit, every notice / question still valid; new notices where a new form of the unit's grammar appears («He salido», «dejé ayer», «más grande que»). The bar's milk question now comes from the learner («¿Tenéis leche de avena?»), the friend orders cola with ice and lemon in one line — the meaning question's answer stays true.
- 88 / 96 chunks now in their dialogue; the 8 left need a scene of their own. Tests 846 → 847.

---

## 2026-12-24 (32) — 6.2 slice 2: record a vowel in the browser (live)
- Branch `agent/vowel-recorder` **from `agent/vowel-analysis` (PR #108)**. Production after perception (phonetics §2): the recorder sits under the listening quiz.
- WAV made in the browser (decodeAudioData + 16-bit PCM), so no ffmpeg on the server; the recording is sent once and not stored.
- Self-test (Pixel 7, Chromium fake microphone = a beep): click 🎤 a → API 200, tip + «0 из 100» + chart with the point clamped at the edge; the selected voice button looked disabled (class «on») → «primary»; added a one-line legend under the chart. No console errors. Real voices: only Roman can check.
- Tests 846 → 847 (page chart norms = server norms).

---

## 2026-12-24 (31) — 6.2 slice 1: vowel analysis on the server (live)
- Branch `agent/vowel-analysis` **from `agent/planning-move-variants-2` (PR #107)**. New dependency approved by Roman 2026-11-20 (Parselmouth); added to requirements.txt.
- Norms looked up and read from the paper (Chládková, Escudero & Boersma 2011, Table I, p. 421); its SDs are between-speaker factors, so «close» uses a wide 3-SD band (single tokens and phone mics spread more; intelligibility goal, phonetics §4).
- Found while testing: a synthetic 3-resonator vowel fooled Burg (/i/ F2 1750 instead of 2195) — the test signal now has F4–F5 and a glottal tilt like real speech, then all 10 vowel × voice cases land within 8 %.
- `voice` = low / high voice range, not a gender question. Tests 831 → 846.

---

## 2026-12-24 (30) — 4.3 slice 2: phone shop variants + «before the move» email project (live)
- Branch `agent/planning-move-variants-2` **from `agent/planning-move-variants` (PR #106)**.
- Centro de salud got no planning variant: being ill is not something one plans from abroad.
- Projects filtered by goal in `/api/projects`, but a started project stays visible after a goal change (no lost work). Tests 827 → 831.

---

## 2026-12-24 (29) — 4.3 slice 1: «planning to move» role-play variants (live)
- Branch `agent/planning-move-variants` **from `agent/dialogue-chunks-2` (PR #105)**. 3.11 has only content work and the §20 coverage check left (the latter needs a frequency list → later), so on to 4.3.
- Design (reversible, additive): a variant only reframes the task; language work (chunks, targets, form tip) is the unit's, so the curriculum does not fork per goal. Goals validated against `core.profile.Goal`.
- Content: the bank facts for non-residents (certificado de no residencia, cuenta de no residente) are real Spanish practice in general terms; fee and hours are fictional, as in the base task.
- Tests 822 → 827 (API route already passes the settings to build_lesson).

---

## 2026-12-24 (28) — 3.11 slice 7: three more dialogues + placeholder chunks (live)
- Branch `agent/dialogue-chunks-2` **from `agent/dialogue-chunks` (PR #104)**.
- Chunk matching: «…» = 1–4 words (the e-mail chunk); a capitalised imperative needed its notice text adjusted («Gira»). Directions changed so the answer to the meaning question stays true (straight, right at the lights, across the square, opposite).
- Left: chunks that need a scene of their own (pedir cita, devolver el billete, the landlord's ad) — better in the role-plays than squeezed into a 12-line dialogue. Tests 821 → 822.

---

## 2026-12-24 (27) — 3.11 slice 6: dialogues use their key chunks (live)
- Branch `agent/dialogue-chunks` **from `agent/massed-chunks` (PR #103)**.
- Content edits, kept within the 12-line dialogue limit, every notice and question still valid: centro de salud (fever «desde hace dos días», «estoy resfriado» → the doctor «No es un resfriado», «¿Cada cuánto lo tomo?» asked, justificante as its own question), cómo está (the light, the closed shop), me lo llevo («¿la tienen en otro color?», «No las veo, ¿me las enseña?»). The rug stays la alfombra: its RU/ES gender clash is the point of the form question.
- Not done: «Quería pedir cita con el médico de cabecera» needs a reception scene (no room in 12 lines); the other units are left for a next slice. Tests 819 → 821.

---

## 2026-12-24 (26) — 3.11 slice 5: key chunks made noticeable in the input step (live)
- Branch `agent/massed-chunks` **from `agent/type-b-words` (PR #102)**. Roman (live, 24.12): «продолжай, делай как можно больше, чтобы не страдало качество»; agreed with the burden tags (#100).
- Found: most dialogues use each key chunk once and 1–5 chunks of a unit not at all, so §22's massed encounter is not there yet; this slice makes the encounter noticeable and shows the gap; rewriting dialogues for 2–3 uses per chunk is the next slice (content work).
- Self-test (Pixel 7): «Busco piso» → «Фразы урока» block, ¿Hay ascensor? «В диалоге: 2 раза» with both lines marked; first wording «встретится в упражнениях» was not guaranteed → «запомни фразу целиком». No console errors. Tests 817 → 819.

---

## 2026-12-24 (25) — 3.11 slice 4: type-B words (live)
- Branch `agent/type-b-words` **from `agent/meaning-recall` (PR #101)**. Roman (live, 24.12) confirmed the list alta, baja, cita, recibo, cuota. Grounded in semantic-analysis §24.
- Examples written for es-ES, B1-ish situations of the A2 units (trámites, centro de salud, piso, tienda de móviles); baja has two senses (больничный / отказ от услуги). recibo's everyday side is «yo recibo» — the clash a learner actually meets.
- No new UI beyond a card label «особый смысл слова». Tests 814 → 817.

---

## 2026-12-24 (24) — 3.11 slice 3: meaning recall judged by the LLM (live)
- Branch `agent/meaning-recall` **from `agent/burden-tags` (PR #100)**. Roman (live, 24.12): «пусть тратит квоту». Grounded in semantic-analysis §21 (McLean 2021).
- Decisions (reversible): the judge accepts RU or EN, free translations and typos, strict on missing parts; one call per non-exact answer, counted in the daily fair-use limit; no accepted-variant memory (Russian variants must not count as right in the Spanish steps).
- Found while thinking it through: without a model the meaning step could never be passed → shown as the hint step then; offline pack and sync do the same.
- Self-test (Pixel 7, no keys, before the fallback): «шаг 2 из 4: что значит», Spanish phrase shown, RU answer → «Не могу проверить» + phrase + meaning; no console errors. Tests 810 → 814.

---

## 2026-12-24 (23) — 3.11 slice 2: learning-burden tags (live)
- Branch `agent/burden-tags` **from `agent/recall-ladder` (PR #99)**. Roman (live, 24.12): meaning recall → LLM judge, quota is fine; type-B list confirmed. Grounded in semantic-analysis §23.
- Tags are the agent's judgement for an RU + EN C1 speaker (reversible, in the unit YAML): cognate when the key word is transparent (radiador, formulario, certificado), false friend with a note (dirección ≠ direction, permanencia ≠ permanence, firmar ≠ «фирма»), opaque for frames / idioms (¿Me cobras?, Me lo llevo, Pase lo que pase).
- No new UI: the existing card tag line and explanation show it. Tests 806 → 810.

---

## 2026-12-24 (22) — 3.11 slice 1: recall ladder for lesson chunks (scheduled run)
- Branch `agent/recall-ladder` from `agent/dev` (PRs #94–#98 merged, no open PRs, no new comments from Roman). Notion page last edited 18.12, all entries already synced. docs/feedback: nothing new.
- Grounded in semantic-analysis §21 (Schmitt 2010, McLean 2021, Macis et al. 2021): multiple choice only as the first step, then form recall with a first-letter hint, then without. Only lesson chunks get the ladder (other card kinds already ask for output or are judgements).
- Decisions (reversible): wrong = one step down (not back to the start); old states without `stage` count as `recall`, so Roman's current deck does not restart.
- Not done, needs Roman: meaning recall (§21 asks for it between MC and form recall) has no strict offline check; type-B list (§24).
- Self-test (Pixel 7, bar unit met): card «Можно рассчитаться?» → 3 buttons, chose ¿Me cobras, por favor? → «Верно!» + «В следующий раз… с первыми буквами»; next review «Подсказка: ¿M… c…, p… f…?», typed without punctuation → ✓ + «по памяти». No console errors. Tests 798 → 806.

---

## 2026-12-24 (21) — 4.6 slice 1: content mode (live)
- Branch `agent/content-mode` **from `agent/mini-projects` (PR #97)**.
- Texts written for A2 (present / perfecto, high-frequency words); facts kept checkable and general (BBK Live in Bilbao, Madrid–Barcelona under 3 h by high-speed train).
- Self-test (Pixel 7, interests música + viajes): ★ music and train first, text + glossary, «Обсудить с Юдзи» → questions in the chat, a message sent with the text id (stored as read); offline reply as expected; no console errors. Tests 796 → 798.

---

## 2026-12-24 (20) — 4.5 slice 1: mini-project «письмо хозяину» (live)
- Branch `agent/mini-projects` **from `agent/dictogloss` (PR #96)**. From Roman's notes (calefacción 06.11). Grounded in syllabus-design §7.
- Decisions (reversible): the task check is phrase-based (does the email do its job?), grammar stays with the chat; one step a day by the learner's local day.
- Self-test (Pixel 7): step 1 with «La calefacción no va.» → «не хватает: приветствие, зачем пишешь»; with greeting + reason → ✓, step 2 «завтра»; no console errors. Tests 793 → 796.

---

## 2026-12-24 (19) — 4.7 slice 1: dictogloss (live)
- Branch `agent/dictogloss` **from `agent/perception-cards` (PR #95)**.
- Found while testing: one dialogue line often has two sentences → match against windows of 1–3 learner sentences; a diff for lines not got across matched unrelated sentences → diff only for lines got across; the diff showed the «Исправление» block with a duplicate ✓ line → a compact «у тебя: …» line.
- Self-test (Pixel 7, taller dialogue met): rebuilt 5-line passage → «3 из 5», forms dejé / vino ✓, rompió / cambié missed, diffs; no console errors. Tests 791 → 793.

---

## 2026-12-24 (18) — 6.1 slice 1: listening cards in the warm-up (live)
- Branch `agent/perception-cards` **from `agent/pron-intro` (PR #94)**. The card has to expose the word to say (the browser speaks it) — a perception card cannot hide its answer from a determined user; noted.
- Self-test (Pixel 7, r / rr quiz done 20.12): warm-up «Карточка 1 из 5 · на слух», buttons ▶ / pero / perro, answer → «Верно!» + explanation; no console errors. Tests 790 → 791.

---

## 2026-12-24 (17) — 6.0 slice 1: intro pronunciation lessons (live)
- Branch `agent/pron-intro` **from `agent/speech-acts` (PR #93)**. No new dependency (browser TTS only; recording / Praat stays 6.2).
- Minimal pairs re-chosen so each pair contrasts the lesson's sound (first drafts had homophones te / té and non-contrasts); the θ / s lesson says «s» is a variety, not an error (4.12).
- Self-test (Pixel 7): r / rr lesson with diagram + pairs, 6 quiz rounds → «Верно 3 из 6», result stored (headless has no voices, so audio is unchecked); labels added to the diagram after the first look. No console errors. Tests 787 → 790.

---

## 2026-12-24 (16) — 4.10 slice 1: speech-act lessons (live)
- Branch `agent/speech-acts` **from `agent/policy-prompt` (PR #92)**. Grounded in pragmatics §3–6; the RU→ES notes are hypotheses (§6).
- Ranking options get opaque keys (an index would give the order away) and a fixed shuffled display order (same conditions each time).
- Self-test (Pixel 7): «Отказать вежливо» → dialogues, ranking moved one option down → «Совпадение порядка: 50%», per-option parts + effect; the effect line read as a stereotype («испанец почти всегда…») → reworded as «обычно… если ты этого не хочешь» (pragmatics §7). No console errors. Tests 783 → 787.

---

## 2026-12-24 (15) — 3.2 slice 2: the policy in the prompt (live)
- Branch `agent/policy-prompt` **from `agent/calques-from-speech` (PR #91)**. Roman (live): continue with more PRs; agreed to a batch of ~10–15 in the same chain, one report.
- No UI change → API-level check only: the note reaches the model once the learner has a known form. Tests 780 → 783.

---

## 2026-12-24 (14) — Roman's answers: calques from his own speech (3.7 slice 2), Basque signs checked
- Branch `agent/calques-from-speech` **from `agent/basque-layer` (PR #90)**, so the chain #78 → #90 merges unchanged.
- Roman (live, 24.12): (1) #82 — he does not speak enough to notice calques himself → the app tracks them: listed calques found in his messages + calques the model finds (transfer corrections) decide the deck; (2) check Basque against real signs → the Basque Government sign dictionary «Errotuluen Hiztegia» (2009, entry numbers in the YAML): Udala is the council on logos, the building sign is Udaletxea; «Geltokia» alone is not a sign (Tren-geltokia / Autobus-geltokia); added Bultza / Tira (doors, like his note TIRAR / EMPUJAR 03.12), Informazioa, Igogailua, Ez erre, Kontuz!; (3) deck growth is fine (his Anki limit is 20 new cards a day); (4) «later, not hidden» in 3.2 confirmed.
- Unseen listed calques no longer get production cards (only a slow judgement), so the deck grows less than in #82.
- Tests 778 → 780.

---

## 2026-12-24 (13) — 4.11 slice 1: Basque layer (live)
- Branch `agent/basque-layer` **from `agent/caf-trends` (PR #89)**. Grounded in multilingual-education §11 (Cenoz 2008; street use ≈ 4% in Vitoria → «see more than hear»).
- Decisions (reversible): recognition only (Spanish stays the target, no SRS pressure); shown only for Basque Country cities in the profile; the Basque forms are common signage/greeting words, flagged for a Basque speaker to confirm.
- Self-test (Pixel 7, city Vitoria-Gasteiz): section renders all groups + school models; no console errors. Tests 775 → 778.

---

## 2026-12-24 (12) — 5.9 slice 1: written CAF trends + feature log (live)
- Branch `agent/caf-trends` **from `agent/can-do-tracker` (PR #88)**.
- Decisions (reversible): errors per 100 words only over model-checked words (offline turns have no corrections, they would fake accuracy); MATTR instead of raw TTR (length-independent); the feature log starts with the features of this run (older ones have no honest first day).
- Self-test (Pixel 7, 3 messages from es_roman.jsonl, offline): table row 21.12 «7,7 · 8,7 · 1 · —», the feature line; no console errors. Tests 772 → 775.

---

## 2026-12-24 (11) — 5.1 slice 1: can-do tracker (live)
- Branch `agent/can-do-tracker` **from `agent/real-life-missions` (PR #87)**. Derived from stored data only (nothing new stored).
- Self-test (Pixel 7, bar unit role-play done + mission done): «A2: 2 из 32 · B1: 0 из 6», both bar can-dos «сделал(а) в жизни, 22.12.2026», next two shown; no console errors. Tests 769 → 772.

---

## 2026-12-24 (10) — 4.8 slice 1: real-life missions (live)
- Branch `agent/real-life-missions` **from `agent/info-gap` (PR #86)**. Grounded in multilingual-education §3 + engagement rule 5 (real-life wins, not points).
- Decisions (reversible): self-report (the learner says they did it; nothing to check automatically); one offer per task, a done mission is not offered again; the debrief goes through the normal free chat, so corrections and the error log work as usual.
- Self-test (Pixel 7, open café mission): «Сегодня» shows it, «Сделал(а)» → 🎉 + 2 questions, «Рассказать Юдзи» fills the chat input with «Hoy en el bar he pedido»; no console errors. Tests 766 → 769.

---

## 2026-12-24 (9) — 4.4 slice 1: information gap in the free scenarios (live)
- Branch `agent/info-gap` **from `agent/task-cycle` (PR #85)**. Grounded in morphosyntax §3.
- Decisions (reversible): the check is by short typed answers, not by the model (cheap, testable, a non-linguistic outcome); facts change with the run number; no questions when the finishing turn was offline (the fallback cannot give facts — found after the self-test showed questions on an offline run).
- Self-test (Pixel 7, airport, 3 messages, before the offline rule): pre-task line, 2 questions, «b12» ✓, «14:00» ✗ «было: 13:40», no console errors. Tests 762 → 766.

---

## 2026-12-24 (8) — 4.1 slice 1: task cycle for the free scenarios (live)
- Branch `agent/task-cycle` **from `agent/near-synonyms` (PR #84)**. Handles docs/feedback/2026-11-05 §6 (follow-up milk chunks), which was parked in this roadmap item.
- Decisions (reversible): templates in code next to the scenario-repeat variants (no change to SCENARIOS); outcome = should_finish for now (the model has no separate field yet); the learner's turns kept in the active lesson, stripped from the model prompt.
- Bug found in the self-test: offline, Spanish scenarios answered «Let's continue…» in English → they now use the target-language fallback of the unit role-plays. Then «¿Quedamos un día?.» punctuation fixed.
- Self-test (Pixel 7, small_talk_es, 3 messages): pre-task «Что могут спросить», finish on «adiós» → summary (3 own chunks, 3 to try, no corrections) + «Повторим через 3 дня»; no console errors. Tests 758 → 762.

---

## 2026-12-24 (7) — 3.10 slice 1: near-synonym feature grids (live)
- Branch `agent/near-synonyms` **from `agent/vocab-coverage` (PR #83)**.
- Pairs from semantic-analysis §17's own list + tocar/jugar (RU «играть»); ser/estar left to its unit. Prosody tags skipped: §16 says candidates need a corpus check first.
- Self-test (Pixel 7): «No … a tu hermano. (saber / conocer)» → «sé» → diff sé→conozco + grid (one row per line after the first look showed a dense single line); no console errors. Tests 756 → 758.

---

## 2026-12-24 (6) — 3.9 slice 1: vocabulary coverage check (live)
- Branch `agent/vocab-coverage` **from `agent/calque-traps` (PR #82)**.
- Frequency source: `wordfreq` (pip, used only once here to pick the items; not a runtime dependency, not in requirements). Bands are word-form ranks, not lemma families → approximate, noted in the YAML. Yes/no format with pseudowords (guessing threat, research-methods §14); not wired into placement yet (placement flow unchanged).
- Self-test (Pixel 7): 72 checkboxes, 40 ticked incl. pseudowords → «примерно 400 из 3000», bar, «оценка неточная»; then found: an unreliable result locked the check for 60 days → now it can be redone at once. No console errors. Tests 752 → 756.

---

## 2026-12-24 (5) — 3.7 slice 1: calque traps + fixed pairs (live)
- Branch `agent/calque-traps` **from `agent/chunk-cards` (PR #81)**.
- RU→ES list is our extrapolation (semantic-analysis §9 says Roman checks it) → asked in the PR; not marked `[?]` because the cards are reversible content. Two items come from Roman's own errors (la línea, me esfuerzo practicar).
- Judgement cards: check without diff (the diff «данет» showed up in the self-test → fixed), two buttons instead of typing, no ▶ for «да / нет».
- Self-test (Pixel 7, unit «En el bar» met): warm-up «так говорят?» «Va la lluvia.» → «Да» → «Пока не так», «Нет — правильно: «Está lloviendo»…»; no console errors. Tests 747 → 752.

---

## 2026-12-24 (4) — 3.6 slice 1: verbs through their main frames (live)
- Branch `agent/chunk-cards` **from `agent/como-se-dice` (PR #80)**.
- Content: verbs from semantic-analysis §3 (dar, quedar, llevar, echar) + poner, pasar (Roman's notes: ¿me pones…?, pasad, que solo lleváis…); PCIC A1–A2 functions / Aula Internacional 1–2 for which frames come first (prototypical first). B1 form removed from an example (no me había → no me he dado cuenta).
- Two existing API tests counted only chunk cards for a met unit → now chunks + that unit's frame cards (the frames enter the deck by design).
- Self-test (Pixel 7, unit «En el bar» met): warm-up reached the frame card «Карточка 2 из 6 · частый глагол», «He quedado con unos amigos.» → «Верно!» + the quedar grid + situation; no console errors. Tests 744 → 747.

---

## 2026-12-24 (3) — 3.5 slice 1: «¿Cómo se dice…?» answered inline (live)
- Branch `agent/como-se-dice` **from `agent/scenario-repeat` (PR #79)**. Roman (live, 24.12): rule 2a off for this run, chain PRs, one report at the end.
- Detection in code, not left to the model, so the prompt asks for the answer only when there is a question (smaller prompt, testable). «¿Cómo se llama…?» is NOT a word question (¿Cómo se llama tu hermano? — dropped after writing the test). Grounded in morphosyntax §8–9, multilingual-education §1.
- Self-test (Pixel 7): mocked answer → card «💬 «салфетки» — las servilletas» + example + note above the reply, vocab line has the pair; real call without keys → `say: null`, no console errors. Tests 725 → 744.

---

## 2026-12-24 (2) — 3.4 slice 1: scenario repeats with new details (live)
- Branch `agent/scenario-repeat` **from `agent/feedback-policy` (PR #78)** to avoid ROADMAP / AGENT_LOG conflicts. One open PR (#78) before this one, so rule 2a allowed a feature. docs/feedback: all of 2026-12-05 already handled on 06.12 (L1 attribution, vocab JSON, voice choice), nothing new; Notion unchanged since 18.12.
- Decisions (reversible): spacing 3 / 7 / 14 / 30 days (as the SRS, multilingual-education §4); a repeat starts only from a finished run (`should_finish`); state in settings, not a new table.
- Self-test (Pixel 7, settings with a run due): «Сегодня» → «Пора повторить сценарий «Cafetería en Vitoria-Gasteiz»» → button → intro with the repeat note and the new situation line; a message from Roman's notes sent, no console errors. Found and fixed: «в этот раз в этот раз» (detail text), the button did nothing when the dropdown had not been filled yet. Tests 720 → 725.

---

## 2026-12-24 — 3.2 slice 1: feedback policy engine (live)
- Branch `agent/feedback-policy` from `agent/dev` (no open PRs, no comments from Roman on #73–#77). Notion page last edited 18.12, all entries already synced. docs/feedback: nothing new.
- `core/feedback_policy.py` (pure) + `apply_feedback_policy` in `/api/chat` and `/api/lesson/message` before the turn is logged; UI: prompt block with hints / «Показать ответ», «Почему?» folded on recasts, «позже в курсе» note. Grounded in morphosyntax §2, §10; sla §4–6; syllabus-design §5–6; Roman 2026-12-02 (strict check, stage-appropriate feedback).
- Decisions (reversible): "beyond the stage" = above the learner's next level (as everywhere else in the app); errors beyond it are shown, not ignored (Roman's strict-check rule beats the roadmap's "ignore"); category levels for es: mood B1, tense_aspect / clitic A2, rest A1, raised by subjunctive / si-clause markers in the corrected text.
- Self-test (Pixel 7, fresh DB, no keys): a message from es_roman.jsonl → fallback reply, no console errors; four mocked corrections (prompt / recast / later / persistent) render as intended; prompt hints first showed the whole sentence and repeated the label → now only the wrong fragment («la»), reason line shortened; buttons were full-width → inline. Tests 713 → 720.

---

## 2026-12-24 (night) — 5.8: one-shot comparison script for the free models (live)
- Branch `agent/compare-free-now` from `agent/dev` (#67–#76 merged). Roman wants to register keys now and compare as many models as possible before the 25.12 limit reset.
- This cloud session has no browser and no link to his computer, so he signs up himself (links in the doc); `scripts/compare_free_models.ps1` runs every `.env` endpoint × several models (Groq 5, Cloudflare 6 cheap first, OpenRouter 2), skips duplicates, then `eval.compare`. OpenRouter lines added to the doc.
- **Bug found and fixed:** naive time stamps from the store (`datetime.now()` = the server's local time) were read as UTC in `lesson_flow._local_day` / `metrics._day`. On a CET machine after midnight a chat message landed on the previous day (3 tests failed at 00:24 CET; on Render, UTC, no effect; on Roman's laptop near midnight the streak / «Итог дня» would miss a message). Naive now = local; tests pass in CET and UTC.

---

## 2026-12-23 (night, 12) — 5.2 slice 1: weekly report + reflection (live)
- Branch `agent/weekly-report` **from `agent/engagement-metrics` (PR #75)**. `_study_days` helper shared by lesson-flow and the report.
- `core/weekly_report.py` + `GET /api/weekly/{user}`, `POST /api/weekly/{user}/reflection`; UI details «Итоги недели». Grounded in sla §8 (metacognitive reflection), engagement rule 5 (competence over points). The save message promises nothing the app does not do yet.
- Self-test (Pixel 7): 2 chat messages → «Дней с занятиями: 1 (план — 5)», answer saved; fixed «примерно 0 мин» (chat time is not counted → hidden). No console errors. Tests 709 → 713.

---

## 2026-12-23 (night, 11) — 5.4 slice 1: engagement + learning metrics CLI (live)
- Branch `agent/engagement-metrics` **from `agent/culture-notes` (PR #74)**.
- `core/metrics.py` (pure + CLI). Decisions (reversible): a CLI over the database / a backup instead of an admin page (no admin role exists yet; data stays on Roman's laptop); windows instead of exact days for D7 / D30 (a handful of testers); UTC days.
- Tests 705 → 709. No UI.

---

## 2026-12-23 (night, 10) — 4.9 slice 1: intercultural notes + reflection questions (live)
- Branch `agent/culture-notes` **from `agent/aspect-drills` (PR #73)**.
- Found: `culture_ru` existed in all 15 units but no screen showed it. Now in the dialogue step and the scenario intro; questions follow multilingual-education §2 (Heggernes 2021: text + dialogue + reflection), never frame the L1 as a problem.
- Self-test (Pixel 7, profile es A2 Vitoria): «Conocer a una persona nueva» → note + question in the intro, a lesson message sent; no console errors. Tests 702 → 705.

---

## 2026-12-23 (night, 9) — 3.8 slice 1: aspect contrast drills in the warm-up (live)
- Branch `agent/aspect-drills` **from `agent/eval-varieties` (PR #72)**.
- Content grounded in semantic-analysis §14 + morphosyntax §7, Roman's own case 03.12 («выходил выбросить мусор» → he bajado) already in unit 07; cited in `curriculum/es/SOURCES.md`. Level A2 so the explanation is shown to an A2 learner (B1 would give the «разберём позже» note).
- Self-test (Pixel 7, settings with units 03 + 07 met): 12 drill cards in the deck; «Antes aquí … una biblioteca.» + «〰〰 шло в тот момент», *vivía* → diff vivía → había + explanation; no console errors. Tests 698 → 702.

---

## 2026-12-23 (night, 8) — 4.12 + 4.13: varieties, code-switching and voice transcripts in the eval (live)
- Branch `agent/eval-varieties` **from `agent/scenario-templates` (PR #71)**.
- `eval/cases/es_varieties.jsonl` (12 clean cases with `tag`), `scoring.aggregate` → `false_positive_by_tag`, report rows; three rules in `CORRECTION_CONTRACT` (multilingual-education §12–13).
- Not checkable here: whether models follow the rules — the Sunday nightly report will show the per-tag false positives. Tests 686 → 698 (eval case validation is per case).

---

## 2026-12-23 (night, 7) — 4.2 slice 1: scenarios with the learner's city (live)
- Branch `agent/scenario-templates` **from `agent/yuji-reactions` (PR #70)**. Handles docs/feedback/2026-11-05 §7 («Cafetería en Madrid» for someone in Vitoria), open since November.
- Decisions (reversible): the own city only when the learner lives where the scenario's language is spoken (an Italian learner in Vitoria keeps «Bar a Roma»); Turkish titles untouched (city suffix needs vowel harmony); `/api/status` keeps the defaults (open endpoint, no user data), the page reloads the list from the guarded `/api/scenarios/{user}`.
- Self-test (fresh DB, Pixel 7, profile es A2 Vitoria-Gasteiz, Spain): dropdown «Cafetería en Vitoria-Gasteiz», no console errors. Tests 683 → 686.

---

## 2026-12-23 (night, 6) — 2.3 slice 1: Yuji's states + line (live)
- Branch `agent/yuji-reactions` **from `agent/reminders-schedule` (PR #69)**. Roman: new drawings OK, keep making PRs (up to ~30) unless questions pile up.
- Drawn: 4 SVG badges (wave / thought dots / star + confetti / heart) over the existing face icon — keeps Yuji's look; the painted art cannot be redrawn by the agent in the same style, so no full new poses. Cached by the service worker (cache v2).
- `core/yuji.py` + `yuji` in `GET /api/lesson-flow`; UI merges Yuji's memory line into the same bubble (two «Юдзи:» voices looked odd in the self-test).
- Self-test (fresh DB, Pixel 7): new learner → greeting badge + memory + «Кстати» fact; after *No estoy en la línea.* → encouraging badge «Хорошее начало!». No console errors. Tests 679 → 683.

---

## 2026-12-23 (night, 5) — 2.4 slice (a): reminder schedule + settings (live)
- Branch `agent/reminders-schedule` **from `agent/session-wrapup` (PR #68)**.
- `core/reminders.py` (pure) + `GET/POST /api/reminders/{user}` (stored in `settings.reminders`, additive). Roman's decision 2026-11-01 (push 3–4 a day, one email, skipped after the goal, configurable times / quiet hours), engagement.md rules 3–4 (opt-in, own goal + next task, no guilt; texts pass `persona.scan`).
- Decisions (reversible): all channels off by default; only the latest passed slot is sent (no burst after Render's free instance slept); no UI until sending works (b: Web Push needs VAPID keys + a sender; c: email service → ask Roman).
- No Playwright run (no UI change). Tests 672 → 679.

---

## 2026-12-23 (night, 4) — 2.2 slice 1: day wrap-up (live)
- Branch `agent/session-wrapup` **from `agent/forgiving-streak` (PR #67)**.
- `core/wrapup.py` + `wrapup` in `GET /api/lesson-flow`, «Итог дня» line in «Сегодня». Grounded in engagement.md rules 3 + 6, noticing of the own error (morphosyntax §2, sla §5).
- Decisions (reversible): own correct free production ranks first (it is the mastery evidence of C.4); texts avoid gendered past forms (the learner's gender is unknown); «remember» = the latest correction of the day, not the most frequent (persistent ones are already in the warm-up).
- Self-test (fresh DB, no keys, Pixel 7): 2 chat messages → «Итог дня: Сегодня в разговоре с Юдзи: 2 сообщения — это живая практика.»; no console errors. Tests 666 → 672.

---

## 2026-12-23 (night, 3) — 2.1 slice 1: forgiving streak (live, Roman: «можно продолжить другие PR»)
- Branch `agent/forgiving-streak` from `agent/dev` (#63–#66 merged). Models wait for Roman's Groq / Cloudflare keys.
- `core/streak.py` + `streak` in `GET /api/lesson-flow`; UI line in «Сегодня». Grounded in engagement.md rules 1–2 (tiny commitment, forgiving streak, totals never reset) and the Northwestern WP-26-05 streak study cited there.
- Decisions (reversible): a day counts with *any* practice, not only when the goal is reached (the step records keep only the last time a step was done, so past-day minutes are not reliable; and the streak should reward showing up); 2 rest days per calendar week, automatic; free-talk messages count (server time stamps, treated as UTC).
- Self-test (fresh DB, no keys, Pixel 7, profile es A2): two chat messages (*Perdona, ¿puedo?*, *No estoy en la línea.*) → «🔥 Серия: 1 день (сегодня ✓)»; found and fixed: a new learner on Wednesday saw «выходных осталось: 0» (Mon/Tue counted as missed). Tests 660 → 666.

---

## 2026-12-23 (night, 2) — 5.8: OpenAI-compatible provider + free-provider research (live, Roman asked)
- Branch `agent/free-providers` **from `agent/privacy-draft` (PR #65)**. Roman: option (b) — find a good free provider; contact email + promise for `/privacy` (pushed to #65).
- Roman offered to leave the laptop on for testing every model: this cloud session cannot reach his computer (no device bridge; CLAUDE.md: no device tasks by the agent) — the nightly script now runs every `OPENAI_COMPAT_*` endpoint from his `.env` instead.
- Research by a sub-agent on providers' own pages (23.12) → `docs/models/free-providers-2026-12-23.md`. Facts not verified there are marked.
- `OpenAICompatProvider` (httpx, `response_format` json_object unless `_JSON=none`, fences / prose around JSON tolerated, HTTP status + Retry-After in the error so the existing quota pause works); factory comma chain; eval CLI. Tests 653 → 660 (MockTransport, no network). No Playwright run: no UI change, the app path is covered by the service test.

---

## 2026-12-23 (night) — 5.5 slice 2: privacy page draft (live, Roman asked in chat)
- Branch `agent/privacy-draft` **from `agent/export-delete-data` (PR #64, unmerged)**. Roman: «Да, можешь набросать».
- `static/privacy.html` + `GET /privacy` (no login), links on the login card and in «Мои данные». Facts from the code (stored data, scrypt, cookie 30 days, offline pack, browser speech recognition, no analytics) and from the deploy log (Render + Neon Frankfurt, 14 backups on Roman's laptop). Google terms read 2026-12-23 (ai.google.dev/gemini-api/terms, last updated 2026-04-28): unpaid → used to improve Google products, human reviewers, «do not submit sensitive, confidential, or personal information»; 18+; **only Paid Services for API clients offered to users in the EEA / UK / CH** → raised to Roman, item marked [?].
- Roman in chat: contact = his email (filled in), the promise about who reads the data is fine; Gemini/EEA → option (b), look for a free provider (5.8). Tests 652 → 653. Self-test: link on the login screen → page opens on a phone, no errors.

---

## 2026-12-23 (evening) — 5.5 slice 1: export / delete my data (scheduled task, manual fire)
- Branch `agent/export-delete-data` **from `agent/fair-use-signup` (PR #63, unmerged)** — one agent PR open, so room for a feature; branched from it to avoid ROADMAP / AGENT_LOG conflicts. No new comments on #63, docs/feedback and Notion unchanged since the morning run.
- Roman in chat (23.12): limit 100 for now, open sign-up after 5.5 → pushed to #63 (`render.yaml`: `LINGMATE_LLM_DAILY_LIMIT=100`, `LINGMATE_LLM_UNLIMITED_USERS=roman-demo`).
- `core/my_data.py` (export dict, confirm word, file name); stores: `account_for_user`, `delete_user` (JSON / SQLite / Postgres); `GET /api/my-data/{user}/export`, `POST /api/my-data/{user}/delete` (behind the usual owner guard; password with login on). UI block «Мои данные» in «Настройки и профиль».
- Decisions (reversible): JSON export (machine-readable, re-importable later), not CSV/PDF; deletion is immediate (no grace period) — the page offers the download first; local backups on Roman's laptop (`core/export_db`) still hold old copies until they rotate (14) — to mention in the privacy text.
- Tests 644 → 652 (`tests/test_my_data.py`, JSON + SQLite; Postgres parity skipped without a server). Self-test (fresh DB, login on, Pixel 7): sign-up, *No estoy en la línea.* in free talk, «Скачать» → `lingmate-ana-2026-12-23.json` (2 messages, email, no hash), «Удалить» with «удалить» + password → back on the login screen; no console errors.

---

## 2026-12-23 — C.8 slice (f) part 1: fair use for open sign-up (daily model limit + sign-up rate limit) (scheduled run)
- Branch `agent/fair-use-signup` from `agent/dev` (PR #62 merged today, no open PRs, no comments from Roman on #61/#62). Notion page last edited 18.12, all entries already synced. docs/feedback: nothing new after 2026-12-20. Wednesday, ISO week 52 → ordinary day.
- `core/fair_use.py` (pure): `status` / `record` / `note_once` on `settings.llm_use` {day, count, noted} (additive), `SignupLimiter` (in memory). `LLMService.free_talk` / `lesson_turn` take `use_model=False` → rule-based reply. `main.py`: `_count_model_use` after chat / lesson turns (only real model answers count), judge in `_grade_review` skipped over the limit (answer unverified). Sign-up: `LINGMATE_SIGNUP=open` skips the invite code (first account unchanged), 429 over the limits; UI hides the code field when `invite_required` is false.
- Decisions (reversible, all off by default): UTC day (resets 01:00 in Spain in winter); one note a day, not under every reply; no limit unless Roman sets a number; owner exemption via env list, not «first account» (no schema change).
- Fixed on the way: `tests/test_srs.py` error-log dates were fixed December days → stopped being «persistent» (14-day window) today, 3 tests failed on `agent/dev`; now relative to today.
- **Roman 2026-12-23 (in chat):** limit 100 for now (set in `render.yaml` with `roman-demo` unlimited); open sign-up only after 5.5.
- Tests 634 → 644 (`tests/test_fair_use.py`). Self-test (fresh DB, `LINGMATE_AUTH=1`, `SIGNUP=open`, limit 3, fake model, Pixel 7): owner signs up claiming `roman-demo` → no limit, no quota fields; second learner signs up without a code field → 3 answers with «ещё 2 / 1 из 3», 4th (*De cosas que son absolutamente no interesantes.*) rule-based + the note; no console errors. Seen (pre-existing, 4.2): scenario list shows «Coffee shop in London» for a Spanish learner.

---

## 2026-12-22 — C.8 slice (e): warm-up without internet (offline review queue) (scheduled run)
- Branch `agent/offline-review-queue` from `agent/dev` (PRs #58–#61 merged, no open PRs, no comments from Roman). Notion page last edited 18.12, all entries already synced. docs/feedback: nothing new after 2026-12-20. Tuesday, ISO week 52 → ordinary day.
- `srs.offline_pack` / `srs.sync_day` (pure); `GET /api/srs/{user}/offline-pack`, `POST /api/srs/{user}/sync`; the review grading moved into `_grade_review(day=…)` shared by online review and sync (no behaviour change online). Settings additive: `srs_synced[lang]` (last 300 ids).
- Decision: offline the client **never grades** (Roman 2026-12-02 strict check); it shows the right answer after the attempt (retrieval first, then feedback), the grade comes on sync and counts for the day the answer was given. Trade-off: the pack holds the answers on the device (a learner could peek in devtools) — fine for self-study, noted in the PR; cleared on logout because error cards contain the learner's own sentences.
- Tests 627 → 634 (`tests/test_offline_review.py`). Self-test (fresh DB, no keys, Pixel 7): pack 6 cards → offline reload → banner «Разминка без интернета (6)» → 3 answers (right / *No estoy en la línea.* / «Не помню») queued with the answer shown → back online → reload + sync «верно 1 из 3», queue empty, due 6 → 5, reviewed_today 3; no console errors. Fixed: banner text squeezed next to the button on a phone (now wraps).

---

## 2026-12-21 — C.8 slice (d) part 2: service worker (offline shell) + cold-start / offline / install banner (scheduled run)
- Branch `agent/pwa-offline-shell`, **branched from `agent/mobile-layout` (PR #59, unmerged: manifest + icons)** → PR into `agent/dev`; merge #59 first. Open PRs: #58 (research ingest), #59 (mine), #60 (eval reports task) → one agent feature PR open, 2a does not apply. No comments from Roman on #58–#60. Notion: page last edited 18.12, everything already synced. docs/feedback: nothing new after 2026-12-20 (handled in #59). Monday, ISO week 52 → ordinary day.
- `static/sw.js` + `GET /sw.js` (root scope, `no-cache`); `/` now also `no-cache` so the background check sees a new deploy. Shell only (no user data; `/api/*` always network). Stale-while-revalidate; old `lingmate-*` caches dropped on activate; etag change on `/` → page gets `shell-updated` → «Есть новая версия LingMate» + «Обновить».
- Banner `#netBanner` (Yuji avatar, first on phone, visible on the login screen): wake (> 2.5 s first answer = free Render waking), offline, update, install hint (once, after onboarding, not in standalone; engagement.md: no extra asks for a new learner). localStorage wrapped in try/catch.
- Tests: 620 → 627 (`tests/test_pwa_shell.py`: headers, shell files served without a session, API not cached, banners, tone scan of the texts). Self-test (fresh DB, no keys, Pixel 7 + iPhone 13): SW active, 6 files cached; free talk with *Perdona, ¿puedo?* / *No estoy en la línea.* answered; `/api/auth/me` delayed 4.5 s → wake banner, hidden after; offline reload → page + Yuji icon from cache + offline banner; back online → «готов к практике», banner gone; iPhone hint shown, «Понятно» → not shown after reload; no console errors.
- Open for Roman: real cold start on Render and «На экран Домой» on his iPhone after merging #59 + this PR.

## 2026-12-20 (night) — C.8 slice (d) part 1: phone layout + installable web app basics (scheduled run)
- Branch `agent/mobile-layout` → PR into `agent/dev`. Open PRs: only #58 (research notes from the weekly course task, not an agent feature PR) → room for a feature. No comments from Roman on #56–#58. Notion: page last edited 18.12, all entries already synced. Sunday, ISO week 51 → ordinary day.
- docs/feedback/2026-12-20 handled: §1 phone order (compact header + small Yuji avatar, settings in a folded «Настройки и профиль», «Сегодня» first, full unit list folded under «Вся программа», promo cards hidden after onboarding), §2 lesson chat only while a lesson runs (hint before), §3 one column ≤ 720 px, §4 buttons without wrapping + bottom space for Safari's bar (`viewport-fit=cover`, `env(safe-area-inset-bottom)`); agent notes: Yuji masculine (persona prompt line + `self_gender` check on reply / encouragement only, so a female learner's forms quoted in explanations are not flagged; persona guide row), `Vocab:` → «Слова:». The «Cafetería en Madrid» note stays with 4.2.
- PWA basics: `static/manifest.webmanifest` (standalone, theme colour of the app), icons 180 / 192 / 512 = Yuji's face cut from `static/yuji-lingmate.png` (no new art; original kept), apple-touch-icon + home-screen meta. No service worker yet (part 2).
- Decisions (reversible): breakpoint 720 px; desktop unchanged except the settings sit under an always-open «Настройки и профиль» heading and the promo cards hide after onboarding; placement test stays below the chat on phones (for a new learner «Программа» already points to it).
- Tests: 606 → 620. Self-test (no keys, fresh DB, iPhone 13 emulation, profile es A2 Vitoria): header + folded settings + «Сегодня» on the first screen; chat at ~800 px instead of ~3750; no horizontal scroll; selects 336 px wide, «Сохранить настройки» one line; free talk with *Perdona, ¿puedo?* / *No estoy en la línea.* answered; scenario lesson: chat hidden → shown after «Начать урок», reply shows «Слова:»; desktop 1280 px looks as before; no console errors. Seen (pre-existing): the offline scenario-lesson fallback answers in English for a Spanish learner.
- Open for Roman: check on his iPhone after merge + Render redeploy; «На экран Домой» from Safari.

## 2026-12-20 — Deploy done with Roman (live session) + mobile feedback recorded
- Roman followed `docs/hosting/deploy-ru.md` with the agent: Neon project (AWS Frankfurt, direct connection, no pooler), `migrate_pg` from `D:\Downloads\LingMate_test` (user_settings 1, messages 24, mistakes 8, vocabulary 19, completed_scenarios 2, error_log 4, active_lessons 1), Render Blueprint from `agent/dev` → https://lingmate.onrender.com live, first account `roman-demo`. Laptop + iPhone show the same data; free talk with Gemini works.
- Guide gaps found on the way (fix in the guide later): Neon's new onboarding shows the pooled string with no toggle → remove `-pooler` by hand; PowerShell needs the URL in single quotes (`&`); local untracked eval reports block `git pull` → move them to `eval/reports/_local_archive`; Render's Blueprint form defaults to `main` → pick `agent/dev`.
- `docs/feedback/2026-12-20-mobile-after-deploy.md`: 4 mobile layout findings from Roman (block order, empty lesson box, cut selects, button under Safari's bar) → with C.8 (d); agent notes: Yuji says «lista» (feminine), `Vocab:` label in English.

## 2026-12-19 — C.8 slice (c): Render deploy config, health check, chat history, backups, Russian guide (scheduled run)
- Branch `agent/deploy-render` → PR into `agent/dev`. No open PRs (#54, #55 merged 19.12), no new comments from Roman. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 18.12, «chaval» already synced → nothing to add. Saturday, ISO week 51 (odd) → not a scouting day.
- Task: next C.8 slice (c). `render.yaml` (free, Frankfurt, branch `agent/dev`, `--proxy-headers`, health check `/healthz`, secrets `sync: false`, generated session key); `/healthz` (no DB call; `?db=1` pings); start refused on Render without `LINGMATE_AUTH=1` (`LINGMATE_ALLOW_OPEN=1` overrides), warning when Render would use SQLite; `GET /api/history/{user}` (free talk, ≤ 50) + UI loads the last 20 messages after login; `core/export_db` (Neon → `backups/lingmate-<date>.sqlite3`, atomic, keeps 14) + `scripts/backup_db.ps1` (`LINGMATE_BACKUP_DATABASE_URL` in local `.env`); `docs/hosting/deploy-ru.md`.
- Facts checked on render.com/docs/blueprint-spec, render.com/docs/health-checks, neon.com/docs/introduction/free-plan (19.12): checks every few seconds, 2xx/3xx in 5 s; Neon free 1 GB, 100 CU-h/month, scale to zero after 5 min, 6 h restore window. Not verified: Neon region list, Render card requirement, Render free spin-down (15 min from the 09.11 comparison).
- Decisions (reversible): backup = SQLite file on Roman's laptop (data stays with him; no GitHub Actions artifacts with learner data); Neon direct connection, not the pooler (psycopg prepares statements); model on Render `gemini-3.1-flash-lite` (as in the nightly); history = free talk only (lesson chat belongs to the active lesson).
- Tests: 597 → 606 (+1 Postgres round trip, skipped without a server). With a local Postgres 16: all 5 Postgres tests pass. Self-test: app started like on Render (`RENDER=true`, uvicorn with proxy headers, Postgres, no keys): `/healthz` + `?db=1` ok, `/api/history` 401 without session; laptop context: sign-up claiming `roman-demo`, settings, 2 messages from Roman's cases (*Perdona, ¿puedo?*, *No estoy en la línea.*); phone context (390 px): login → the 4 messages appear; no console errors; Secure cookie with `X-Forwarded-Proto: https`; `export_db` from that database → file opens with the local store (4 messages, 1 account).
- Open for Roman: create the Neon + Render accounts by the guide (his action); live check on the phone.

## 2026-12-18 (evening) — C.8 slice (b): PostgresStore (Roman in the session)
- Roman's answers on PR #54: (1) invite code = codes he sends to testers, OK for now; the app is planned for everyone → open sign-up recorded as C.8 slice (f) (quota / fair use, rate limits, email verification + reset, consent + export / delete 5.5, onboarding for other languages), pushed to PR #54; (2) `psycopg` approved.
- Branch `agent/postgres-store` from `agent/auth-login` (PR #54 not merged; this slice extends its `accounts` methods) → PR into `agent/dev`.
- `core/storage_pg.py`: PostgresStore with the full store interface; tables mirror SQLite (TEXT JSON payloads, ISO timestamp strings) so rows copy both ways; one autocommit connection behind a lock, a `SELECT 1` ping reopens it when Neon suspended the compute; schema creation under `pg_advisory_xact_lock`. `make_store`: `LINGMATE_DATABASE_URL` → Postgres, else SQLite / JSON as before. `core/migrate_pg.py`: SQLite → Postgres copy (all 8 tables in insertion order, timestamps kept, accounts included; refuses a non-empty target without `--force`). `requirements.txt`: `psycopg[binary]==3.3.10`.
- Decisions (reversible): TEXT, not JSONB, for payloads (exact parity, no reordering; JSONB later if queries need it); no connection pool package (one instance on the free tier).
- Tests: 596 → 597 + 3 parity tests that need a throwaway server (`LINGMATE_TEST_DATABASE_URL`; skipped otherwise). Here a local Postgres 16 cluster was started: 600 passed. Self-test: app with `LINGMATE_AUTH=1` + `LINGMATE_DATABASE_URL` (local Postgres, no keys): sign-up with `roman-demo`, settings, 2 messages from Roman's cases (*Perdona, ¿puedo?*, *podéis pagar primeros… 2 objetos*) → rows in Postgres; logout / login → profile there; no console errors. Seen: after login the chat pane is empty — history is stored but the UI has no endpoint to reload it (pre-existing; noted for C.8 c/d).
- Open for Roman: none blocking; the real Neon check comes with slice (c) when he creates the accounts.

## 2026-12-18 — C.8 slice (a): login + per-user data (scheduled run)
- Branch `agent/auth-login` → PR into `agent/dev`. No open PRs (#53 merged), no comments from Roman. docs/feedback: nothing new after 2026-12-05. Notion: new entry 18.12 «chaval» (comprehension question) → `docs/learner/roman-spanish.md` + over-correction eval case `syn-clean-chaval` (colloquial *chaval / majo* among friends must not be corrected). Friday, ISO week 51 → ordinary day.
- Task: C.8 is the item Roman marked «wants it soon» and its decisions are made (2026-11-11: option A, email + password); C.1 has had 10 content slices in a row, so this run started the sync path with slice (a). `core/auth.py` (stdlib only: `hashlib.scrypt`, HMAC-signed session token in an HttpOnly SameSite=Lax cookie, 30 days, Secure behind https / `x-forwarded-proto`; in-memory throttle 5 fails / 15 min); `accounts` table (additive, SQLite schema v3) + `accounts.json` for JsonStore; `/api/auth/me|signup|login|logout`; one global dependency `guard` in `main.py` instead of touching 30 endpoints: no session → 401, any `user_id` in path / query / JSON body ≠ session → 403.
- Decisions (reversible): login is **off unless `LINGMATE_AUTH=1`**, so local use, the nightly eval and all tests are unchanged; the first account may claim an existing user id (Roman keeps `roman-demo`'s data); after it, sign-up only with `LINGMATE_SIGNUP_CODE` (otherwise strangers on a public URL could spend the Gemini quota); user id for new accounts = slug of the email's local part (+ -2, -3); open CORS only when login is off (the page is same-origin); no server-side sessions (logout clears the cookie; a copied cookie stays valid until it expires — fine for now, a session table can come with Postgres).
- Tests: 582 → 596 (`tests/test_auth.py`: hashes, token forgery / expiry / key change, throttle, both stores, 401 / 403 on path, query and body, first-account claim, sign-up code, cookie flags; +1 eval case). Self-test (fresh DB, `LINGMATE_AUTH=1`, no keys): page shows only the login card; short password → «Пароль — минимум 8 символов.»; sign-up with `roman-demo` → app, user id read-only, «Выйти»; settings saved, 2 chat messages from Roman's cases (*Perdona, ¿puedo?*, *La línea es muy larga hoy*) answered; `/api/chat` with another user id → 403; logout → login card; login with the email in upper case works; with an account present the card hides sign-up; wrong password → «Почта или пароль не подходят.»; 390 px no horizontal scroll; without `LINGMATE_AUTH` the page is as before; no console errors (besides the expected 400/403 from the checks).
- Open for Roman: OK to require an invite code for every account after his own? Next slice (b) `PostgresStore` needs a Postgres driver (`psycopg`, free, ~3 MB) — new dependency, asked in the PR.

## 2026-12-17 — C.1 slice 10: relocation unit «En la tienda de móviles» (no me funciona, se puede, al mes) (scheduled run)
- Branch `agent/curriculum-movil` → PR into `agent/dev`. No open PRs (#52 merged), no comments from Roman. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, every entry already in `docs/learner` → nothing to sync. Thursday, ISO week 51 → ordinary day.
- Task: C.1, next listed relocation slice «phone / SIM shop» (roadmap 4.3 seed). Unit 12 `es-a2-tienda-movil`: `funcionar` (no me funciona / no me funcionan, gustar / doler pattern), `se_impersonal` (¿se puede…?, ¿qué se necesita?, se necesitan), `precio_al_mes` (cuesta / cuestan + al mes); input (12 lines, SIM card at a phone shop, Ane), practice (8, 4 kinds), role-play (tú, information gap: two tariffs, documents, calls abroad + international bono, payment / portability). Grounding: syllabus-design §1 (real relocation needs), morphosyntax §7 (RU «работает» / EN work for machines → *trabaja*; RU impersonal «можно» without se; RU «в месяц» → *en mes*), §10 (no subjunctive → A2), multilingual-education §1 (IT non mi funziona, si può bridges), §2 (culture note).
- Decisions (reversible, content only): A2, order 12 (last A2), prerequisites trámites + centro de salud; B1 units → 13, 14, 15 (files renamed). Placement: 3 generic A2 items. `por mes` accepted next to `al mes` (both right in Spain).
- Found while self-testing: RU / EN notes of the new `funcionar` rules started with «Русское…» / «Английское…» after the UI's «Сравни с …:» prefix → rewritten to start with content; the se tip repeated the RU note («Вы можете заплатить?») → removed from the tip.
- Tests: 573 → 582. Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, A2): «Программа» shows unit 12; dialogue → meaning question right → 9 highlights + rule cards with RU / EN / IT notes; practice «trabaja» → hint, «funciona» → right, «funciona» for *los datos* → hint, «funcionan» → right, «Mi wifi no funciona» → right; role-play with 3 learner lines (incl. *mi móvil no trabaja*) → all 3 targets used, status `tried`, offline closing works; no answer key in the input API; 390 px no horizontal scroll; no console errors.
- Open for Roman: live role-play with Gemini (does the clerk keep the tariff facts until asked, correct *no trabaja* / *¿qué necesita?* / *en mes*).

## 2026-12-16 — 3.3 pre-task focus-on-form tip from the learner's own errors (scheduled run)
- Branch `agent/pretask-tip` → PR into `agent/dev`. No open PRs (#50, #51 merged), no comments from Roman. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, everything already in `docs/learner` → nothing to sync. Wednesday, ISO week 51 → ordinary day.
- Task: 3.3. Unit role-plays already had a `focus_tip` (C.3 slice 3), but it counted every logged error equally (old ones, drill slips, other target languages) and gave no example; free scenarios had no tip. `core/pretask.py` (pure): weights free production > drill slips, recent (14 d) > old (≤ 60 d, older ignored), persistent +5, spelling / accents ×0.5; the learner's own sentence as the example (recurrent form first, source chat / practice); reason line («2 раза за последние две недели» / «встречалась уже в 3 разных днях»). Free scenarios get the top category with a short Russian tip per category (Spanish only; other languages: category + example). Teacher notes get one sentence: on a repeat, prompt self-repair (elicitation / metalinguistic), not a recast. Grounding: morphosyntax §5 (brief pre-task FFI tied to recurrent errors), §2 (prompts make morphosyntax feedback noticeable), §7 (RU→ES tips), syllabus-design §3 (one form tip per pre-task), sla §5 (persistent errors first), sla §6 (free production as the stronger signal).
- Decisions (reversible, no stored state): the weights and the 60-day cut-off above; accents at half weight before a speaking task; `SCENARIOS` entries are copied, not mutated.
- Tests: 553 → 573. Self-test (no keys, fresh DB, A2, Vitoria-Gasteiz, seeded errors from Roman's cases: *Perdona, ¿puedo?* → *Perdone, ¿me deja pasar?* on 3 days, *línea* → *cola*, *objetos* → *cosas*): «Cafetería» shows «Перед началом: Регистр» + his sentence + «встречалась уже в 3 разных днях»; the bar role-play picks `tu_usted_servicio` with the same example; one lesson turn with «Perdona, ¿me pones un café con leche de avena?» works; 1100 / 390 px no horizontal scroll; no console errors.
- Open for Roman: live check with Gemini — does the model prompt self-repair (not recast) when the reminded error comes back, without breaking the role?

## 2026-12-15 — 3.1 slice 2: warm-up cards from persistent errors (scheduled run)
- Branch `agent/srs-error-cards` → PR into `agent/dev`. Open PRs: #50 (`agent/curriculum-secretaria`, mine, no comments) → 1 open, 2a does not apply; picked a slice independent of #50 (no curriculum / placement / l1_maps files) to avoid conflicts. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, every entry already in `docs/learner` → nothing to sync. Tuesday, ISO week 51 → ordinary day.
- Task: the «cards for persistent error categories (1.6)» slice named as next in C.3 / 3.1. `core/srs.error_cards` (pure): persistent categories from `error_log.summarize`; per category up to 3 free-production forms (recurrent first, then most recent); card = the learner's sentence containing the wrong span (≤ 16 words, else the span) → the fixed sentence; `accept` = fixed sentence or the corrected span; explanation from the logged correction; `intro` = first day of the form. Queue puts own slips (exercise + error) before chunks. Grounding: sla §5 (Han 2004: escalate persistent errors with explicit feedback, targeted practice, pushed output), sla §9 (negative evidence «not X but Y»), morphosyntax §10 (error log as learner corpus).
- Decisions (reversible, additive state only): «Это не ошибка — убрать карточку» for error cards only (`POST /api/srs/{user}/suspend`, `suspended` kept in `settings.srs`, history kept); no self-grading added (Roman 2026-12-02), so a different right answer still counts as wrong — named in the PR. Error log days use the stored server-local timestamps.
- Tests: 546 → 551. Self-test (no keys, fresh DB, A2, 4 seeded errors from Roman's queue situation: *línea* ×3 days → *cola*, *objetos* → *cosas*): «Сегодня» says «…и твои частые ошибки»; warm-up card 1 = «La línea es muy larga hoy» (из твоих сообщений); typed «La fila…» → «Пока не так» + diff + explanation (fila is also right → limitation); «убрать карточку» → card gone, next card a lesson chunk; no answer in the queue API; 390 px no horizontal scroll; no console errors.
- Roman 2026-12-15 (in the session, after the report): «оставлять как есть точно не вариант» → option (b): a non-matching answer to an error card is judged by the LLM; accepted variants are stored per card (no repeat calls); without a model the answer is not graded («Не могу проверить»). Chose (b) over (c) (2–3 variants with the correction): a fixed list still misses other right fixes, which is exactly the problem; (b) costs a call only on a mismatch with a new variant. Tests 551 → 553 (fake provider). Self-test without keys: «La fila…» → «Не могу проверить», no grade, no console errors.
- Open for Roman: live check of the judge with Gemini (does it accept *fila*, reject wrong fixes; strict enough?); whether cards from LLM corrections are useful in real use.

## 2026-12-14 — C.1 slice 9: B1 unit «En la secretaría» (¿Podría…?, necesito que + subjuntivo, plazos) (scheduled run)
- Branch `agent/curriculum-secretaria` → PR into `agent/dev`. No open PRs (#47–#49 merged 13.12), no comments from Roman. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, everything already in `docs/learner` → nothing to sync. Monday, ISO week 51 → ordinary day.
- Task: C.1, next listed relocation slice «university secretariat» (Roman is a LAMS student). Unit 13 `es-b1-secretaria`: `podria_cortesia`, `necesito_que`, `plazos`; input (12 lines: enrolment certificate + convalidation signature, Itziar at the desk), practice (8, 4 kinds), role-play (usted, information gap: price and delivery of the certificate, who signs, what to bring, deadline 15 January). Grounding: syllabus-design §1 (real needs), pragmatics §3–4 (requests: conventionally indirect head act ¿podría…?, softeners; distance / power → usted), §6 (RU directness as a pragmatic-transfer hypothesis), morphosyntax §7 (RU «чтобы» + past, «через» → a través de; EN need you to, by Friday; IT fra), §10 (subjunctive in noun clauses = latest stage → B1), multilingual-education §1 (IT Potrebbe / congiuntivo bridges), §2 (culture note: sede electrónica, cita previa, idazkaritza, tú / usted).
- Decisions (reversible, content only): B1, order 13 — right after buenos-deseos (same que + subjuntivo frame), before aunque (now 14, file renamed); prerequisites tramites + buenos-deseos; usted. Linked learner situations 05.12 (classes) and 31.10 (bus: usted request). Placement: 3 generic B1 items.
- Eval (13.12 night, read for the open question from 12.12): granite4.2:3b and aya-expanse:8b return valid JSON with `correction: null` in all 50 answers, with and without the profile → it is the models, not the schema. granite4.2:3b dropped in `eval/model_candidates.txt` (the nightly removes it); aya-expanse:8b dropped too after Roman's answer in the session («Убери»). Also seen: gemini-3.1-flash-lite with the profile 0% → 17% false positives (gemma4:e2b too) — for the next scouting day.
- Found while self-testing: rule cards «Как в итальянском: Как в итальянском: Potrebbe…» and «Как в итальянском: Как congiuntivo…» (old note) → notes start with content; the RU `dayte` note repeated the tip → shortened.
- Tests: 546 → 555. Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, B1): «Программа» shows unit 13 between buenos-deseos and aunque; dialogue → meaning question right → 10 highlights + 3 rule cards with RU / EN / IT notes; practice «puedes» → hint, «podría» → right; «Queria pedir…» → accent note; role-play with 3 learner lines (*quiero un certificado*, *necesito que me firmó*, *a través de tres días*) → `necesito_que` and `plazos` used, `cortesia` not yet (quiero is not a polite form), status `tried`; no answer key in the input API; 390 px no horizontal scroll; no console errors. Offline role-play still answers «Vale, entiendo. ¿Y qué más?».
- Open for Roman: live role-play with Gemini (does the clerk stay in usted, give the facts only when asked, correct *quiero un certificado* as register and *que me firmó* as mood).

## 2026-12-13 — C.1 slice 8: relocation unit «Busco piso» (hay / está, comparatives, hay que) (scheduled run)
- Branch `agent/curriculum-piso` → PR into `agent/dev`. Open PRs: #47 (weekly research ingest, not mine, no comments) → 2a does not apply. No comments from Roman on recent PRs. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, every entry (incl. 19.11 «Allegedly», 22.11 «Overhaul» at the top) already in `docs/learner` → nothing to sync. Sunday, ISO week 50 → ordinary day.
- Task: C.1, next listed slice «more relocation (bank, renting, pharmacy)». Bank was dropped: `es-a2-tramites` role-play already is opening a bank account. Unit 11 `es-a2-busco-piso` from Notion 06.11 (calefacción incluida en el alquiler), 22.11 (reformado / a reformar), 11.12 (comparar): `hay_esta`, `comparar`, `hay_que_tener_que`; input (12 lines, phone call to the landlady), practice (8, 4 kinds), role-play (call about a flat in `{city}`, information gap: no lift, what the rent includes, fianza + first month, viewing days). Grounding: syllabus-design §1 (real needs), morphosyntax §7 (RU «есть» dropped, «более лучше», «надо» without a verb; EN more than; IT più … di), §10 (no subjunctive → A2), multilingual-education §1 (bridges), §2 (culture note: Idealista, fianza, gastos, exterior / interior).
- Decisions (reversible, content only): A2, order 11 (last A2), prerequisites en-casa + trámites, tú with the landlady (as in Spain for a private landlord; the dialogue uses tú); B1 units → 12, 13 (files renamed). Culture note checked against the law as far as known: fianza ≥ 1 month (LAU art. 36), agency fee paid by the landlord since Ley 12/2023. Placement: 3 generic A2 items; A2 has 11 units → the test still samples 9.
- New transfer rules (all with word markers, tested against right Spanish): `ru_es.est_hay`, `ru_es.mas_mejor`, `ru_es.nado`, `en_es.more_than`, `en_es.have_to` (bridge), `it_es.piu_di` (skips *más cerca / lejos del…*, which is right).
- Found while self-testing: rule cards read «Сравни с русским: В русском…», «Сравни с английским: Английское…», «Сравни с итальянским: В итальянском…» and the RU `nado` note repeated the tip → notes rewritten to start with content.
- Tests: 544 → 546. Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, A2): «Программа» shows unit 11; dialogue → meaning question right → highlights + 3 rule cards with RU / EN / IT notes; practice «Esta» for *¿___ ascensor?* → hint, «Hay» → right; role-play with 3 learner lines (incl. *Tengo pagar la fianza?*) → all 3 targets used; no answer key in the input API; 390 px no horizontal scroll; no console errors. Offline role-play still answers «Vale, entiendo. ¿Y qué más?».
- Open for Roman: live role-play with Gemini (does the landlady volunteer the lift / gastos facts only when asked, does it correct *tengo pagar*, *hay el metro*).

## 2026-12-12 (evening) — GECToR pre-check + removing dropped models (Roman in the session)
- Roman's answer to the scouting report: «Смерджу сегодня, пробуй, удаляй» → try `proofbird/gector-bert-es`, remove dropped models. Branch `agent/gector-precheck` from `agent/model-scouting-2026-12-12` (PR #45 not merged yet) → PR into `agent/dev`.
- `core/checkers/gector.py`: decoding as the model's quickstart v2.1.1 (first sub-token per word, `[CLS]` = `$START`, `min_error_prob` 0.7 from gector-meta.json, sentence kept when no word is "incorrect", ≤ 5 passes; edits APPEND / REPLACE / DELETE / DIA / SUF / VERB / CASE); word diff → LanguageTool-like matches → one correction (LT heuristic, *son → es* = agreement, not ser / estar). Pinned revision 2.1.0 (`245adb8f…`, 582 labels; the card's 5000 is v1.3.0). Author's guard rules not applied. Optional packages in `requirements-eval.txt`; `models/` git-ignored; `python -m core.checkers.gector --download`.
- Eval: `--provider gector`, `--precheck gector`, `eval.hybrid --checker gector`. Nightly: installs requirements-eval, downloads the model at the end of the first night (~440 MB), runs GECToR + `hybrid-gector-<date>.md` from the next night. `pull_candidates.ps1` removes installed models marked dropped / replaced (`ollama rm <tag>` comments) unless they are candidates again; test guards the file format.
- Tests: 525 → 537. Self-test: Hugging Face is blocked from the cloud, so a tiny real ONNX model (Gather tables) + real `tokenizers` WordPiece stood in: `python -m core.checkers.gector "No esta aqui."` → «No está aquí.» [spelling_accent]; «La casa son muy bonito.» → «La casa es muy bonita.» [agreement]; `eval.run --provider gector` on 2 cases → report written, 50% (the lexical case is out of reach for the fake). PowerShell not run (no pwsh in the cloud).
- Open for Roman: the first night only downloads; real numbers on 20.12. Real model quality / speed on his CPU unknown.

## 2026-12-12 — 5.7 model scouting (scheduled run)
- Branch `agent/model-scouting-2026-12-12` → PR into `agent/dev`. Saturday, ISO week 50 (even) → scouting day (CLAUDE.md 2b). No open PRs (#44 merged), no comments. docs/feedback: nothing new after 2026-12-05. Notion: page last edited 11.12, the 11.12 entry is already synced → nothing new.
- Read the 06.12 night: the restart-after-pull fix worked (LanguageTool + hybrid ran). gemma4:e2b best local (35% / 46%, 0% FP, still 0% on ser_estar / mood / clitic); Gemini flash-lite 84–86% with profile, FP 0%.
- Candidates: −ministral-3:3b (11% / 14%, last chance since 28.11); +gemma4:e2b-it-qat (4.3 GB, A/B with gemma4:e2b); granite4.2:3b and aya-expanse:8b kept one more night — both 0% on all 43 answered cases with no failure, which points to a schema problem (answer has `reply` but no usable `correction`), not to the models finding no error.
- Code: `eval/run.py` raw-answer trace — for answered turns without a correction the row keeps `no_correction_reason` (`no_correction_key` / `null` / `dropped`) and `raw_answer` (≤ 300 chars, scrubbed); summary `no_correction_reasons`; markdown line + raw excerpt under Misses. The raw dict is deep-copied because `LLMService._finish` rewrites it in place (found by the test for `dropped`). App unchanged. Prompt length checked: ~1.1K / ~1.4K tokens (no profile / profile), well under `num_ctx` 4096.
- Web: no new ≤ 8B text model with Spanish evidence since 28.11 (Nanbeige4.3-3B no Ollama tag / no languages; Molmo 3 is vision, Apple silicon only; MedGemma 2 E4B 6.6 GB; Qwen4 only 35B-A3B). Groq free tier: models now gpt-oss-120b/20b, qwen3.8-27b; reported cut to 10 RPM / 100 req/day from 14.12 (third-party). `proofbird/gector-bert-es` noted as a possible second pre-check (needs onnxruntime → Roman).
- Tests: 520 → 525. Self-test: `eval.run --provider ollama --model granite4.2:3b --profile roman` against a local fake Ollama server (answers without `correction`, checks `think: false`) → report line «2 answers had no `correction` key», raw answer under Misses. No UI change → no browser test.
- Open for Roman: merge before Sunday 19:00; after the night, look at the granite / aya Misses lines; gector-bert-es as a new dependency?

## 2026-12-11 — C.1 slice 7: unit «¿Cómo llego a la estación?» + C.2 placement sampling (scheduled run)
- Branch `agent/curriculum-como-llego` → PR into `agent/dev`. No open PRs (#43 merged 10.12), no comments. docs/feedback: nothing new after 2026-12-05. Friday, ISO week 50 → ordinary day.
- Notion: new entry 11.12 (six words he could not recall: бояться, at least, встречаться, сравнивать, прямо, обратно) → `docs/learner/roman-spanish.md` (+ recurrent pattern row «one RU word → several Spanish ones»); synthetic eval cases `syn-lexical-en-devolver` (*volver este billete*, EN return), `syn-preposition-ru-miedo` (*tengo miedo los perros*); map rules `ru_es.pryamo`, `ru_es.miedo`, `en_es.return` (+ bridges `ru_es.vernut`, `it_es.dritto`).
- Task: C.1, next relocation slice built from today's entry: unit 10 `es-a2-como-llego` (directions + tickets) with input / practice / role-play. Grounding: syllabus-design §1 (real needs), morphosyntax §7 (RU «прямо» polysemy, EN return), §10 (usted imperatives = subjunctive stem → only as chunks at A2), multilingual-education §1 (IT dritto / destra bridge), semantic-analysis §1 (chunks).
- C.2 (Roman 2026-12-10 decision, needed now that A2 has 10 units): sampling — `COVER_MAX` stays 9, new units ordered by «not probed in the learner's previous test» then course order; `seen_units()` reads the stored result; both placement endpoints pass it.
- Decisions (reversible): A2, order 10, prerequisite `es-a2-en-el-bar`; B1 units → 11, 12 (files renamed). Course order (not category diversity) decides which units a first test leaves out, only for sampled levels — so the newest A2 unit is the one left out.
- Found while self-testing: rule cards read «Как в русском: Как в русском «ты/вы»…» (old `ru_es.tu_usted` note, first shown on this unit) → notes start with content; tip and RU note of `recto_derecha` repeated each other → tip shortened; gap answer at the sentence start showed «sigue todo recto…» lower-case → «Sigue».
- Tests: 506 → 520. Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, A2): placement as a clear A2 twice → 13 questions each, first test leaves out `es-a2-como-llego`, re-test starts with `a2-sigue-recto` and leaves out `es-a2-centro-de-salud`; «Программа» shows unit 10; dialogue → meaning question → highlights + 3 rule cards (RU / EN / IT); practice «Sigue» right, «sigues» → hint, «a la derecha» → hint, «volver» → hint; role-play with 3 learner lines → all 3 targets used, status `tried`; no answer key in the input API; 390 px no horizontal scroll; no console errors. Offline role-play still answers «Vale, entiendo. ¿Y qué más?».
- Open for Roman: live role-play with Gemini (does the Erasmus student ask for the way back / ticket, does it correct *ve recto enfrente* / *volver el billete*).

## 2026-12-10 — C.1 slice 6: relocation unit «Me duele desde hace tres días» (centro de salud) (scheduled run)
- Branch `agent/curriculum-centro-salud` → PR into `agent/dev`. No open PRs (#42 merged this morning), no comments. docs/feedback: nothing new after 2026-12-05. Notion: no entries after 07.12 (page last edited 07.12, synced). Thursday, ISO week 50 → ordinary day.
- Task: C.1, next listed slice «more relocation (… centro de salud …)». Unit 9 `es-a2-centro-de-salud`: grammar `me_duele`, `tengo_estoy`, `desde_hace`; input (12 lines, family doctor), practice (7, 4 kinds), role-play at the reception desk (usted, information gap: free slots, what to bring, out-of-hours urgencias / 112, phone consultation). Grounding: syllabus-design §1 (relocation needs, backward design), morphosyntax §7 (transfer: RU «у меня болит» helps, EN «my head hurts», «for a week» hurt), §10 (no subjunctive → A2), multilingual-education §1 (IT bridges mi fa male, da una settimana), semantic-analysis §1 (chunks).
- Decisions (reversible, content only): A2, order 9 after `es-a2-me-lo-llevo`, prerequisites trámites + ¿cómo está?; B1 units → 10, 11 (files renamed). Placement: 3 generic A2 items; `COVER_MAX` 8 → 9 so all 9 A2 units are still probed (clear A2: 12 → 13 questions). New bridge rules carry word markers so they never show under unrelated agreement / tense corrections.
- Found while self-testing: (1) rule cards read «Как в итальянском: Как в итальянском: …» / «Как в русском: Устроено как по-русски…» — the UI already prefixes the language → notes start with the content; (2) `it_es.stare` (location note) did not fit tengo / estoy → removed from the unit's cards; (3) the transform hint named only *por* while learners also write *durante* → both named.
- Tests: 496 → 506 (new: unit, EN rules with/without evidence, bridges only on doler; content validators cover the new files generically). Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, A2): «Программа» shows unit 9 (~23 min); dialogue → meaning question → highlights + 3 rule cards with RU / EN / IT notes; practice «duele» for *los pies* → hint, «duelen» → right, «Me duele mi espalda» → hint, «Hace una semana que tengo tos» → right, «éstoy» → accent note; role-play in Vitoria-Gasteiz with 3 learner lines → all 3 targets used, status `tried`; no answer key in the input API; 390 px no horizontal scroll; no console errors.
- Roman 2026-12-10 (in the session, after the report): agreed that from the 10th unit of a level the placement test probes a sample of units instead of all → recorded in ROADMAP C.2; `COVER_MAX` stays 9.
- Open for Roman: live role-play with Gemini (does the receptionist offer the slots and the out-of-hours advice; does it correct *tengo tos por una semana*); placement keeps growing with A2 units (13 questions now).

## 2026-12-09 — C.1 slice 5: unit «Me lo llevo» (object pronouns lo / la / le) (scheduled run)
- Branch `agent/curriculum-pronombres` → PR into `agent/dev`. No open PRs (#41 merged), no comments. docs/feedback: nothing new after 2026-12-05. Notion: no entries after 07.12 (synced). Wednesday, ISO week 50 → ordinary day.
- Task: C.1, next listed slice (pronouns OD/OI), built from Roman's situations 23.11 «Адрес» (¿Me lo puedes enviar a esta dirección?), 13.11 «La percha», 13.11 «les dejé una mochila». Unit 8 `es-a2-me-lo-llevo` with input (12 lines, furniture shop + delivery), practice (7), role-play (lamp + coat stand delivery, usted, information gap: colours, price, delivery day, free shipping threshold). Grounding: morphosyntax §7 (RU→ES clitics in the L1 map), §10 (stages), semantic-analysis §1 (clitic + verb as one chunk), syllabus-design §1 (real needs).
- Decisions (reversible, content only): A2, order 8 (B1 units → 9, 10; files renamed); se lo (le → se) not taught as a rule here, only previewed — kept B1 to match the existing placement item `b1-se-lo`; level source is weak (PCIC pages not readable; DELE A2 scope from a commercial guide) → noted in SOURCES.md. `ru_es.clitic` card now names the RU dropped object and lo/la by the Spanish gender (no new specific rule: markers cannot express «pronoun missing»).
- Placement: `a2-lo-tengo` linked to `od_lo_la`; new generic A2 items `a2-le-regalo` (le), `a2-me-lo-pruebo` (me los). Clear A2 pass: 11 → 12 questions.
- Tests: 494 → 496 (unit test, dropped-object transfer test; content validators cover the new files). Self-test (no keys, fresh DB, profile ru + en C1 + it A1, Vitoria-Gasteiz, A2): «Программа» shows unit 8 (~23 min), dialogue → meaning question → 3 rule cards (RU card with «Беру!», IT bridge); practice «lo» for *alfombra* → hint about Spanish gender, «la» → right, «La doy» → hint, «¿Pueden enviármelo…?» → right, «No veo las» → hint; role-play with 3 learner lines → all 3 targets used, status `tried`; no answer key in the input API; 390 px no horizontal scroll; no console errors.
- Open for Roman: live role-play with Gemini (does the shop assistant pick up *Sí, compro* without a pronoun?).

## 2026-12-08 — C.1 slice 4: unit «Aunque haga frío» (aunque + subjuntivo / indicativo) (scheduled run)
- Branch `agent/curriculum-aunque` → PR into `agent/dev`. No open PRs (#40 merged), no comments. docs/feedback: nothing new after 2026-12-05. Notion: no entries after 07.12 (synced). Tuesday, ISO week 50 → ordinary day.
- Task: C.1, first listed next slice (aunque + subj.), from Roman's 15.11 situation «even if it's 0 degrees outside». Unit 9 `es-b1-aunque` with input / practice (8) / role-play content; validators pass, lesson ~24 min. Grounding: morphosyntax §7 (RU «даже если будет» = future; transfer), §10 (Processability: subordinate subjunctive last), sla §4, syllabus-design §1 (from real needs), multilingual-education §1 (IT *anche se* + indicativo as a contrast for a learner with Italian).
- Decisions (reversible, content only): B1, order 9, prerequisite `es-b1-buenos-deseos` (present subjunctive forms first). Source: Pacagnini 2019 (ELE manuals put the aunque alternation at B1/B2; factual/thematic subjunctive B2+ → left out). No PCIC section number (not readable from the cloud). Placement: 3 generic B1 items linked to the 3 grammar points (B1 now probes both B1 units). New transfer rules `ru_es.aunque_futuro` (marker: aunque + common future forms), `it_es.anche_se` (marker: aunque).
- Known gap (not fixed): a model that claims RU transfer for *incluso si haga* is confirmed by the category-level `ru_es.subjunctive` rule, though it is overgeneralisation (RU «если» takes the indicative). Needs a finer mood rule; left for 1.5 follow-up.
- Tests: 484 → 487 (unit, 2 transfer rules; placement / curriculum / lesson-flow tests cover the new unit generically). Self-test (no keys, fresh DB, profile ru L1 + en C1 + it A1, Vitoria-Gasteiz, B1): «Программа» shows unit 9 with steps and «Сегодня» (~24 min); API: input has no answer key, practice «hará» → hint about the RU future, «haga» → right, transform with *incluso si hace* → right, «llueve» → hint; role-play in Vitoria-Gasteiz with 2 learner turns → all 3 targets counted as used, status `tried`; no console errors. Offline role-play still answers «Vale, entiendo. ¿Y qué más?» (existing fallback).
- Open for Roman: live role-play check with Gemini (does the flatmate react to *aunque hará* / *incluso si haga*?).

## 2026-12-07 — C.1 slice 3: unit «Estaba tirando la basura cuando…» (imperfecto vs indefinido) (scheduled run)
- Branch `agent/curriculum-imperfecto` → PR into `agent/dev`. No open PRs (#38, #39 merged), no comments. docs/feedback: nothing new after 2026-12-05 (handled in #38). Notion: new entry 07.12 «Салфетки» → `docs/learner/roman-spanish.md` (+ recurrent pattern row), synthetic eval case `syn-lexical-ru-servilletas` (*servilletas húmedas* → *toallitas*), map rule `ru_es.salfetki` (confirmed by `verify_transfer`), *la servilleta* in the bar unit's vocabulary. Monday, ISO week 50 → ordinary day.
- Task: C.1, first listed next slice (imperfecto vs indefinido), grounded in Roman's 03.12 situation. Unit 8 `es-a2-estaba-cuando` with input / practice / role-play content (all validators + tests per unit pass: 15–25 min lesson, every grammar point highlighted, practised and targeted). Grounding: morphosyntax §7 (RU aspect ≠ pretérito/imperfecto), sla §4 (transfer) and §9 (developmental sequences: aspect contrast is B1 in PCIC), syllabus-design §1 (backward design from real needs), multilingual-education §4 (spiral: builds on units 2–3).
- Decisions (reversible, content only): the round trip («выходил» = went and came back) is its own grammar point because it is Roman's specific RU trap. Level/order first B1 / order 8; **changed the same day after Roman's answer in the session («следуй гайдлайнам Сервантеса или учебникам … или developmental stages»)**: A2, order 7, before `es-b1-buenos-deseos` (A2 textbooks Frecuencias A2 and Club Prisma A2 teach imperfecto + contrast before present subjunctive; Processability: subjunctive in subordinate clauses is the latest stage; PCIC pages not machine-readable from the cloud, PCIC levels of the new items cite the A2 imperfecto/indefinido uses). Placement: 3 A2 items (the B1 contrast item stays generic, unlinked — linking it made an A2 learner's A2 unit a «gap»); `COVER_MAX` = 8 so a level with 7 units is still fully probed.
- Found while self-testing: (1) the RU aspect rule appeared on all three rule cards → shown once (general fix in `grammar_cards`); (2) «Estaba tirando la basura cuando ___ el timbre» accepted only *sonó*, but in Spain *ha sonado* is right for today → «Anoche …»; (3) the dialogue first had «me llamaste» for a call minutes ago (Spain: *me has llamado*) → the call moved to «anoche». Offline role-play replies «Vale, entiendo. ¿Y qué más?» every turn (existing fallback, not this PR).
- Tests: 466 → 477. Playwright (no keys, fresh DB, profile ru+en+it, Vitoria-Gasteiz): «Программа» shows the new unit; dialogue → meaning question → highlights + 3 rule cards (RU contrast once); practice: wrong «preparé» → hint, «estaba preparando» → right with explanation; role-play in Vitoria-Gasteiz with «Perdona, ayer salía a tirar la basura.», «Estaba tirando la basura cuando me llamaste.», «Antes vivía en un piso sin ascensor…» → API shapes unchanged; 390 px no horizontal scroll; no console errors.
- Open for Roman: live role-play check with Gemini (does the neighbour correct *salía* → *he salido / bajé*); the A2 placement for a clear A2 learner is 11 questions (was 10).

## 2026-12-06 — Roman's findings 05.12: L1 attribution, vocab JSON, Yuji's voice (scheduled run)
- Branch `agent/feedback-12-05` → PR into `agent/dev`. No open PRs (#35–#37 merged). New finding file `docs/feedback/2026-12-05-preview-pr35-36.md` → handled §1–§3 before any new feature (CLAUDE.md). Notion: no new entries (page last edited 03.12, synced). Sunday, ISO week 49 → ordinary day.
- §1 L1 attribution: `core/pedagogy/transfer_check.py` (`verify_transfer`, called in `LLMService._finish` before the transfer note): gender errors checked against a noun-gender table (es/ru/it, ~70 nouns; English/Turkish have no gender), other categories need a transfer-map rule (specific markers, or a category-level contrast like «no articles in Russian»); a generic «calque from English» rule is not evidence → lexical flags without a specific rule are «возможно, влияние …»; otherwise the flag is removed. A language outside the learner's profile is rejected; without a profile the claim is still checked against the maps. Grounding: sla §4 (transfer and overgeneralisation), §9 (developmental sequences), morphosyntax §7.
- Map fixes: the ru gender-mismatch rule listed words with the *same* gender in Russian (postal, calle, sal, sangre, garaje; -ma rule: día, idioma, clima) → removed; new rules `en_es.ccion`, `ru_es.adj_after_noun`, `ru_es.absolutamente_no`. Gold relabels in `es_synthetic.jsonl`: syn-order-1 (*¿Dónde la parada está?*) → no transfer (question-formation stage), syn-order-2 (*un muy bueno profesor*) en → ru. New cases: 2 synthetic same-gender, 2 from Roman's test (`roman-2026-12-05-*`). Eval metric `false_transfer_rate` + markdown row.
- §2 vocab: `core.feedback.normalize_vocab` (JSON-string items, several objects in one string, {term, translation} → «asignatura — предмет (в учебе)», never raw JSON, ≤ 6), applied to every answer; the frontend `normalizeVocab` mirrors it.
- §3 voice: TTS voice ranking (natural/neural first, old desktop voices last), «Голос Юдзи» picker + «Чуть выше и бодрее» + «▶ Послушать», saved in localStorage per language (voices are per device); applied to chat ▶, dialogues, warm-up. No paid TTS.
- Tests: 439 → 465. Playwright (no keys, fresh DB): offline chat with «No estoy en la línea.» works; mocked model turns render «Vocab: asignatura — предмет (в учебе), aburrido — скучный», «(род)» without «влияние русского» for *El matematica*, «(слово, возможно, влияние английского)» for an unlisted calque; simulated Edge voice list → «Microsoft Elvira Online (Natural)» chosen automatically, choice survives reload; checkbox layout fixed; 390 px no horizontal scroll; no console errors.
- Follow-up 2026-12-06 (Roman in the session): «всегда надо просто проверять, ошибка идёт из-за родного языка или по другой причине»; relabel of 2 gold cases OK. → no «возможно» tags: the contract asks for `transfer_evidence` (source-language words the error copies); a lexical claim without a map rule is confirmed only when a word the correction replaced has their form (prefix ≥ 4 or similarity ≥ 0.6, Cyrillic transliterated: капитальный ~ capital); literal translations with different words (сдавать → dar) stay unconfirmed → no tag. Rejected gender claims show «не из-за русского: там такой же род». Gold evidence added to syn-lexical-1, syn-lexical-ru-overhaul. Tests 465 → 466.
- Open for Roman: does Elvira/another natural voice sound young enough (headless has no audio).

## 2026-12-05 — C.6 slice 1: Yuji's voice — persona guide, prompts, tone check (scheduled run)
- Branch `agent/yuji-tone` → PR into `agent/dev`. Open PRs: #35 (C.5 tutor memory), no comments from Roman → 1 open PR, so a new feature is allowed; C.6 is independent of #35. docs/feedback: nothing new after 2026-11-21. Notion: no new entries (page last edited 03.12, the 03.12 entry is already synced). Saturday, ISO week 49 (odd) → not a scouting day.
- Task: C.6 slice 1. `docs/persona-yuji.md` (voice: tú/ты, "we", curious, concrete effort praise, short explanations, owns technical failures, honest AI; never: guilt, streak threats, condescension, one-word verdicts; rubric of 5 criteria for an LLM judge and Roman). `core/persona.py`: `persona_prompt` appended to the free-talk prompt (now «You are Yuji, the AI study buddy in LingMate») and to the lesson prompt with the note that role-plays stay in character (persona only for `progress_note` / `correction.explanation`); `tone_issues` — conservative rule-based check (ru/en/es). Grounding: engagement.md rules 3 and 5, sla §2, multilingual-education §5–6.
- Eval: every answered turn gets `tone_issues` (reply, encouragement, progress_note, explanation); summary `tone_flagged(_rate)`, markdown row «Tone issues (Yuji guide, C.6)» + list of flagged turns.
- UI: the scan of all Russian strings in `static/index.html` found no rule breach; by reading, two catch-messages blamed the learner for a network/server error («можно сформулировать чуть подробнее и яснее», «сформулировать просьбу яснее и вежливее») → «Ой, у меня сбой — … Это не из-за тебя».
- Found while self-testing: offline (no keys) free talk answered a Spanish learner in English with the same lecture every turn («Now try to say the same idea in a slightly more structured way…») → `FREE_TALK_FALLBACK["es"]`: first turn says honestly that nothing is checked without the AI, then varied short Spanish questions, never the same line twice in a row. English keeps the legacy coach.
- Tests: 403 → 439. Playwright (no keys, fresh DB): chat with Roman's lines «No estoy en la línea.», «Gracias, me esfuerzo practicar lo más possible.» → Spanish Yuji replies; `/api/chat` keys unchanged; aborted request → new error message; only console error is the deliberately aborted request.
- Open for Roman: does the voice sound right (tú/ты, "we", humour); persona prompt adds ~250 tokens per call — OK for local models?; next slice = LLM-judge script for the rubric.

## 2026-12-04 — C.5 slice 1: tutor memory + week plan (scheduled run)
- Branch `agent/tutor-memory` → PR into `agent/dev`. No open PRs, no comments (#34 merged). docs/feedback: nothing new after 2026-11-21. Notion: no new entries (page last edited 03.12, entry 03.12 already synced). Friday, ISO week 49 → ordinary day.
- Task: C.5 — Yuji remembers the last session and proposes the week. `core/tutor_memory.py` (pure): activity days per local day (steps, warm-up log, error log, free use), `memory` (last study day + today), `week_plan` (sessions left this ISO week), `snapshot` (first plan of the week, for 5.2). Grounding: engagement.md rules 2 (rest days) and 6 (session shape), sla §5 (name the learner's difficulty), multilingual-education §4 (spiral review first, spacing).
- Decisions (reversible; only additive key `settings.week_plan`, memory is derived): 5 study days a week by default (`sessions_per_week` setting, no UI yet); a session never starts a second unit, so the week plan matches «План на сегодня»; «было трудно» = top-2 error categories of that day; a gentle «Хорошо, что снова занимаемся!» after ≥ 4 days away, never guilt.
- Found while self-testing: (1) the week plan put «Ролевая игра» of unit 1 and «Диалог» of unit 2 into today while «План на сегодня» showed only the role-play → sessions end with their unit; (2) the memory line promised «сегодня обратим на это внимание» without a feature behind it → removed (3.3 pre-task tip will do it).
- Tests: 403 → 414. Playwright (no keys, fresh DB, learner with dialogue + practice + 5 cards + 3 chat errors yesterday): «Юдзи: В прошлый раз (вчера): «В баре…» — Диалог, Упражнения; разминка 5 карточек. Было трудно: ser / estar, род.», week plan 3 sessions (Fri–Sun, 1 of 5 days done); after the bar role-play with Roman's lines («Perdona, ¿puedo?», «¿Me pones una Coca-Cola, por favor?», «Muchas gracias») → «Сегодня уже: … Ролевая игра», plan moves to unit 2; 390 px no horizontal scroll; no console errors.
- Open for Roman: 5 study days a week as default (and a profile field for it?); should the plan stay Mon–Sun or be a rolling 7 days.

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
