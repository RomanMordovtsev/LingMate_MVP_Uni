"""Roadmap C.8 (a): login + per-user data. No network, temp DB per test."""
import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from core import auth
from core.storage import JsonStore, SqliteStore


@pytest.fixture
def app_client(monkeypatch):
    tmp = tempfile.mkdtemp()
    monkeypatch.setenv("LINGMATE_DB_PATH", os.path.join(tmp, "t.db"))
    monkeypatch.setenv("LINGMATE_AUTH", "1")
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "test-secret")
    monkeypatch.delenv("LINGMATE_SIGNUP_CODE", raising=False)
    import main
    from core.storage import make_store
    monkeypatch.setattr(main, "store", make_store())
    monkeypatch.setattr(main, "throttle", auth.LoginThrottle())
    return main


def _client(main):
    return TestClient(main.app)


# --- pure helpers ----------------------------------------------------------
def test_password_hash_roundtrip():
    h = auth.hash_password("correct horse")
    assert h.startswith("scrypt$") and "correct horse" not in h
    assert auth.verify_password("correct horse", h)
    assert not auth.verify_password("wrong horse", h)
    assert not auth.verify_password("x", "garbage")
    assert auth.hash_password("same") != auth.hash_password("same")  # salted


def test_token_signed_and_expires(monkeypatch):
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "k1")
    tok = auth.make_token("roman-demo", now=1000)
    assert auth.read_token(tok, now=1001) == "roman-demo"
    assert auth.read_token(tok, now=1000 + auth.SESSION_DAYS * 86400 + 1) is None
    uid, exp, sig = tok.split(".")
    forged = f"{auth._b64(b'someone-else')}.{exp}.{sig}"
    assert auth.read_token(forged, now=1001) is None
    monkeypatch.setenv("LINGMATE_SECRET_KEY", "k2")
    assert auth.read_token(tok, now=1001) is None
    assert auth.read_token(None) is None and auth.read_token("a.b") is None


def test_user_id_from_email_and_unique():
    assert auth.user_id_from_email("Roman.M@ehu.eus") == "roman-m"
    assert auth.user_id_from_email("José@x.es") == "jose"
    assert auth.user_id_from_email("___@x.es") == "user"
    assert auth.unique_user_id("ana", {"ana", "ana-2"}.__contains__) == "ana-3"


def test_throttle():
    t = auth.LoginThrottle()
    for i in range(auth.MAX_FAILURES):
        assert not t.locked("a", now=100 + i)
        t.fail("a", now=100 + i)
    assert t.locked("a", now=110)
    assert not t.locked("a", now=110 + auth.LOCK_SECONDS)


@pytest.mark.parametrize("make", ["sqlite", "json"])
def test_store_accounts(make, monkeypatch, tmp_path):
    if make == "sqlite":
        store = SqliteStore(tmp_path / "a.db")
    else:
        import core.storage as st
        monkeypatch.setattr(st, "ACCOUNTS_PATH", tmp_path / "accounts.json")
        store = JsonStore.__new__(JsonStore)
    assert store.count_accounts() == 0 and store.get_account("a@b.es") is None
    assert store.create_account("a@b.es", "ana", "h1")
    assert not store.create_account("a@b.es", "ana-2", "h2")     # same email
    assert not store.create_account("c@b.es", "ana", "h3")       # same user id
    assert store.get_account("a@b.es")["user_id"] == "ana"
    assert store.account_owns("ana") and not store.account_owns("bob")
    assert store.count_accounts() == 1


# --- API -------------------------------------------------------------------
def test_off_by_default(monkeypatch):
    monkeypatch.delenv("LINGMATE_AUTH", raising=False)
    import main
    c = _client(main)
    assert c.get("/api/auth/me").json() == {"auth_enabled": False, "user_id": None}
    assert c.get("/api/profile/anyone").status_code == 200


def test_api_needs_login(app_client):
    c = _client(app_client)
    assert c.get("/api/status").status_code == 200
    assert c.get("/").status_code == 200
    r = c.get("/api/profile/roman-demo")
    assert r.status_code == 401
    assert c.post("/api/chat", json={"user_id": "x", "message": "hola"}).status_code == 401
    me = c.get("/api/auth/me").json()
    assert me == {"auth_enabled": True, "user_id": None, "first_account": True, "signup_open": True,
                  "invite_required": False}


def test_first_signup_keeps_existing_data_then_login(app_client):
    main = app_client
    main.store.save_settings("roman-demo", {"user_id": "roman-demo", "target_language": "es"})
    c = _client(main)
    r = c.post("/api/auth/signup", json={"email": "Roman@Example.es", "password": "s3cret-pass",
                                         "user_id": "roman-demo"})
    assert r.status_code == 200 and r.json()["user_id"] == "roman-demo"
    assert c.get("/api/auth/me").json()["user_id"] == "roman-demo"
    assert c.get("/api/profile/roman-demo").status_code == 200
    # logout → locked again; login with the same email in another case works
    c.post("/api/auth/logout")
    c.cookies.clear()
    assert c.get("/api/profile/roman-demo").status_code == 401
    assert c.post("/api/auth/login", json={"email": "roman@example.es", "password": "nope-nope"}).status_code == 401
    r = c.post("/api/auth/login", json={"email": "roman@example.es", "password": "s3cret-pass"})
    assert r.status_code == 200 and r.json()["user_id"] == "roman-demo"
    assert c.get("/api/profile/roman-demo").status_code == 200


def test_cannot_touch_other_users_data(app_client):
    main = app_client
    main.store.save_settings("victim", {"user_id": "victim", "target_language": "es"})
    c = _client(main)
    assert c.post("/api/auth/signup", json={"email": "a@b.es", "password": "12345678"}).json()["user_id"] == "a"
    assert c.get("/api/profile/a").status_code == 200
    assert c.get("/api/profile/victim").status_code == 403                       # path
    assert c.get("/api/curriculum/es/units/x/input?user_id=victim").status_code == 403  # query
    r = c.post("/api/setup", json={"user_id": "victim", "target_language": "en"})   # body
    assert r.status_code == 403
    assert main.store.get_settings("victim")["target_language"] == "es"
    assert c.post("/api/setup", json={"user_id": "a", "target_language": "es"}).status_code == 200


def test_second_signup_needs_code(app_client, monkeypatch):
    c = _client(app_client)
    assert c.post("/api/auth/signup", json={"email": "owner@b.es", "password": "12345678"}).status_code == 200
    other = _client(app_client)
    assert other.get("/api/auth/me").json()["signup_open"] is False
    r = other.post("/api/auth/signup", json={"email": "x@b.es", "password": "12345678"})
    assert r.status_code == 403
    monkeypatch.setenv("LINGMATE_SIGNUP_CODE", "lams-2026")
    assert other.post("/api/auth/signup", json={"email": "x@b.es", "password": "12345678",
                                                "signup_code": "wrong"}).status_code == 403
    r = other.post("/api/auth/signup", json={"email": "x@b.es", "password": "12345678",
                                             "signup_code": "lams-2026", "user_id": "owner"})
    assert r.status_code == 200 and r.json()["user_id"] == "x"   # only the first account may claim an id
    assert other.post("/api/auth/signup", json={"email": "x@b.es", "password": "12345678",
                                                "signup_code": "lams-2026"}).status_code == 409


def test_signup_validation_and_throttle(app_client):
    c = _client(app_client)
    assert c.post("/api/auth/signup", json={"email": "not-an-email", "password": "12345678"}).status_code == 400
    assert c.post("/api/auth/signup", json={"email": "a@b.es", "password": "short"}).status_code == 400
    c.post("/api/auth/signup", json={"email": "a@b.es", "password": "12345678"})
    c.cookies.clear()
    for _ in range(auth.MAX_FAILURES):
        assert c.post("/api/auth/login", json={"email": "a@b.es", "password": "wrong-one"}).status_code == 401
    r = c.post("/api/auth/login", json={"email": "a@b.es", "password": "12345678"})
    assert r.status_code == 429


def test_session_cookie_flags(app_client):
    c = _client(app_client)
    r = c.post("/api/auth/signup", json={"email": "a@b.es", "password": "12345678"})
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" not in cookie
    r = c.post("/api/auth/login", json={"email": "a@b.es", "password": "12345678"},
               headers={"x-forwarded-proto": "https"})
    assert "secure" in r.headers["set-cookie"].lower()
