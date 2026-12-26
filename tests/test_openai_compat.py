"""Roadmap 5.8: OpenAI-compatible provider (Groq, Cloudflare Workers AI, …). No network: httpx MockTransport."""
import json

import httpx
import pytest

from core.llm import factory
from core.llm.openai_compat_provider import OpenAICompatProvider, configured_endpoints, parse_json_content
from core.llm_service import LLMService, quota_pause_s

REPLY = {"reply": "¡Ah, la cola! ¿Mucha gente?", "correction": {
    "original": "No estoy en la línea.", "corrected": "No estoy en la cola.", "error_category": "lexical",
    "cf_type": "recast", "is_transfer": True, "transfer_source": "en", "explanation": "Очередь — la cola."},
    "vocab": ["la cola"]}


@pytest.fixture
def groq_env(monkeypatch):
    for k in list(__import__("os").environ):
        if k.startswith("OPENAI_COMPAT_"):
            monkeypatch.delenv(k)
    monkeypatch.setenv("OPENAI_COMPAT_GROQ_BASE_URL", "https://api.groq.com/openai/v1/")
    monkeypatch.setenv("OPENAI_COMPAT_GROQ_API_KEY", "gsk_test")
    monkeypatch.setenv("OPENAI_COMPAT_GROQ_MODEL", "llama-3.3-70b-versatile")


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_request_shape_and_reply(groq_env):
    seen = {}

    def handler(request):
        seen["url"], seen["auth"] = str(request.url), request.headers.get("authorization")
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(REPLY)}}]})

    p = OpenAICompatProvider("groq", client=_client(handler))
    assert p.is_configured() and p.name == "compat:groq" and p.model_name == "llama-3.3-70b-versatile"
    assert p.generate_json("You are Yuji.", '{"message": "No estoy en la línea."}') == REPLY
    assert seen["url"] == "https://api.groq.com/openai/v1/chat/completions" and seen["auth"] == "Bearer gsk_test"
    body = seen["body"]
    assert body["model"] == "llama-3.3-70b-versatile" and body["response_format"] == {"type": "json_object"}
    assert [m["role"] for m in body["messages"]] == ["system", "user"]


def test_json_mode_off_and_anonymous(monkeypatch, groq_env):
    monkeypatch.setenv("OPENAI_COMPAT_GROQ_JSON", "none")
    monkeypatch.setenv("OPENAI_COMPAT_GROQ_API_KEY", "")
    seen = {}

    def handler(request):
        seen["body"], seen["auth"] = json.loads(request.content), request.headers.get("authorization")
        return httpx.Response(200, json={"choices": [{"message": {"content": "```json\n{\"reply\": \"Vale\"}\n```"}}]})

    assert OpenAICompatProvider("groq", client=_client(handler)).generate_json("s", "u") == {"reply": "Vale"}
    assert "response_format" not in seen["body"] and seen["auth"] is None


def test_parse_json_content():
    assert parse_json_content('Claro: {"reply": "Hola"} ¡suerte!') == {"reply": "Hola"}
    with pytest.raises(RuntimeError):
        parse_json_content("no json here")
    with pytest.raises(RuntimeError):
        parse_json_content("[1, 2]")


def test_daily_limit_error_pauses_the_endpoint(groq_env):
    msg = ("Rate limit reached for model `llama-3.3-70b-versatile` on requests per day (RPD): "
           "Limit 1000, Used 1000. Please try again in 7m12s.")

    def handler(request):
        return httpx.Response(429, json={"error": {"message": msg}}, headers={"retry-after": "432"})

    p = OpenAICompatProvider("groq", client=_client(handler))
    with pytest.raises(RuntimeError) as err:
        p.generate_json("s", "u")
    assert "HTTP 429" in str(err.value) and quota_pause_s(err.value) is not None
    svc = LLMService(provider=p)
    svc.retry_delays = []
    out = svc.free_talk(settings={"target_language": "es", "native_language": "ru", "level": "A2"},
                        progress={"mistakes": [], "vocabulary": [], "completed_scenarios": []}, history=[],
                        message="No estoy en la línea.")
    assert out["source"] == "fallback" and "compat:groq" in svc.quota_exhausted


def test_service_normalises_the_correction(groq_env):
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": json.dumps(REPLY)}}]})

    svc = LLMService(provider=OpenAICompatProvider("groq", client=_client(handler)))
    out = svc.free_talk(settings={"target_language": "es", "native_language": "ru", "level": "A2"},
                        progress={"mistakes": [], "vocabulary": [], "completed_scenarios": []}, history=[],
                        message="No estoy en la línea.")
    assert out["source"] == "compat:groq" and out["model"] == "llama-3.3-70b-versatile"
    assert out["correction"]["corrected"] == "No estoy en la cola." and out["correction"]["diff"]


def test_configured_endpoints_and_chain(monkeypatch, groq_env):
    monkeypatch.setenv("OPENAI_COMPAT_CF_BASE_URL", "https://api.cloudflare.com/client/v4/accounts/x/ai/v1")
    monkeypatch.setenv("OPENAI_COMPAT_CF_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast")
    monkeypatch.setenv("OPENAI_COMPAT_HALF_BASE_URL", "https://x")   # no model → not listed
    assert configured_endpoints() == ["cf", "groq"]
    monkeypatch.setenv("LLM_PROVIDER", "compat:groq, compat:cf ,gemini")
    chain = factory.make_provider_chain()
    assert [p.name for p in chain] == ["compat:groq", "compat:cf", "gemini"]
    monkeypatch.setenv("LLM_PROVIDER", "compat:groq")
    assert [p.name for p in factory.make_provider_chain()] == ["compat:groq"]
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    assert [p.name for p in factory.make_provider_chain()] == ["gemini"]     # unchanged default


def test_eval_cli_lists_and_accepts_compat(groq_env, capsys):
    from eval import run
    assert run.main(["--list-compat"]) == 0
    assert "compat:groq" in capsys.readouterr().out
    p = run.make_provider("compat:groq", "openai/gpt-oss-120b")
    assert p.name == "compat:groq" and p.model_name == "openai/gpt-oss-120b"
    assert run.main(["--provider", "nonsense"]) == 2


# Groq free tier since Dec 2026: 10 RPM / 100 RPD per model (console.groq.com/docs/rate-limits).
GROQ_RPD_429 = ('compat:groq HTTP 429: {"error":{"message":"Rate limit reached for model '
                '`openai/gpt-oss-120b` in organization `org_x` service tier `on_demand` on '
                'requests per day (RPD): Limit 100, Used 100, Requested 1. Please try again '
                'in 14m24s. Need more tokens? Upgrade to Dev Tier today","type":"requests",'
                '"code":"rate_limit_exceeded"}}')
GROQ_RPM_429 = ('compat:groq HTTP 429: {"error":{"message":"Rate limit reached for model '
                '`openai/gpt-oss-120b` ... on requests per minute (RPM): Limit 10, Used 10, '
                'Requested 1. Please try again in 6s.","code":"rate_limit_exceeded"}}')


def test_groq_daily_limit_pauses_until_the_window_frees():
    # The body's "try again in 14m24s" sets the pause (not the 1 h default).
    assert quota_pause_s(RuntimeError(GROQ_RPD_429)) == 864.0


def test_groq_per_minute_limit_keeps_the_short_backoff():
    assert quota_pause_s(RuntimeError(GROQ_RPM_429)) is None
