"""
OpenAI-compatible provider (roadmap 5.8): one class for every free API tier that speaks the
OpenAI chat-completions format (Groq, Cloudflare Workers AI, OpenRouter, OVHcloud…).

Several named endpoints, each from its own env vars (keys only in the local `.env` / Render
Environment, never in the repo):

    OPENAI_COMPAT_<NAME>_BASE_URL   e.g. https://api.groq.com/openai/v1
    OPENAI_COMPAT_<NAME>_API_KEY    (may be empty for anonymous endpoints)
    OPENAI_COMPAT_<NAME>_MODEL      e.g. llama-3.3-70b-versatile
    OPENAI_COMPAT_<NAME>_JSON       json_object (default) | none  — response_format sent or not
    OPENAI_COMPAT_<NAME>_TIMEOUT    seconds, default 60

In the app: ``LLM_PROVIDER=compat:groq,compat:cloudflare,gemini`` (a comma list = the fallback
chain). In the eval: ``python -m eval.run --provider compat:groq``.
"""
from __future__ import annotations

import json
import os
import re
from typing import Any, Dict, List

import httpx

from .base import LLMProvider, report_usage

_PREFIX = "OPENAI_COMPAT_"
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.I)


def configured_endpoints() -> List[str]:
    """Endpoint names (lower case) that have a base URL and a model in the environment."""
    names = []
    for key in sorted(os.environ):
        if key.startswith(_PREFIX) and key.endswith("_BASE_URL") and os.environ[key].strip():
            name = key[len(_PREFIX):-len("_BASE_URL")]
            if os.getenv(f"{_PREFIX}{name}_MODEL", "").strip():
                names.append(name.lower())
    return names


def parse_json_content(text: str) -> Dict[str, Any]:
    """Model text → dict. Accepts ```json fences and prose around one JSON object."""
    text = _FENCE.sub("", (text or "").strip())
    try:
        value = json.loads(text)
    except ValueError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise RuntimeError(f"no JSON object in the reply: {text[:200]!r}")
        value = json.loads(text[start:end + 1])
    if not isinstance(value, dict):
        raise RuntimeError("the reply is JSON but not an object")
    return value


class OpenAICompatProvider(LLMProvider):
    def __init__(self, endpoint: str, model: str | None = None, client: httpx.Client | None = None) -> None:
        self.endpoint = endpoint.strip().lower()
        env = _PREFIX + self.endpoint.upper().replace("-", "_")
        self.name = f"compat:{self.endpoint}"
        self.base_url = os.getenv(env + "_BASE_URL", "").strip().rstrip("/")
        self.api_key = os.getenv(env + "_API_KEY", "").strip()
        self.model_name = (model or os.getenv(env + "_MODEL", "")).strip()
        self.json_mode = os.getenv(env + "_JSON", "json_object").strip().lower()
        self.timeout = float(os.getenv(env + "_TIMEOUT", "60") or 60)
        self._client = client

    def is_configured(self) -> bool:
        return bool(self.base_url and self.model_name)

    def _payload(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        body: Dict[str, Any] = {
            "model": self.model_name,
            "messages": [{"role": "system", "content": system_prompt + "\nAnswer with one JSON object only."},
                         {"role": "user", "content": user_prompt}],
            "temperature": 0.7,
        }
        if self.json_mode == "json_object":
            body["response_format"] = {"type": "json_object"}
        return body

    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        if not self.is_configured():
            raise RuntimeError(f"{self.name} is not configured")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        client = self._client or httpx.Client(timeout=self.timeout)
        try:
            resp = client.post(f"{self.base_url}/chat/completions", headers=headers,
                               json=self._payload(system_prompt, user_prompt))
        except httpx.HTTPError as e:
            raise RuntimeError(f"{self.name} request failed: {type(e).__name__}: {e}") from e
        finally:
            if self._client is None:
                client.close()
        if resp.status_code >= 400:
            # Keep the status and the provider's message: LLMService reads "429" / "per day"
            # (quota pause) and "retry in …" from it. Retry-After is added in the same form.
            retry = resp.headers.get("retry-after")
            hint = f" retry in {retry}s" if retry and retry.replace(".", "", 1).isdigit() else ""
            raise RuntimeError(f"{self.name} HTTP {resp.status_code}:{hint} {resp.text[:500]}")
        try:
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as e:
            raise RuntimeError(f"{self.name}: unexpected response shape: {resp.text[:300]}") from e
        result = parse_json_content(content)
        usage = data.get("usage") if isinstance(data, dict) else None
        if isinstance(usage, dict):
            report_usage(usage.get("prompt_tokens"), usage.get("completion_tokens"))
        return result
