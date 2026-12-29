import hmac
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from core.models import (UserSettings, ChatRequest, LessonStartRequest, LessonMessageRequest, PlacementRequest,
                         PracticeCheckRequest, PracticeFinishRequest,
                         InputCheckRequest, InputFinishRequest, RoleplayRequest, SrsReviewRequest, SrsSyncRequest,
                         OwnWordRequest)
from core.storage import make_store
from core.profile import LearnerProfile, profile_from_settings
from core.scenarios import SCENARIOS
from core import scenarios as scenario_templates
from core.llm_service import LLMService
from core import acoustics, aspect_drills, budget, calques, near_synonyms, special_senses, vocab_check, verb_frames, fair_use, my_data, reminders, streak, weekly_report, wrapup, yuji
from core.feedback import correction_to_text
from core.error_log import make_entry, summarize
from core.curriculum import curriculum, get_unit, next_units
from core import placement as placement_test
from core import practice
from core import lesson_input
from core import pretask, roleplay
from core import lesson_flow
from core import srs
from core import own_words
from core import repertoire
from core import mastery
from core import feedback_policy
from core import scenario_repeat
from core import task_cycle
from core import info_gap
from core import missions
from core import cando
from core import caf
from core import basque
from core import speech_acts
from core import pronunciation
from core import dictogloss
from core import projects
from core import content_mode
from core import tutor_memory
from core import auth
from core.models import AuthRequest, DeleteMyDataRequest

from dotenv import load_dotenv

load_dotenv()

# Roadmap C.8 (c): a hosted instance (Render sets RENDER=true) must not run without login,
# or anyone with the URL could read every learner's data. LINGMATE_ALLOW_OPEN=1 overrides.
if os.getenv("RENDER") and not auth.enabled() and os.getenv("LINGMATE_ALLOW_OPEN") != "1":
    raise RuntimeError("На хостинге нужен вход: задай LINGMATE_AUTH=1 (см. docs/hosting/deploy-ru.md).")

# Roadmap C.8 (f): open sign-up without a per-learner model limit could burn the free quota.
if fair_use.signup_open() and not fair_use.daily_limit():
    print("[LingMate] LINGMATE_SIGNUP=open без LINGMATE_LLM_DAILY_LIMIT: у новых учеников нет лимита модели.")

# Roadmap C.8 (a): with LINGMATE_AUTH on, /api/* needs a session and a user may only touch
# their own data. These need no session: the page itself, status, and the auth endpoints.
_OPEN_API = {"/api/status", "/api/auth/me", "/api/auth/login", "/api/auth/signup", "/api/auth/logout"}


async def guard(request: Request) -> None:
    path = request.url.path
    if not auth.enabled() or not path.startswith("/api/") or path in _OPEN_API:
        return
    session_user = auth.read_token(request.cookies.get(auth.COOKIE_NAME))
    if not session_user:
        raise HTTPException(status_code=401, detail="Нужно войти в аккаунт.")
    named = [request.path_params.get("user_id"), request.query_params.get("user_id")]
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and await request.body():
        try:
            body = await request.json()
        except ValueError:
            body = None
        if isinstance(body, dict) and isinstance(body.get("user_id"), str):
            named.append(body["user_id"])
    if not auth.check_owner(session_user, named):
        raise HTTPException(status_code=403, detail="Это данные другого пользователя.")
    request.state.user_id = session_user


app = FastAPI(title="LingMate MVP", version="0.2.0", dependencies=[Depends(guard)])
if not auth.enabled():
    # Local single-user mode keeps the open CORS of the MVP; with login the page is same-origin.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

store = make_store()  # SQLite by default; LINGMATE_STORAGE=json for the old files
llm = LLMService()
spend = budget.BudgetGuard(lambda: store.all_usage())  # L.3: daily spend cap for the instance
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


def clean_correction(correction: dict | str | None) -> list[str]:
    # Structured corrections (roadmap 1.3) are logged as one readable line for now;
    # the full object goes to the error log in 1.6.
    text = correction_to_text(correction) if isinstance(correction, dict) else correction
    if not text:
        return []

    lowered = text.lower()
    banned_parts = [
        "gemini временно недоступен",
        "локальный резервный ответ",
        "внешней модели",
        "резервном режиме",
    ]

    if any(part in lowered for part in banned_parts):
        return []

    return [text]


def _record_usage(user_id: str | None) -> None:
    """L.1: keep the token counts of the model calls this request made (no texts). Never breaks a reply."""
    take = getattr(llm, "take_usage", None)   # test doubles of the service may not have it
    records = take() if callable(take) else []
    if not user_id:
        return
    for rec in records:
        try:
            store.add_usage(user_id, rec)
        except Exception as e:  # usage is for cost reports only
            print(f"[usage] not stored: {type(e).__name__}: {e}")
        spend.add(rec)  # L.3: counted toward today's cap even if storing failed


def _model_quota(settings: dict, user_id: str | None) -> dict:
    """C.8 (f) per-learner daily limit + L.3 daily spend cap for the whole instance."""
    quota = fair_use.status(settings, user_id)
    if quota["allowed"] and not spend.allowed():
        quota = {**quota, "allowed": False, "budget_paused": True}
    return quota


def _count_model_use(user_id: str, result: dict, quota: dict) -> None:
    """C.8 (f): count a real model answer toward the learner's daily limit; tell the page how many
    are left (only when a limit applies) and, once it is reached, why the answer is simpler."""
    used = quota["used"]
    if result.get("source") != "fallback":
        settings = store.get_settings(user_id) or {"user_id": user_id}
        used = fair_use.record(settings)
        store.save_settings(user_id, settings)
    if quota.get("budget_paused") and llm.is_configured():
        settings = store.get_settings(user_id) or {"user_id": user_id}
        if fair_use.note_once(settings):  # once a day, like the per-learner limit note
            store.save_settings(user_id, settings)
            result["quota_note_ru"] = budget.PAUSE_NOTE_RU
        return
    if quota["limit"] is not None:
        result["llm_quota"] = {"limit": quota["limit"], "used": used, "left": max(0, quota["limit"] - used)}
        if not quota["allowed"] and llm.is_configured():
            settings = store.get_settings(user_id) or {"user_id": user_id}
            if fair_use.note_once(settings):  # said once a day, not under every simple-mode reply
                store.save_settings(user_id, settings)
                result["quota_note_ru"] = fair_use.QUOTA_NOTE_RU.format(limit=quota["limit"])


_POLICY_CF = {"later": "recast", "prompt": "elicitation", "metalinguistic": "metalinguistic",
              "explicit": "explicit", "recast": "recast"}


def policy_note(user_id: str, settings: dict) -> str:
    """3.2 slice 2: the learner's known / persistent categories for the prompt (before the turn)."""
    language = settings.get("target_language") or "es"
    known = feedback_policy.known_categories((settings.get("free_use") or {}).get(language) or {},
                                             curriculum(language))
    persistent = [p["category"] for p in summarize(store.get_errors(user_id))["persistent"]]
    return feedback_policy.prompt_note(known=known, persistent=persistent)


def apply_feedback_policy(user_id: str, result: dict, settings: dict, message: str = "") -> None:
    """Roadmap 3.2: decide how to show the turn's correction from the learner's data (stage, error
    log, free-production evidence). Runs before the turn is logged, so `seen` = earlier turns only.
    The CF type actually shown is recorded in the error log; the model's choice stays `cf_type_model`."""
    corr = result.get("correction")
    if result.get("source") == "fallback" or not isinstance(corr, dict):
        return
    language = settings.get("target_language") or "es"
    entries = store.get_errors(user_id)
    known = feedback_policy.known_categories((settings.get("free_use") or {}).get(language) or {},
                                             curriculum(language))
    persistent = [p["category"] for p in summarize(entries)["persistent"]]
    policy = feedback_policy.decide(corr, learner_level=settings.get("level"), language=language,
                                    persistent=persistent, known=known,
                                    seen=feedback_policy.seen_categories(entries, language),
                                    calque=bool(calques.match(message or corr.get("original") or "", language)
                                                or calques.match_personal(corr.get("original") or "",
                                                                          settings.get("calques"))))
    if policy:
        corr["cf_type_model"] = corr.get("cf_type")
        corr["cf_type"] = _POLICY_CF[policy["mode"]]
        corr["policy"] = policy


def track_caf(user_id: str, result: dict, message: str) -> None:
    """5.9: words a real model checked (base for errors per 100 words) + first day of new features.
    3.7 slice 2: which calques the learner actually produced (listed ones without an LLM, own ones
    from the model's transfer corrections)."""
    settings = store.get_settings(user_id) or {"user_id": user_id}
    today = datetime.now().date()
    new = caf.log_features(settings, today)
    checked = result.get("source") != "fallback"
    if checked:
        caf.add_checked(settings, message, today)
    found = calques.record_turn(settings.setdefault("calques", {}), message,
                                result.get("correction") if checked else None,
                                settings.get("target_language"), today)
    if checked or new or found:
        store.save_settings(user_id, settings)


def log_error(user_id: str, result: dict, *, mode: str, message: str,
              settings: dict | None, scenario_id: str | None = None) -> None:
    """Roadmap 1.6: keep the full structured correction (not the fallback's) in the error log."""
    if result.get("source") == "fallback":
        return
    entry = make_entry(result.get("correction"), mode=mode, message=message, scenario_id=scenario_id,
                       target_language=(settings or {}).get("target_language"))
    if entry:
        store.add_error(user_id, entry)


def clean_vocab(vocab: list | None) -> list[str]:
    if not vocab:
        return []

    cleaned = []
    seen = set()

    for item in vocab:
        if not item:
            continue

        if isinstance(item, dict):
            text = (
                item.get("phrase")
                or item.get("word")
                or item.get("text")
                or item.get("label")
                or ""
            )
        else:
            text = str(item).strip()

        if not text:
            continue

        key = text.lower()
        if key in seen:
            continue

        seen.add(key)
        cleaned.append(text)

    return cleaned


@app.get("/")
def root() -> FileResponse:
    # no-cache: the service worker's background check always sees a new deploy (C.8 d)
    return FileResponse(BASE_DIR / "static" / "index.html", headers={"Cache-Control": "no-cache"})


@app.get("/privacy")
def privacy_page() -> FileResponse:
    """Roadmap 5.5: what is stored, where, who sees the messages (open, no login needed)."""
    return FileResponse(BASE_DIR / "static" / "privacy.html", media_type="text/html",
                        headers={"Cache-Control": "no-cache"})


@app.get("/sw.js")
def service_worker() -> FileResponse:
    """Roadmap C.8 (d) part 2: the service worker lives at the site root so its scope is the
    whole app; ``no-cache`` makes the browser check for a new version on every visit."""
    return FileResponse(BASE_DIR / "static" / "sw.js", media_type="application/javascript",
                        headers={"Cache-Control": "no-cache", "Service-Worker-Allowed": "/"})


@app.get("/healthz")
def healthz(db: bool = False):
    """Render's health check (every few seconds): no database call by default, so the Neon
    compute can still scale to zero. ``/healthz?db=1`` also pings the database (manual check)."""
    info = {"ok": True, "storage": type(store).__name__, "auth": auth.enabled(), "llm_budget": spend.state()}
    if db:
        try:
            store.count_accounts()
        except Exception as exc:  # noqa: BLE001 - report any driver error as unhealthy
            return Response(content=f'{{"ok": false, "error": "{type(exc).__name__}"}}',
                            status_code=503, media_type="application/json")
        info["db"] = "ok"
    return info


@app.get("/api/status")
def status():
    return {
        "ok": True,
        # Имя текущего провайдера: gemini, ollama, ... — для отладки и UI.
        "llm_provider": llm.provider_name,
        # Готов ли провайдер обрабатывать запросы.
        "llm_configured": llm.is_configured(),
        # Старое поле сохраняется для обратной совместимости с index.html.
        # Истинно, когда выбран Gemini И он настроен.
        "gemini_configured": llm.provider_name == "gemini" and llm.is_configured(),
        "scenarios": scenario_templates.render_all(None)
    }


# --- login (roadmap C.8 a) ---------------------------------------------------
throttle = auth.LoginThrottle()
signup_limiter = fair_use.SignupLimiter()


def _set_session(request: Request, response: Response, user_id: str) -> None:
    secure = request.url.scheme == "https" or request.headers.get("x-forwarded-proto") == "https"
    response.set_cookie(auth.COOKIE_NAME, auth.make_token(user_id), max_age=auth.SESSION_DAYS * 86400,
                        httponly=True, samesite="lax", secure=secure, path="/")


@app.get("/api/auth/me")
def auth_me(request: Request):
    if not auth.enabled():
        return {"auth_enabled": False, "user_id": None}
    user_id = auth.read_token(request.cookies.get(auth.COOKIE_NAME))
    first = store.count_accounts() == 0
    open_mode = fair_use.signup_open()
    return {"auth_enabled": True, "user_id": user_id, "first_account": first,
            "signup_open": first or open_mode or bool(auth.signup_code()),
            "invite_required": not first and not open_mode}


@app.post("/api/auth/signup")
def auth_signup(req: AuthRequest, request: Request, response: Response):
    if not auth.enabled():
        raise HTTPException(status_code=404, detail="Вход выключен (LINGMATE_AUTH).")
    email = auth.normalize_email(req.email)
    if not auth.valid_email(email):
        raise HTTPException(status_code=400, detail="Проверь адрес почты.")
    if len(req.password) < auth.MIN_PASSWORD:
        raise HTTPException(status_code=400, detail=f"Пароль — минимум {auth.MIN_PASSWORD} символов.")
    first = store.count_accounts() == 0
    code = auth.signup_code()
    open_mode = fair_use.signup_open() and not first
    if not first and not open_mode and not (code and hmac.compare_digest(req.signup_code or "", code)):
        raise HTTPException(status_code=403, detail="Регистрация по приглашению: нужен код.")
    ip = request.client.host if request.client else "unknown"
    if open_mode:  # C.8 (f): open sign-up is rate-limited (per IP per hour, in total per day)
        reason = signup_limiter.blocked(ip)
        if reason == "ip":
            raise HTTPException(status_code=429, detail="С этого адреса уже создали несколько аккаунтов. Попробуй через час.")
        if reason == "day":
            raise HTTPException(status_code=429, detail="Сегодня регистраций уже много. Попробуй завтра.")
    # The first account (the owner) may keep the data of an existing local user id, e.g. roman-demo.
    wanted = (req.user_id or "").strip()
    if wanted and first and not store.account_owns(wanted):
        user_id = wanted
    else:
        user_id = auth.unique_user_id(auth.user_id_from_email(email),
                                      lambda uid: store.account_owns(uid) or store.get_settings(uid) is not None)
    if not store.create_account(email, user_id, auth.hash_password(req.password)):
        raise HTTPException(status_code=409, detail="Аккаунт с этой почтой уже есть — войди.")
    if open_mode:
        signup_limiter.add(ip)
    _set_session(request, response, user_id)
    return {"ok": True, "user_id": user_id}


@app.post("/api/auth/login")
def auth_login(req: AuthRequest, request: Request, response: Response):
    if not auth.enabled():
        raise HTTPException(status_code=404, detail="Вход выключен (LINGMATE_AUTH).")
    email = auth.normalize_email(req.email)
    if throttle.locked(email):
        raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуй через 15 минут.")
    account = store.get_account(email)
    if not account or not auth.verify_password(req.password, account["password_hash"]):
        throttle.fail(email)
        raise HTTPException(status_code=401, detail="Почта или пароль не подходят.")
    throttle.clear(email)
    _set_session(request, response, account["user_id"])
    return {"ok": True, "user_id": account["user_id"]}


@app.post("/api/auth/logout")
def auth_logout(response: Response):
    response.delete_cookie(auth.COOKIE_NAME, path="/")
    return {"ok": True}


# --- my data (roadmap 5.5, C.8 f part 2) -------------------------------------
@app.get("/api/my-data/{user_id}/export")
def my_data_export(user_id: str):
    """Everything stored under the learner's id as one JSON file (no password hash)."""
    body = json.dumps(my_data.export(store, user_id), ensure_ascii=False, indent=2)
    return Response(body, media_type="application/json; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{my_data.filename(user_id)}"',
                             "Cache-Control": "no-store"})


@app.post("/api/my-data/{user_id}/delete")
def my_data_delete(user_id: str, req: DeleteMyDataRequest, response: Response):
    """Delete the learner's data and account. Cannot be undone: needs the word «удалить» and, with
    login on, the account password (a forgotten open laptop must not be enough)."""
    if not my_data.confirmed(req.confirm):
        raise HTTPException(status_code=400, detail=f"Напиши «{my_data.CONFIRM_WORD}», чтобы подтвердить.")
    if auth.enabled():
        key = "delete:" + user_id
        if throttle.locked(key):
            raise HTTPException(status_code=429, detail="Слишком много попыток. Попробуй через 15 минут.")
        account = store.account_for_user(user_id)
        if not account or not auth.verify_password(req.password or "", account["password_hash"]):
            throttle.fail(key)
            raise HTTPException(status_code=401, detail="Пароль не подходит.")
        throttle.clear(key)
    counts = store.delete_user(user_id)
    response.delete_cookie(auth.COOKIE_NAME, path="/")
    return {"ok": True, "deleted": counts}


# --- reminders (roadmap 2.4 slice a: settings + schedule; sending comes in b/c) -------
@app.get("/api/reminders/{user_id}")
def reminders_get(user_id: str, tz_offset: int = 0):
    settings = store.get_settings(user_id) or {}
    prefs = reminders.normalize(settings.get("reminders"))
    _, today = _local_today(tz_offset)
    return {"reminders": prefs, "today": reminders.day_plan(prefs, today),
            "email_time_options": reminders.EMAIL_TIME_OPTIONS}


@app.post("/api/reminders/{user_id}")
def reminders_save(user_id: str, body: dict):
    try:
        prefs = reminders.normalize(body.get("reminders") if isinstance(body.get("reminders"), dict) else body)
    except reminders.ReminderError as e:
        raise HTTPException(status_code=400, detail=str(e))
    settings = store.get_settings(user_id) or {"user_id": user_id}
    settings["reminders"] = prefs
    store.save_settings(user_id, settings)
    return {"ok": True, "reminders": prefs}


@app.get("/api/scenarios/{user_id}")
def scenarios_for(user_id: str):
    """Roadmap 4.2: scenario list with the learner's own city filled in (when it fits the language)."""
    return {"scenarios": scenario_templates.render_all(store.get_settings(user_id))}


@app.post("/api/setup")
def setup_user(settings: UserSettings):
    # Merge: the quick settings form must not wipe the onboarding profile (roadmap 1.2).
    merged = {**(store.get_settings(settings.user_id) or {}), **settings.model_dump()}
    if merged.get("languages"):
        # Keep the repertoire's L1 in sync with the quick form's native language.
        others = [l for l in merged["languages"] if l.get("level") != "L1"
                  and l.get("code") != merged["native_language"]]
        merged["languages"] = [{"code": merged["native_language"], "level": "L1"}] + others
    store.save_settings(settings.user_id, merged)
    return {"ok": True, "settings": merged}


@app.get("/api/profile/{user_id}")
def get_profile(user_id: str):
    profile = profile_from_settings(store.get_settings(user_id))
    return {"profile": profile, "onboarding_completed": bool(profile and profile["onboarding_completed"])}


@app.post("/api/profile")
def save_profile(profile: LearnerProfile):
    settings = {**(store.get_settings(profile.user_id) or {}), **profile.to_settings()}
    store.save_settings(profile.user_id, settings)
    return {"ok": True, "profile": profile_from_settings(settings)}


@app.post("/api/chat")
def chat(req: ChatRequest):
    settings = store.get_settings(req.user_id)
    if not settings:
        raise HTTPException(status_code=400, detail="Сначала нажми Save settings")

    progress = store.get_progress(req.user_id)
    history = store.get_history(req.user_id)

    quota = _model_quota(settings, req.user_id)
    language = settings.get("target_language") or "es"
    text = content_mode.get(language, req.content_id) if req.content_id else None
    if text and req.content_id not in (settings.get("content_read") or []):
        settings.setdefault("content_read", []).append(req.content_id)
        store.save_settings(req.user_id, settings)
    result = llm.free_talk(
        settings=settings,
        progress=progress,
        history=history,
        message=req.message,
        use_model=quota["allowed"],
        policy_note=(policy_note(req.user_id, settings) + content_mode.chat_note(text)) if quota["allowed"] else "",
    )
    _record_usage(req.user_id)
    _count_model_use(req.user_id, result, quota)

    store.add_message(req.user_id, "user", req.message, mode="free_talk")
    store.add_message(req.user_id, "bot", result["reply"], mode="free_talk")

    progress_note = {
        # Сохраняем коррекции от любой настоящей модели (gemini, ollama, ...),
        # но не от rule-based fallback — он не делает реальных коррекций.
        "mistakes": clean_correction(result.get("correction")) if result.get("source") != "fallback" else [],
        "vocabulary": clean_vocab(result.get("vocab", []))
    }
    store.save_progress_note(req.user_id, progress_note)
    apply_feedback_policy(req.user_id, result, settings, req.message)
    log_error(req.user_id, result, mode="free_talk", message=req.message, settings=settings)
    track_caf(req.user_id, result, req.message)
    _record_free_use(req.user_id, req.message, result, mode="free_talk")
    result["mastered_new"] = _update_mastery(req.user_id)

    return result


@app.post("/api/lesson/start")
def lesson_start(req: LessonStartRequest):
    settings = store.get_settings(req.user_id)
    if not settings:
        raise HTTPException(status_code=400, detail="Сначала нажми Save settings")

    if req.scenario_id not in SCENARIOS:
        raise HTTPException(status_code=404, detail="Scenario not found")

    lesson = scenario_templates.render(req.scenario_id, settings)  # 4.2: the learner's city
    # Pre-task focus on form from the learner's own errors (roadmap 3.3, morphosyntax §5).
    tip = pretask.scenario_tip(store.get_errors(req.user_id), lesson.get("target_language"))
    lesson["form_tip"] = tip
    lesson["teacher_notes"] = lesson.get("teacher_notes", "") + pretask.focus_note(tip)
    # 3.4: a repeat of a finished scenario comes with new details (morphosyntax §5).
    repeat = scenario_repeat.apply(lesson, req.scenario_id, settings.get("scenario_reps") or {})
    # 4.1: outcome + follow-up chunks (pre-task), the learner's turns for the post-task summary.
    task_cycle.prepare(lesson, req.scenario_id)
    lesson["started_at"] = datetime.now().isoformat(timespec="seconds")
    # 4.4: facts only the role knows; a repeat (3.4) gets other values.
    run = ((settings.get("scenario_reps") or {}).get(req.scenario_id) or {}).get("count", 0)
    find_out = info_gap.prepare(lesson, req.scenario_id, run)
    store.save_active_lesson(req.user_id, {"scenario_id": req.scenario_id, **lesson})

    intro = {
        "title": lesson["title"],
        "goal": lesson["goal"],
        "situation": lesson["situation"],
        "example_dialogue": lesson["example_dialogue"],
        "key_phrases": lesson["key_phrases"],
        "form_tip": tip,
        "repeat": repeat,
        "follow_up": lesson.get("follow_up", []),
        "find_out": find_out,
        # 4.9: intercultural note + one reflection question (multilingual-education §2)
        "culture_ru": lesson.get("culture_ru", ""),
        "reflection_ru": lesson.get("reflection_ru", ""),
    }
    return intro


@app.post("/api/lesson/message")
def lesson_message(req: LessonMessageRequest):
    settings = store.get_settings(req.user_id)
    lesson = store.get_active_lesson(req.user_id)

    if not settings or not lesson:
        raise HTTPException(status_code=400, detail="Сначала начни урок")

    history = store.get_history(req.user_id)
    quota = _model_quota(settings, req.user_id)
    result = llm.lesson_turn(
        settings=settings,
        lesson=lesson,
        history=history,
        message=req.message,
        use_model=quota["allowed"],
        policy_note=policy_note(req.user_id, settings) if quota["allowed"] else "",
    )
    _record_usage(req.user_id)
    _count_model_use(req.user_id, result, quota)

    store.add_message(req.user_id, "user", req.message, mode="lesson")
    store.add_message(req.user_id, "bot", result["roleplay_reply"], mode="lesson")

    progress_note = {
        "mistakes": clean_correction(result.get("correction")) if result.get("source") != "fallback" else [],
        "vocabulary": clean_vocab(result.get("vocab", [])),
        "completed_scenarios": [lesson["scenario_id"]] if result.get("should_finish") else []
    }
    store.save_progress_note(req.user_id, progress_note)
    apply_feedback_policy(req.user_id, result, settings, req.message)
    log_error(req.user_id, result, mode="lesson", message=req.message, settings=settings,
              scenario_id=lesson.get("scenario_id"))
    track_caf(req.user_id, result, req.message)

    unit_rp = roleplay.is_unit_lesson(lesson)
    _record_free_use(req.user_id, req.message, result, mode="roleplay" if unit_rp else "lesson",
                     only_unit=lesson.get("unit_id") if unit_rp else None)
    if roleplay.is_unit_lesson(lesson):
        # Curriculum role-play (C.3 slice 3): which of the unit's forms the learner used, no LLM.
        result["targets_new"] = roleplay.track(lesson, req.message)
        result["targets_used"] = lesson["targets_used"]
        store.save_active_lesson(req.user_id, lesson)
        if result.get("should_finish"):
            result["roleplay_summary"] = _finish_roleplay(req.user_id, lesson, finished=True)
    elif lesson.get("scenario_id") in SCENARIOS:
        lesson.setdefault("said", []).append(req.message)
        store.save_active_lesson(req.user_id, lesson)
    if not unit_rp and result.get("should_finish") and lesson.get("scenario_id") in SCENARIOS:
        result["task_summary"] = task_cycle.summary(lesson, store.get_errors(req.user_id), finished=True)
        # offline the role cannot give the facts, so there is nothing fair to ask
        result["gap_questions"] = info_gap.questions(lesson) if result.get("source") != "fallback" else []
        fresh = store.get_settings(req.user_id) or {}
        result["repeat_next"] = scenario_repeat.record(fresh.setdefault("scenario_reps", {}),
                                                       lesson["scenario_id"], datetime.now().date())
        result["mission"] = missions.offer(fresh.setdefault("missions", {}), lesson["scenario_id"], datetime.now())
        store.save_settings(req.user_id, fresh)
    result["mastered_new"] = _update_mastery(req.user_id)

    return result


@app.get("/api/caf/{user_id}")
def caf_get(user_id: str, weeks: int = 4, tz_offset: int = 0):
    """5.9: weekly written CAF indices from the learner's own turns (trends, not grades)."""
    settings = store.get_settings(user_id) or {}
    _, today = _local_today(tz_offset)
    weeks = min(max(weeks, 1), 12)
    history = store.get_history(user_id, limit=2000)
    return caf.weekly(history, store.get_errors(user_id), settings.get("checked_words") or {}, today,
                      weeks=weeks, language=(settings.get("target_language") or "es").split("-")[0],
                      feature_log=settings.get("feature_log") or {})


@app.get("/api/speech-acts/{user_id}")
def speech_acts_list(user_id: str, language: str | None = None):
    """4.10: speech-act lessons with the learner's progress."""
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    return {"lessons": speech_acts.overview(language, settings)}


@app.get("/api/speech-acts/{user_id}/{lesson_id}")
def speech_act_get(user_id: str, lesson_id: str, language: str | None = None):
    settings = store.get_settings(user_id) or {}
    les = speech_acts.lessons_for(language or settings.get("target_language") or "es").get(lesson_id)
    if les is None:
        raise HTTPException(status_code=404, detail="Нет такого урока.")
    return speech_acts.public(les)


@app.post("/api/speech-acts/{user_id}/{lesson_id}/check")
def speech_act_check(user_id: str, lesson_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    les = speech_acts.lessons_for(body.get("language") or settings.get("target_language") or "es").get(lesson_id)
    if les is None:
        raise HTTPException(status_code=404, detail="Нет такого урока.")
    try:
        result = speech_acts.check(les, str(body.get("ranking") or ""), [str(k) for k in body.get("order") or []])
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Неверный порядок.") from e
    speech_acts.record(settings, lesson_id, result, datetime.now())
    store.save_settings(user_id, settings)
    return result


@app.get("/api/pronunciation/{user_id}")
def pronunciation_list(user_id: str, language: str | None = None):
    """6.0: intro lessons per sound with the learner's last listening result."""
    settings = store.get_settings(user_id) or {}
    return {"sounds": pronunciation.overview(language or settings.get("target_language") or "es", settings)}


@app.get("/api/pronunciation/{user_id}/{sound_id}")
def pronunciation_get(user_id: str, sound_id: str, language: str | None = None):
    settings = store.get_settings(user_id) or {}
    snd = pronunciation.sounds_for(language or settings.get("target_language") or "es").get(sound_id)
    if snd is None:
        raise HTTPException(status_code=404, detail="Нет такого звука.")
    return snd.model_dump()


@app.post("/api/pronunciation/{user_id}/{sound_id}")
def pronunciation_result(user_id: str, sound_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    language = body.get("language") or settings.get("target_language") or "es"
    if sound_id not in pronunciation.sounds_for(language):
        raise HTTPException(status_code=404, detail="Нет такого звука.")
    try:
        rec = pronunciation.record(settings, sound_id, int(body.get("right") or 0), int(body.get("total") or 0),
                                   datetime.now())
    except (ValueError, TypeError) as e:
        raise HTTPException(status_code=400, detail="Неверный результат.") from e
    store.save_settings(user_id, settings)
    return rec


@app.get("/api/dictogloss/{user_id}")
def dictogloss_list(user_id: str, language: str | None = None):
    """4.7: units whose dialogue the learner has met — their passages can be rebuilt."""
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    met = settings.get("input") or {}
    done = settings.get("dictogloss") or {}
    return {"units": [{"unit": u.id, "title_ru": u.title_ru, "done": u.id in done}
                      for u in curriculum(language) if u.id in met and lesson_input.input_for(language, u.id)]}


@app.get("/api/dictogloss/{user_id}/{unit_id}")
def dictogloss_get(user_id: str, unit_id: str, language: str | None = None):
    settings = store.get_settings(user_id) or {}
    ps = dictogloss.passage(lesson_input.input_for(language or settings.get("target_language") or "es", unit_id))
    if ps is None:
        raise HTTPException(status_code=404, detail="Нет текста для этого урока.")
    return {"unit": unit_id, "text": ps["text"], "lines": len(ps["lines"])}


@app.post("/api/dictogloss/{user_id}/{unit_id}")
def dictogloss_check(user_id: str, unit_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    ps = dictogloss.passage(lesson_input.input_for(body.get("language") or settings.get("target_language") or "es",
                                                   unit_id))
    if ps is None:
        raise HTTPException(status_code=404, detail="Нет текста для этого урока.")
    result = dictogloss.compare(ps, str(body.get("text") or "")[:3000])
    settings.setdefault("dictogloss", {})[unit_id] = {"got": result["got"], "total": result["total"],
                                                      "at": datetime.now().isoformat(timespec="seconds")}
    store.save_settings(user_id, settings)
    return result


@app.get("/api/projects/{user_id}")
def projects_list(user_id: str, language: str | None = None, tz_offset: int = 0):
    """4.5: mini-projects with today's open step."""
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    _, today = _local_today(tz_offset)
    state = settings.get("projects") or {}
    return {"projects": [projects.status(p, state.get(p.id), today) for p in projects_for_lang(language)
                         if p.fits(settings.get("goal"), started=bool(state.get(p.id)))]}  # 4.3: by goal


def projects_for_lang(language: str):
    return list(projects.projects_for(language).values())


@app.get("/api/projects/{user_id}/{project_id}/{step_id}")
def project_step(user_id: str, project_id: str, step_id: str, language: str | None = None):
    settings = store.get_settings(user_id) or {}
    pr = projects.projects_for(language or settings.get("target_language") or "es").get(project_id)
    step = next((s for s in pr.steps if s.id == step_id), None) if pr else None
    if step is None:
        raise HTTPException(status_code=404, detail="Нет такого шага.")
    saved = (((settings.get("projects") or {}).get(project_id) or {}).get("steps") or {}).get(step_id) or {}
    return {"title_ru": step.title_ru, "task_ru": step.task_ru, "model": step.model,
            "parts_ru": [p.label_ru for p in step.parts], "draft": saved.get("text", "")}


@app.post("/api/projects/{user_id}/{project_id}/{step_id}")
def project_submit(user_id: str, project_id: str, step_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    pr = projects.projects_for(body.get("language") or settings.get("target_language") or "es").get(project_id)
    if pr is None:
        raise HTTPException(status_code=404, detail="Нет такого проекта.")
    tz = min(max(int(body.get("tz_offset") or 0), -900), 900)
    now = datetime.now(timezone.utc) - timedelta(minutes=tz)
    try:
        out = projects.submit(pr, settings.setdefault("projects", {}).setdefault(project_id, {}), step_id,
                              str(body.get("text") or ""), now.replace(tzinfo=None))
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Этот шаг сейчас закрыт.") from e
    store.save_settings(user_id, settings)
    return out


@app.get("/api/content/{user_id}")
def content_list(user_id: str, language: str | None = None):
    """4.6: short graded texts, the learner's interests first."""
    settings = store.get_settings(user_id) or {}
    return {"texts": content_mode.ranked(language or settings.get("target_language") or "es",
                                         settings.get("interests") or [], settings.get("content_read") or [])}


@app.get("/api/content/{user_id}/{text_id}")
def content_get(user_id: str, text_id: str, language: str | None = None):
    settings = store.get_settings(user_id) or {}
    t = content_mode.get(language or settings.get("target_language") or "es", text_id)
    if t is None:
        raise HTTPException(status_code=404, detail="Нет такого текста.")
    return t.model_dump()


@app.get("/api/basque/{user_id}")
def basque_get(user_id: str):
    """4.11: signage, greetings and school models in Basque (recognition only)."""
    return {"layer": basque.for_learner(store.get_settings(user_id) or {})}


@app.get("/api/can-do/{user_id}")
def can_do_get(user_id: str, language: str | None = None):
    """5.1: CEFR can-do statements with evidence from completed tasks (read-only)."""
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    units = curriculum(language)
    return cando.tracker(units, settings, _mastery_overview(user_id, settings, language, units))


@app.post("/api/missions/{user_id}")
def mission_mark(user_id: str, body: dict):
    """4.8: the learner did the real-life mission (or not yet)."""
    settings = store.get_settings(user_id) or {"user_id": user_id}
    try:
        out = missions.mark(settings.setdefault("missions", {}), str(body.get("key") or ""),
                            str(body.get("outcome") or ""), datetime.now())
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Нет такого задания.") from e
    store.save_settings(user_id, settings)
    return {**out, "wins": missions.today_view(settings["missions"])["wins"]}


@app.post("/api/lesson/gap-check")
def lesson_gap_check(body: dict):
    """4.4: the learner's answers about the facts they had to find out in the scenario."""
    lesson = store.get_active_lesson(str(body.get("user_id") or ""))
    answers = body.get("answers")
    if not lesson or not lesson.get("gap") or not isinstance(answers, dict):
        raise HTTPException(status_code=400, detail="Нет сценария с вопросами.")
    return info_gap.check(lesson, answers)


def _contents(language: str, units) -> dict:
    return {u.id: {"input": lesson_input.input_for(language, u.id),
                   "practice": practice.practice_for(language, u.id),
                   "roleplay": roleplay.roleplay_for(language, u.id)} for u in units}


def _record_free_use(user_id: str, message: str, result: dict, *, mode: str, only_unit: str | None = None) -> None:
    """C.4: which unit forms the learner used in free production (role-play / chat) and whether the
    turn's correction says they were wrong. Offline fallback = unchecked (no checker). In a unit
    role-play only that unit counts (patterns of other units overlap, e.g. «me pones» / «pones»)."""
    settings = store.get_settings(user_id) or {}
    language = settings.get("target_language") or "es"
    units = {u.id: u for u in curriculum(language) if only_unit in (None, u.id)}
    hits = mastery.hits_by_unit(message, {u: roleplay.roleplay_for(language, u) for u in units})
    if not hits:
        return
    corr = result.get("correction")
    category = corr.get("error_category") if isinstance(corr, dict) else None
    evidence = settings.setdefault("free_use", {}).setdefault(language, {})
    for unit_id, grammar_ids in hits.items():
        mastery.record_use(evidence, units[unit_id], grammar_ids, category,
                           checked=result.get("source") != "fallback", now=datetime.now(), mode=mode)
    store.save_settings(user_id, settings)


def _mastery_overview(user_id: str, settings: dict, language: str, units) -> dict:
    contents = _contents(language, units)
    steps = {u.id: lesson_flow.unit_steps(u.id, contents[u.id], settings) for u in units}
    persistent = [p["category"] for p in summarize(store.get_errors(user_id))["persistent"]]
    return mastery.overview(units, steps, settings, language, persistent, datetime.now())


def _update_mastery(user_id: str) -> list:
    """Stamp units mastered for the first time; returns [{unit, title_ru}] for the UI."""
    settings = store.get_settings(user_id) or {}
    language = settings.get("target_language") or "es"
    units = curriculum(language)
    if not units:
        return []
    new = mastery.stamp_new(settings, language, _mastery_overview(user_id, settings, language, units), datetime.now())
    if new:
        store.save_settings(user_id, settings)
    titles = {u.id: u.title_ru for u in units}
    return [{"unit": u, "title_ru": titles[u]} for u in new]


def _finish_roleplay(user_id: str, lesson: dict, *, finished: bool) -> dict:
    """Post-task summary, stored under settings["roleplay"][unit_id] (additive)."""
    summary = roleplay.summarize(lesson, finished)
    settings = store.get_settings(user_id) or {"user_id": user_id}
    prev = settings.get("roleplay", {}).get(lesson["unit_id"])
    if finished or not (prev and prev.get("outcome_reached")):
        settings.setdefault("roleplay", {})[lesson["unit_id"]] = roleplay.record(summary)
        if finished:   # 4.8: a real-life mission for a finished task
            summary["mission"] = missions.offer(settings.setdefault("missions", {}), "unit:" + lesson["unit_id"],
                                                datetime.now())
        store.save_settings(user_id, settings)
    return summary


@app.get("/api/history/{user_id}")
def history(user_id: str, mode: str = "free_talk", limit: int = 20):
    """Roadmap C.8 (c): the last free-talk messages, so another device shows the same chat."""
    limit = max(1, min(limit, 50))
    items = [m for m in store.get_history(user_id, limit=limit * 4) if m.get("mode") == mode]
    return {"user_id": user_id, "mode": mode, "messages": items[-limit:]}


@app.get("/api/progress/{user_id}")
def progress(user_id: str):
    settings = store.get_settings(user_id)
    return {
        "settings": settings,
        "progress": store.get_progress(user_id),
        "history": store.get_history(user_id, limit=20)
    }

@app.get("/api/progress/{user_id}/errors")
def progress_errors(user_id: str, window_days: int = 7):
    """Learner corpus (roadmap 1.6): counts per category, trend, persistent and possibly avoided structures."""
    settings = store.get_settings(user_id) or {}
    learner_messages = [m["message"] for m in store.get_history(user_id, limit=500) if m.get("sender") == "user"]
    window_days = min(max(window_days, 1), 90)
    return {
        "user_id": user_id,
        **summarize(store.get_errors(user_id), window_days=window_days, learner_messages=learner_messages,
                    target_language=settings.get("target_language", "es"), level=settings.get("level")),
    }


@app.get("/api/curriculum/{language}")
def curriculum_map(language: str, done: str = "", level: str | None = None):
    """Curriculum map (roadmap C.1): units in course order + which ones are open next.
    `done` = comma-separated unit ids (progress tracking comes with C.3/C.4)."""
    units = curriculum(language)
    done_ids = [d for d in done.split(",") if d]
    return {"language": language, "units": [u.summary() for u in units],
            "next": [u.id for u in next_units(units, done_ids, level=level)],
            "practice": [u.id for u in units if practice.practice_for(language, u.id)],
            "input": [u.id for u in units if lesson_input.input_for(language, u.id)],
            "roleplay": [u.id for u in units if roleplay.roleplay_for(language, u.id)]}


@app.get("/api/curriculum/{language}/units/{unit_id}")
def curriculum_unit(language: str, unit_id: str):
    unit = get_unit(language, unit_id)
    if unit is None:
        raise HTTPException(status_code=404, detail="Unit not found")
    return unit.model_dump()


def _practice_set(language: str, unit_id: str):
    unit = get_unit(language, unit_id)
    ps = practice.practice_for(language, unit_id) if unit else None
    if ps is None:
        raise HTTPException(status_code=404, detail="No practice for this unit")
    return unit, ps


@app.get("/api/curriculum/{language}/units/{unit_id}/practice")
def practice_get(language: str, unit_id: str):
    """Controlled practice (roadmap C.3 slice 1): exercises without the answer key."""
    unit, ps = _practice_set(language, unit_id)
    return {"unit": unit.id, "title_ru": unit.title_ru,
            "grammar": [{"id": g.id, "label_ru": g.label_ru, "tip_ru": g.tip_ru} for g in unit.grammar],
            "exercises": [e.public() for e in ps.exercises]}


@app.post("/api/curriculum/{language}/units/{unit_id}/practice/check")
def practice_check(language: str, unit_id: str, req: PracticeCheckRequest):
    """Checked on the server, no LLM: graded hints, then the answer with a diff."""
    unit, ps = _practice_set(language, unit_id)
    ex = ps.by_id().get(req.exercise_id)
    if ex is None:
        raise HTTPException(status_code=404, detail="Exercise not found")
    res = practice.check(ex, req.response, req.attempt)
    entry = practice.error_entry(ex, unit, req.response, res, target_language=language) if req.user_id else None
    if entry:
        store.add_error(req.user_id, entry)
    return res


@app.post("/api/curriculum/{language}/units/{unit_id}/practice/finish")
def practice_finish(language: str, unit_id: str, req: PracticeFinishRequest):
    """Summary stored under settings["practice"][unit_id] (additive). «practised», not «done»."""
    unit, ps = _practice_set(language, unit_id)
    summary = practice.summarize(ps, [r.model_dump() for r in req.results], unit)
    settings = store.get_settings(req.user_id) or {"user_id": req.user_id, "target_language": language}
    settings.setdefault("practice", {})[unit.id] = practice.record(summary)
    store.save_settings(req.user_id, settings)
    return summary


def _input_set(language: str, unit_id: str):
    unit = get_unit(language, unit_id)
    inp = lesson_input.input_for(language, unit_id) if unit else None
    if inp is None:
        raise HTTPException(status_code=404, detail="No dialogue for this unit")
    return unit, inp


@app.get("/api/curriculum/{language}/units/{unit_id}/input")
def input_get(language: str, unit_id: str, user_id: str | None = None):
    """Input + noticing (roadmap C.3 slice 2): dialogue with target-form spans, questions without
    the key, rule cards with the contrast for the learner's known languages (from the profile)."""
    unit, inp = _input_set(language, unit_id)
    out = lesson_input.public(inp, unit, store.get_settings(user_id) if user_id else None)
    # 4.9: the unit's intercultural note + reflection question, shown after the noticing cards
    return {**out, "culture_ru": unit.culture_ru, "reflection_ru": unit.reflection_ru}


@app.post("/api/curriculum/{language}/units/{unit_id}/input/check")
def input_check(language: str, unit_id: str, req: InputCheckRequest):
    """Comprehension / noticing answer: shown at once, never logged as an error (not production)."""
    _, inp = _input_set(language, unit_id)
    q = inp.by_id().get(req.question_id)
    if q is None:
        raise HTTPException(status_code=404, detail="Question not found")
    return lesson_input.check(q, req.choice)


@app.post("/api/curriculum/{language}/units/{unit_id}/input/finish")
def input_finish(language: str, unit_id: str, req: InputFinishRequest):
    """Stored under settings["input"][unit_id] (additive): the dialogue step was done."""
    unit, inp = _input_set(language, unit_id)
    summary = lesson_input.summarize(inp, [r.model_dump() for r in req.results])
    settings = store.get_settings(req.user_id) or {"user_id": req.user_id, "target_language": language}
    settings.setdefault("input", {})[unit.id] = lesson_input.record(summary)
    store.save_settings(req.user_id, settings)
    return summary


@app.post("/api/curriculum/{language}/units/{unit_id}/roleplay/start")
def roleplay_start(language: str, unit_id: str, req: RoleplayRequest):
    """Role-play hand-off (roadmap C.3 slice 3): pre-task card + the unit's task as the active
    lesson; the turns then go through /api/lesson/message like any scenario."""
    unit = get_unit(language, unit_id)
    rp = roleplay.roleplay_for(language, unit_id) if unit else None
    if rp is None:
        raise HTTPException(status_code=404, detail="No role-play for this unit")
    settings = store.get_settings(req.user_id)
    if not settings:
        raise HTTPException(status_code=400, detail="Сначала нажми Save settings")
    lesson = roleplay.build_lesson(rp, unit, settings, store.get_errors(req.user_id))
    store.save_active_lesson(req.user_id, lesson)
    return roleplay.public_intro(lesson)


@app.post("/api/curriculum/{language}/units/{unit_id}/roleplay/finish")
def roleplay_finish(language: str, unit_id: str, req: RoleplayRequest):
    """The learner ends the role-play before the outcome: stored as «tried» (never overwrites a reached outcome)."""
    lesson = store.get_active_lesson(req.user_id)
    if not roleplay.is_unit_lesson(lesson) or lesson.get("unit_id") != unit_id:
        raise HTTPException(status_code=400, detail="Нет активной ролевой игры этого урока")
    return _finish_roleplay(req.user_id, lesson, finished=False)


@app.get("/api/practice/{user_id}")
def practice_progress(user_id: str):
    settings = store.get_settings(user_id) or {}
    return {"practice": settings.get("practice", {}), "input": settings.get("input", {}),
            "roleplay": settings.get("roleplay", {})}


@app.get("/api/lesson-flow/{user_id}")
def lesson_flow_get(user_id: str, language: str | None = None, tz_offset: int = 0):
    """One lesson flow (roadmap C.3 slice 4): the current unit, its steps dialogue → practice →
    role-play, and today's steps within the learner's daily goal (later steps go to next sessions).
    `tz_offset` = JS getTimezoneOffset() so «today» is the learner's local day."""
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    settings = {**settings, "target_language": language}
    units = curriculum(language)
    contents = _contents(language, units)
    tz_offset = min(max(tz_offset, -900), 900)
    today = (datetime.now(timezone.utc) - timedelta(minutes=tz_offset)).date()
    reviews = _reviews_today(settings, language, today)
    result = lesson_flow.plan([u.id for u in units], contents, settings, today=today, tz_offset_min=tz_offset,
                              extra_minutes_today=srs.minutes_for_reviews(reviews))
    unit = get_unit(language, result["unit"]) if result["unit"] else None
    result["unit_title"] = unit.title_ru if unit else None
    cards = _srs_cards(language, settings, tz_offset, user_id)
    result["review"] = srs.summary(cards, _srs_states(settings, language), today, reviews)
    # C.4: mastery on evidence (not steps) + one earlier unit for spiral review.
    result["mastery"] = _mastery_overview(user_id, settings, language, units)
    result["review_unit"] = mastery.review_suggestion(units, result["mastery"])
    # 4.11: the Basque layer exists for this learner (loaded only when opened).
    result["basque"] = basque.applies(settings)
    # 4.8: the open real-life mission + real-life wins.
    result["missions"] = missions.today_view(settings.get("missions") or {})
    # 3.4: one finished scenario due for a repeat with new details.
    due = scenario_repeat.due(settings.get("scenario_reps") or {}, SCENARIOS, language, today)
    result["scenario_repeat"] = ({**due[0], "title": scenario_templates.render(due[0]["scenario_id"], settings)["title"]}
                                 if due else None)
    # C.5: Yuji remembers the last session and proposes the week's plan (derived, nothing new stored
    # except the week's first plan snapshot for the weekly report, 5.2).
    titles = {u.id: u.title_ru for u in units}
    errors = store.get_errors(user_id)
    steps = {u.id: lesson_flow.unit_steps(u.id, contents[u.id], settings) for u in units}
    result["memory"] = tutor_memory.memory(settings, errors, language, titles, today=today, tz_offset_min=tz_offset)
    result["week"] = tutor_memory.week_plan(
        [u.id for u in units], steps, result["unit"], settings, errors, language, titles, today=today,
        tz_offset_min=tz_offset, minutes_today=result["minutes_today"], review_unit=result["review_unit"])
    # 2.1: forgiving streak + totals, derived from steps, warm-up log and free-talk messages.
    days, msg_days = _study_days(user_id, settings, language, tz_offset, steps)
    result["streak"] = streak.summary(days, today)
    # 2.3: Yuji's state + one line (milestones, goal, effort; never guilt).
    mastered_today = any(lesson_flow._local_day((m or {}).get("mastered_at"), tz_offset) == today
                         for m in ((settings.get("mastery") or {}).get(language) or {}).values()
                         if isinstance(m, dict))
    result["yuji"] = yuji.reaction(today=today, study_days=days, streak=result["streak"],
                                   goal_met=bool(result.get("goal_met")), mastered_today=mastered_today)
    # 2.2: wrap-up of the day — 1 highlight + 1 thing to remember (engagement rule 6).
    result["wrapup"] = wrapup.day_wrapup(
        today=today, local_day=lambda at: lesson_flow._local_day(at, tz_offset), steps_by_unit=steps,
        unit_titles=titles, free_use=(settings.get("free_use") or {}).get(language) or {},
        grammar_labels={(u.id, g.id): g.label_ru for u in units for g in u.grammar}, errors=errors,
        reviews_today=reviews, messages_today=sum(d == today for d in msg_days),
        unit_chunks={u.id: [c.es for c in u.chunks] for u in units})
    raw = store.get_settings(user_id)
    if raw and tutor_memory.snapshot(raw, language, result["week"], datetime.now().isoformat(timespec="seconds")):
        store.save_settings(user_id, raw)
    return {"language": language, **result}


def _study_days(user_id: str, settings: dict, language: str, tz_offset: int, steps: dict):
    """2.1: the learner's study days (lesson steps, warm-up log, own chat messages) + message days."""
    step_days = [lesson_flow._local_day(st.get("at"), tz_offset) for sts in steps.values() for st in sts
                 if st.get("status") in ("done", "tried")]
    msg_days = [lesson_flow._local_day(m.get("timestamp"), tz_offset)
                for m in store.get_history(user_id, limit=5000) if m.get("sender") == "user"]
    return streak.study_days(step_days, ((settings.get("srs_log") or {}).get(language) or {}), msg_days), msg_days


# --- weekly report + reflection (roadmap 5.2) -----------------------------------
@app.get("/api/weekly/{user_id}")
def weekly_get(user_id: str, language: str | None = None, tz_offset: int = 0):
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    tz_offset, today = _local_today(tz_offset)
    units = curriculum(language)
    contents = _contents(language, units)
    steps = {u.id: lesson_flow.unit_steps(u.id, contents[u.id], settings) for u in units}
    days, _ = _study_days(user_id, settings, language, tz_offset, steps)
    week = weekly_report.week_start(today).isoformat()
    rep = weekly_report.build(
        today=today, local_day=lambda at: lesson_flow._local_day(at, tz_offset), study_days=days,
        steps_by_unit=steps, unit_titles={u.id: u.title_ru for u in units},
        review_log=(settings.get("srs_log") or {}).get(language) or {}, minutes_for_reviews=srs.minutes_for_reviews,
        srs_states=_srs_states(settings, language), errors=store.get_errors(user_id), category_ru=srs.CATEGORY_RU,
        roleplay=settings.get("roleplay") or {}, plan_snapshot=((settings.get("week_plan") or {}).get(language) or {}).get(week),
        reflection=((settings.get("reflection") or {}).get(language) or {}).get(week))
    return {"language": language, **rep}


@app.post("/api/weekly/{user_id}/reflection")
def weekly_reflection(user_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    language = body.get("language") or settings.get("target_language") or "es"
    try:
        rec = weekly_report.save_reflection(settings, language, str(body.get("week_start") or ""),
                                            str(body.get("hard") or ""), str(body.get("next") or ""))
    except ValueError as e:
        raise HTTPException(status_code=400, detail="Неделя указана неверно.") from e
    store.save_settings(user_id, settings)
    return {"ok": True, "reflection": rec}


# --- 3.9: receptive vocabulary coverage check -----------------------------------
@app.get("/api/vocab-check/{user_id}")
def vocab_check_get(user_id: str, language: str | None = None, tz_offset: int = 0):
    settings = store.get_settings(user_id) or {}
    language = language or settings.get("target_language") or "es"
    cs = vocab_check.check_for(language)
    if cs is None:
        return {"available": False}
    _, today = _local_today(tz_offset)
    results = ((settings.get("vocab_checks") or {}).get(language)) or []
    return {"available": True, "items": cs.items(), **vocab_check.status(results, today)}


@app.post("/api/vocab-check/{user_id}")
def vocab_check_finish(user_id: str, body: dict):
    settings = store.get_settings(user_id) or {"user_id": user_id}
    language = body.get("language") or settings.get("target_language") or "es"
    cs = vocab_check.check_for(language)
    known = body.get("known")
    if cs is None or not isinstance(known, list):
        raise HTTPException(status_code=400, detail="Проверка словаря недоступна для этого языка.")
    result = vocab_check.score(cs, [str(w) for w in known])
    results = settings.setdefault("vocab_checks", {}).setdefault(language, [])
    results.append(result)
    store.save_settings(user_id, settings)
    _, today = _local_today(int(body.get("tz_offset") or 0))
    return {"result": result, **vocab_check.status(results, today)}


def _local_today(tz_offset: int):
    tz_offset = min(max(tz_offset, -900), 900)
    return tz_offset, (datetime.now(timezone.utc) - timedelta(minutes=tz_offset)).date()


def _srs_cards(language: str, settings: dict, tz_offset: int, user_id: str | None = None) -> list:
    """Lesson cards (chunks, missed exercises) + the learner's own persistent errors (3.1 slice 2)."""
    cards = [c for u in curriculum(language)
             for c in srs.unit_cards(u, practice.practice_for(language, u.id), settings, tz_offset)]
    # 3.8: aspect contrast drills (RU speakers) once the past-tense units were met.
    met = {u.id: min([d for d in (lesson_flow._local_day((settings.get(s) or {}).get(u.id, {}).get("at"), tz_offset)
                                  for s in srs.SOURCE_STEPS) if d], default=None) for u in curriculum(language)}
    cards += aspect_drills.cards(language, settings, met, settings.get("native_language"))
    cards += verb_frames.cards(language, met)   # 3.6: polysemous verbs through their frames
    cards += calques.cards(language, met, settings.get("calques"))  # 3.7: calques (by own speech) + pairs
    cards += near_synonyms.cards(language, met) # 3.10: near-synonym pairs with a feature grid
    cards += special_senses.cards(language, met)  # 3.11: everyday words with an administrative sense
    cards += pronunciation.listen_cards(language, settings)  # 6.1: minimal-pair listening
    cards += own_words.cards(language, settings)  # 3.5: words the learner asked about in the chat
    if user_id:
        cards += srs.error_cards(store.get_errors(user_id), language)
    return cards


def _srs_states(settings: dict, language: str) -> dict:
    return (settings.get("srs") or {}).get(language) or {}


def _reviews_today(settings: dict, language: str, today) -> int:
    return int(((settings.get("srs_log") or {}).get(language) or {}).get(today.isoformat(), 0))


def _learner_level(settings: dict, language: str):
    """Placement level for this language if there is one, else the profile level."""
    p = settings.get("placement") or {}
    if p.get("language") == language and p.get("level"):
        return p["level"]
    return settings.get("level") if settings.get("target_language") in (None, language) else None


@app.get("/api/srs/{user_id}")
def srs_queue(user_id: str, language: str = "es", tz_offset: int = 0, limit: int = srs.WARMUP_SIZE):
    """Review queue (roadmap C.3 slice 5 / 3.1): due cards from the learner's lessons. `limit` is
    the warm-up size; the learner can ask for more (no cap, Roman 2026-12-01)."""
    tz_offset, today = _local_today(tz_offset)
    settings = store.get_settings(user_id) or {}
    cards, states = _srs_cards(language, settings, tz_offset, user_id), _srs_states(settings, language)
    q = srs.queue(cards, states, today)
    return {"language": language, **srs.summary(cards, states, today, _reviews_today(settings, language, today)),
            "cards": [srs.public(srs.staged(c, states.get(c["id"]), _meaning_ok(settings, user_id)))
                      for c in q[:max(1, min(limit, 50))]]}


def _meaning_ok(settings: dict, user_id) -> bool:
    """3.11: the meaning-recall step needs a model to judge a free translation; without one (or past the
    daily limit) the card shows the first-letters step instead, so it never gets stuck."""
    return llm.is_configured() and _model_quota(settings, user_id)["allowed"]


def _srs_card(user_id: str, req: SrsReviewRequest):
    tz_offset, today = _local_today(req.tz_offset)
    settings = store.get_settings(user_id) or {}
    card = next((c for c in _srs_cards(req.language, settings, tz_offset, user_id) if c["id"] == req.card_id), None)
    if card is None:
        raise HTTPException(status_code=404, detail="Card not in the learner's deck")
    return settings, card, today, tz_offset


def _grade_review(settings: dict, card: dict, response, mode: str, day, language: str,
                  user_id: str | None = None, offline: bool = False) -> dict:
    """Strict check of one answer on the learner's local `day` (online: today; offline sync: the day it
    was given). Sets the next due day and counts the review toward that day's goal; an «unverified»
    answer (no model to judge a different version) is not graded."""
    mode = mode if mode in ("typed", "spoken") else "typed"
    states = settings.setdefault("srs", {}).setdefault(language, {})
    card = srs.staged(srs.with_state(card, states.get(card["id"])), states.get(card["id"]),
                      not offline and _meaning_ok(settings, user_id or settings.get("user_id")))  # 3.11 recall ladder
    # offline the pack shows the first-letters step instead of meaning recall, so the sync grades it the same way
    res = srs.check(card, response, mode, _learner_level(settings, language))
    if srs.needs_judge(card, res):
        # The stored correction is one right version, not the only one (Roman 2026-12-15, option b).
        verdict = None
        if _model_quota(settings, user_id or settings.get("user_id"))["allowed"]:  # C.8 (f) + L.3
            meaning = card.get("stage") == "meaning"   # 3.11: meaning recall (Roman 2026-12-24)
            if meaning:
                verdict = llm.judge_meaning(phrase=card["phrase"], meaning=card["answer"], response=res["response"],
                                            target_language=settings.get("target_language") or language)
            else:
                verdict = llm.judge_alternative(
                    wrong=card["prompt"], corrected=card["answer"], response=res["response"], category=card["category"],
                    explanation=card.get("explain_ru", ""), target_language=settings.get("target_language") or language)
            _record_usage(user_id or settings.get("user_id"))
            if verdict is not None:
                fair_use.record(settings)
        meaning = card.get("stage") == "meaning"
        res = srs.judged(res, verdict, meaning=meaning)
        if res["result"] == "alternative" and not meaning:
            st = states.setdefault(card["id"], {})
            st["accepted"] = list(dict.fromkeys((st.get("accepted") or []) + [res["response"]]))[-5:]
    if res["grade"] is not None:
        stage = card.get("stage")
        states[card["id"]] = srs.advance(srs.schedule(states.get(card["id"]), res["grade"], day,
                                                 heavy=srs.is_heavy(card)), stage, res["grade"])
        note = srs.stage_note(stage, states[card["id"]].get("stage"))
        if note:
            res["stage_next_ru"] = note
        log = settings.setdefault("srs_log", {}).setdefault(language, {})
        log[day.isoformat()] = int(log.get(day.isoformat(), 0)) + 1
    return res


@app.post("/api/srs/{user_id}/review")
def srs_review(user_id: str, req: SrsReviewRequest):
    """Strict check of the typed / spoken answer; the server sets the grade (Roman 2026-12-02)
    → next due day in settings["srs"][language]; the review counts toward today's goal."""
    settings, card, today, tz_offset = _srs_card(user_id, req)
    res = _grade_review(settings, card, req.response, req.mode, today, req.language, user_id)
    settings.setdefault("user_id", user_id)
    store.save_settings(user_id, settings)
    states = _srs_states(settings, req.language)
    cards = _srs_cards(req.language, settings, tz_offset, user_id)
    return {"card_id": card["id"], **res, "state": states.get(card["id"]),
            **srs.summary(cards, states, today, _reviews_today(settings, req.language, today))}


@app.get("/api/srs/{user_id}/offline-pack")
def srs_offline_pack(user_id: str, language: str = "es", tz_offset: int = 0):
    """Cards for a warm-up without internet (roadmap C.8 slice e): due today or in the next days,
    with the answer that the page shows only after the attempt. Grading stays on the server (sync)."""
    tz_offset, today = _local_today(tz_offset)
    settings = store.get_settings(user_id) or {}
    cards, states = _srs_cards(language, settings, tz_offset, user_id), _srs_states(settings, language)
    return {"language": language, "user_id": user_id, "made": today.isoformat(),
            "cards": srs.offline_pack(cards, states, today)}


@app.post("/api/srs/{user_id}/sync")
def srs_sync(user_id: str, req: SrsSyncRequest):
    """Answers queued offline, graded in the order given with the same strict check, each on its own
    local day. Status per answer: graded | unverified | duplicate (already synced) | not_due (reviewed
    meanwhile, e.g. on another device) | missing (card left the deck) | too_old (bad day / > 14 days)."""
    tz_offset, today = _local_today(req.tz_offset)
    settings = store.get_settings(user_id) or {}
    cards = {c["id"]: c for c in _srs_cards(req.language, settings, tz_offset, user_id)}
    synced = settings.setdefault("srs_synced", {}).setdefault(req.language, [])
    seen, results = set(synced), []
    for rv in req.reviews:
        out = {"id": rv.id, "card_id": rv.card_id}
        day = srs.sync_day(rv.day, today)
        card = cards.get(rv.card_id)
        state = _srs_states(settings, req.language).get(rv.card_id)
        if rv.id in seen:
            out["status"] = "duplicate"
        elif day is None:
            out["status"] = "too_old"
        elif card is None or (state or {}).get("suspended"):
            out["status"] = "missing"
        elif srs.due_day(card, state) > day:
            out["status"] = "not_due"
        else:
            res = _grade_review(settings, card, rv.response, rv.mode, day, req.language, user_id, offline=True)
            out.update({k: res.get(k) for k in ("result", "grade", "answer", "response", "note_ru", "diff")})
            out["status"] = "unverified" if res["grade"] is None else "graded"
        seen.add(rv.id)
        synced.append(rv.id)
        results.append(out)
    settings["srs_synced"][req.language] = synced[-srs.SYNC_KEEP_IDS:]
    settings.setdefault("user_id", user_id)
    store.save_settings(user_id, settings)
    states = _srs_states(settings, req.language)
    return {"language": req.language, "results": results,
            "graded": sum(r["status"] == "graded" for r in results),
            "right": sum(r.get("grade") in ("good", "hard") for r in results),
            **srs.summary(list(cards.values()), states, today, _reviews_today(settings, req.language, today))}


@app.post("/api/srs/{user_id}/own-word")
def srs_own_word(user_id: str, req: OwnWordRequest):
    """3.5 slice 2: «В повторение» under a «¿Cómo se dice…?» answer → a `word` card, first due tomorrow."""
    tz_offset, today = _local_today(req.tz_offset)
    entry = own_words.to_entry(repertoire.normalize_say(req.say, {"kind": req.say.get("kind")}), today)
    if entry is None:
        raise HTTPException(status_code=400, detail="This answer cannot become a card (empty or a whole sentence)")
    settings = store.get_settings(user_id) or {}
    words = settings.setdefault("own_words", {}).setdefault(req.language, {})
    status = own_words.add(words, entry)
    if status == "full":
        raise HTTPException(status_code=409, detail=f"Own word list is full ({own_words.MAX_WORDS})")
    cid = own_words.entry_id(entry)
    states = _srs_states(settings, req.language)
    if status == "exists" and (states.get(cid) or {}).get("suspended"):
        states[cid] = {k: v for k, v in states[cid].items() if k != "suspended"}   # added again → back in the deck
        status = "restored"
    if status != "exists":
        settings.setdefault("user_id", user_id)
        store.save_settings(user_id, settings)
    card = own_words.card(cid, words[cid])
    return {"card_id": cid, "status": status, "due": srs.due_day(card, states.get(cid)).isoformat(),
            "own_words": len(words)}


@app.post("/api/srs/{user_id}/suspend")
def srs_suspend(user_id: str, req: SrsReviewRequest):
    """«Это не ошибка»: remove a card made from the learner's own error (the correction came from an
    LLM and can be wrong). Only `error` cards and the learner's own words (3.5: «Убрать карточку»);
    the state keeps `suspended`, nothing is deleted."""
    settings, card, today, tz_offset = _srs_card(user_id, req)
    if card["kind"] not in ("error", "word"):
        raise HTTPException(status_code=400, detail="Only cards from the learner's own errors can be removed")
    states = settings.setdefault("srs", {}).setdefault(req.language, {})
    states[card["id"]] = {**(states.get(card["id"]) or {}), "suspended": today.isoformat()}
    settings.setdefault("user_id", user_id)
    store.save_settings(user_id, settings)
    cards = _srs_cards(req.language, settings, tz_offset, user_id)
    return {"card_id": card["id"], "suspended": True,
            **srs.summary(cards, states, today, _reviews_today(settings, req.language, today))}


@app.post("/api/pronunciation/vowel")
async def pronunciation_vowel(request: Request, vowel: str, voice: str = "low"):
    """6.2 slice 1: a recorded Spanish vowel (WAV body) → F1 / F2 vs native norms + one tip.
    Analysed in memory and discarded (privacy, 5.5): nothing is stored, no user id needed."""
    if vowel not in acoustics.VOWELS or voice not in acoustics.NORMS:
        raise HTTPException(status_code=400, detail="vowel must be a/e/i/o/u, voice low/high")
    if not acoustics.available():
        raise HTTPException(status_code=503, detail="Voice analysis is not installed on this server")
    body = await request.body()
    if len(body) > acoustics.MAX_BYTES:
        raise HTTPException(status_code=413, detail="Recording too long")
    if not body.startswith(b"RIFF"):
        raise HTTPException(status_code=400, detail="Send a WAV recording")
    try:
        return acoustics.analyse(body, vowel, voice)
    except Exception as e:   # a damaged file: Praat cannot read it
        raise HTTPException(status_code=400, detail="Could not read the recording") from e


def _placement_bank(language: str):
    b = placement_test.bank(language)
    if b is None:
        raise HTTPException(status_code=404, detail="No placement test for this language")
    return b


@app.post("/api/placement/{language}/next")
def placement_next(language: str, req: PlacementRequest):
    """Placement (roadmap C.2): next receptive item, or the settled level + production prompts.
    Stateless: the client sends all answers so far; the answer key stays on the server."""
    b = _placement_bank(language)
    answers = [a.model_dump() for a in req.answers]
    settings = store.get_settings(req.user_id) or {}
    start = settings.get("level")
    seen = placement_test.seen_units(settings.get("placement"))
    res = placement_test.step(b, answers, start_level=start, seen_units=seen)
    if res["done"]:
        res["production_prompts"] = placement_test.diagnose(
            b, answers, list(curriculum(language)), start_level=start,
            seen_units=seen)["production_prompts"]
    return res


@app.post("/api/placement/{language}/finish")
def placement_finish(language: str, req: PlacementRequest):
    """Level, gaps and starting unit; stored under settings["placement"] (additive).
    The profile level changes only when the learner asks for it (`apply_level`)."""
    b = _placement_bank(language)
    answers = [a.model_dump() for a in req.answers]
    settings = store.get_settings(req.user_id) or {"user_id": req.user_id, "target_language": language}
    try:
        result = placement_test.diagnose(b, answers, list(curriculum(language)),
                                         start_level=settings.get("level"),
                                         seen_units=placement_test.seen_units(settings.get("placement")))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    rec = placement_test.record(result, answers, [p.model_dump() for p in req.production],
                                profile_level=settings.get("level"))
    settings["placement"] = rec
    if req.apply_level:
        settings["level"] = result["level"]
    store.save_settings(req.user_id, settings)
    return {**result, "applied_level": req.apply_level, "taken_at": rec["taken_at"]}


@app.get("/api/placement/{user_id}")
def placement_get(user_id: str):
    return {"placement": (store.get_settings(user_id) or {}).get("placement")}


@app.get("/api/test-llm")
def test_llm():
    """Универсальный тест текущего LLM-провайдера."""
    try:
        result = llm._call_gemini(
            "You are a test. Return JSON.",
            '{"message": "Hello"}'
        )
        return {"ok": True, "provider": llm.provider_name, "result": result}
    except Exception as e:
        return {"ok": False, "provider": llm.provider_name, "error": str(e)}


# Старое имя — оставлено для обратной совместимости.
@app.get("/api/test-gemini")
def test_gemini():
    return test_llm()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)