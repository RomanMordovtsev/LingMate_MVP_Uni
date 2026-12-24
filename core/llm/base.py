"""
Абстрактный интерфейс LLM-провайдера.

Каждый провайдер (Gemini, Ollama, OpenAI...) реализует этот интерфейс.
Это позволяет LingMate работать как с облачными API, так и с локально
развёрнутыми моделями, не завися от квот конкретного сервиса.
"""

import threading
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

# Token counts of the last call in this thread (roadmap L.1). Providers and the service are shared
# by FastAPI's threadpool, so the count is kept per thread, not on the provider object.
_usage = threading.local()


def report_usage(tokens_in: Any, tokens_out: Any) -> None:
    """Called by a provider after a successful request with the API's own token counts."""
    try:
        _usage.last = {"in": max(0, int(tokens_in or 0)), "out": max(0, int(tokens_out or 0))}
    except (TypeError, ValueError):
        _usage.last = None


def pop_usage() -> Optional[Dict[str, int]]:
    """The counts reported since the last pop in this thread, or None (the API gave none)."""
    last = getattr(_usage, "last", None)
    _usage.last = None
    return last


class LLMProvider(ABC):
    """
    Базовый класс для любого LLM-провайдера.

    Контракт минимальный: уметь сгенерировать JSON-ответ по system + user
    промптам и сообщить, готов ли провайдер к работе.
    """

    name: str = "base"

    @abstractmethod
    def is_configured(self) -> bool:
        """
        Готов ли провайдер обрабатывать запросы (есть ключ, доступен сервер).
        Если False — LLMService переключается на rule-based fallback.
        """
        ...

    @abstractmethod
    def generate_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """
        Сгенерировать ответ в JSON-формате.

        Returns:
            dict — распарсенный JSON-ответ модели.

        Raises:
            RuntimeError — при сетевых ошибках, невалидном JSON,
            недоступности модели и т.п. LLMService ловит исключение
            и переключается на fallback.
        """
        ...
