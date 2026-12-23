"""Roadmap C.8 (d), part 2: service worker (offline app shell) + cold-start / offline / install banner.
Static checks of static/sw.js and static/index.html plus the served headers; the browser behaviour is
checked with Playwright by the agent."""
import re
from pathlib import Path

from core.persona import scan
from tests.test_auth import _client, app_client  # noqa: F401  (fixture)

ROOT = Path(__file__).resolve().parent.parent
SW = (ROOT / "static" / "sw.js").read_text(encoding="utf-8")
HTML = (ROOT / "static" / "index.html").read_text(encoding="utf-8")


def _shell_list():
    m = re.search(r"const SHELL = \[(.*?)\];", SW, re.S)
    assert m
    return re.findall(r"'([^']+)'", m.group(1))


def test_service_worker_served_from_root_without_login(app_client):  # noqa: F811
    c = _client(app_client)  # login is on and there is no session
    r = c.get("/sw.js")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("application/javascript")
    assert r.headers["service-worker-allowed"] == "/"
    assert "no-cache" in r.headers["cache-control"]
    page = c.get("/")
    assert page.status_code == 200 and "no-cache" in page.headers["cache-control"]


def test_shell_files_exist_and_hold_no_user_data(app_client):  # noqa: F811
    shell = _shell_list()
    assert shell[0] == "/" and "/static/manifest.webmanifest" in shell and "/static/yuji-lingmate.png" in shell
    c = _client(app_client)
    for path in shell:
        assert c.get(path).status_code == 200, path  # cache.addAll fails if any file is missing
        assert not path.startswith("/api/")


def test_api_and_non_get_never_cached():
    assert "request.method !== 'GET') return;" in SW
    assert "url.pathname.startsWith('/api/')" in SW and "'/healthz'" in SW
    assert "url.origin !== self.location.origin" in SW
    # only listed shell paths are answered from cache (no catch-all for navigations like /docs)
    assert "return SHELL.includes(url.pathname);" in SW


def test_stale_while_revalidate_and_old_caches_dropped():
    assert "const cached = await cache.match(key);" in SW and "return cached;" in SW
    assert "cache.put(key, response.clone())" in SW and "response.ok" in SW
    assert "k.startsWith('lingmate-') && k !== CACHE" in SW and "clients.claim()" in SW
    assert "postMessage({ type: 'shell-updated' })" in SW


def test_page_registers_worker_and_shows_banners():
    assert "navigator.serviceWorker.register('/sw.js')" in HTML and "window.isSecureContext" in HTML
    assert "e.data.type === 'shell-updated'" in HTML
    assert 'id="netBanner"' in HTML and "#netBanner { order: 0; }" in HTML
    assert ":not(#authCard):not(#netBanner)" in HTML  # visible on the login screen too
    load = HTML.split("window.addEventListener('load', async () => {", 1)[1]
    assert "setTimeout(() => showNetBanner(" in load.split("checkAuth()", 1)[0]  # cold-start banner
    assert "hideNetBanner('wake')" in load and "NET.bootFailed = true" in load
    assert "if (NET.bootFailed && !(REVIEW && REVIEW.offline)) window.location.reload();" in HTML


def test_install_hint_once_after_onboarding_and_storage_safe():
    body = HTML.split("function maybeInstallHint() {", 1)[1].split("\n}\n", 1)[0]
    assert "isStandalone()" in body and "storageGet('lm_install_hint') === 'done'" in body
    assert "classList.contains('onboarded')" in body
    assert "beforeinstallprompt" in HTML and "e.preventDefault()" in HTML
    assert "try { return localStorage.getItem(key); } catch (e) { return null; }" in HTML


def test_banner_texts_are_russian_and_in_yujis_tone():
    m = re.search(r"const NET_TEXT = \{(.*?)\n\};", HTML, re.S)
    texts = re.findall(r":\s*'([^']+)'", m.group(1))
    assert len(texts) == 5
    assert all(re.search(r"[а-яё]", t, re.I) for t in texts)
    assert scan(texts) == []
