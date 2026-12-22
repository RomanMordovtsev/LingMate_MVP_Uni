"""Roadmap C.8 (d), part 1: phone layout from docs/feedback/2026-12-20 §1–4 + installable web app basics.
Static checks of static/index.html and the manifest (the visual check is done with Playwright by the agent)."""
import json
import re
from pathlib import Path

from tests.test_auth import _client, app_client  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def _phone_css():
    m = re.search(r"@media \(max-width: 720px\) \{(.*?)\n    \}\n", HTML, re.S)
    assert m, "phone media query missing"
    return m.group(1)


def test_phone_order_puts_today_and_lessons_before_dashboard():
    css = _phone_css()
    order = {sel: int(n) for sel, n in re.findall(r"(#?\.?[\w-]+) \{ order: (\d+)", css)}
    assert order[".hero"] < order["#programCard"] < order[".main-grid"] < order[".dashboard-grid"]
    assert order["#programCard"] < order["#placementCard"] and order["#programCard"] < order["#errorsCard"]
    # big Yuji picture and promo text go away; a small avatar stays (Yuji is the mascot)
    assert ".avatar-box" in css and "display: none" in css and ".hero-avatar { display: block; }" in css
    assert "#modeGrid { display: none; }" in css


def test_settings_fold_on_phone_and_promo_cards_hidden_after_onboarding():
    assert '<details id="settingsBox" open>' in HTML and "Настройки" in HTML
    assert "settingsBox').open = !PHONE.matches" in HTML
    assert "body.onboarded #modeGrid { display: none; }" in HTML
    assert "classList.toggle('onboarded'" in HTML and "classList.add('onboarded')" in HTML


def test_lesson_chat_hidden_until_a_lesson_starts():
    assert '<div id="lessonChat" style="display:none;">' in HTML and 'id="lessonHint"' in HTML
    for fn in ("async function startLesson()", "async function startUnitRoleplay("):
        body = HTML.split(fn, 1)[1].split("\n}\n", 1)[0]
        assert "showLessonChat();" in body, fn


def test_one_column_and_no_wrapping_buttons_on_phone():
    css = _phone_css()
    assert ".row { grid-template-columns: 1fr; }" in css
    assert ".row button { white-space: nowrap;" in css
    assert "env(safe-area-inset-bottom)" in css
    assert "viewport-fit=cover" in HTML


def test_ui_labels_are_russian():
    assert "Vocab:" not in HTML and "'\\nСлова: '" in HTML


def test_manifest_and_icons(app_client):  # noqa: F811
    man = json.loads((ROOT / "static" / "manifest.webmanifest").read_text(encoding="utf-8"))
    assert man["display"] == "standalone" and man["start_url"] == "/"
    sizes = {i["sizes"] for i in man["icons"]}
    assert {"192x192", "512x512"} <= sizes
    for icon in man["icons"]:
        assert (ROOT / icon["src"].lstrip("/")).is_file()
    assert '<link rel="manifest" href="/static/manifest.webmanifest" />' in HTML
    assert (ROOT / "static" / "icons" / "yuji-180.png").is_file()
    assert (ROOT / "static" / "yuji-lingmate.png").is_file()  # the mascot art stays
    # served without a session even when login is on (the phone fetches it before login)
    c = _client(app_client)
    assert c.get("/static/manifest.webmanifest").status_code == 200
    assert c.get("/static/icons/yuji-192.png").status_code == 200


def test_unit_list_folds_on_phone_only():
    css = _phone_css()
    assert "#programCard:not(.list-open) #programList { display: none; }" in css
    assert "#programToggle { display: none;" in HTML.split("@media (max-width: 720px)")[0]
    assert "function toggleProgramList()" in HTML
