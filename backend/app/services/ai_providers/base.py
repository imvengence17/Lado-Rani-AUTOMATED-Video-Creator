"""Base AI provider abstraction, task routing types, and retry logic."""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Optional, TypeVar

T = TypeVar("T")


class AIProviderError(Exception):
    def __init__(self, provider: str, message: str, retryable: bool = False) -> None:
        super().__init__(f"[{provider}] {message}")
        self.provider = provider
        self.retryable = retryable


@dataclass
class ProviderResponse:
    provider: str
    model: str
    content: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: float = 0.0


class ProviderAdapter(ABC):
    name: str

    @abstractmethod
    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        raise NotImplementedError

    @abstractmethod
    def test_connection(self) -> tuple[bool, str]:
        raise NotImplementedError


def with_retries(fn: Callable[[], T], max_attempts: int = 2, base_delay: float = 0.5) -> T:
    last_exc: Optional[Exception] = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except AIProviderError as exc:
            last_exc = exc
            if not exc.retryable or attempt == max_attempts - 1:
                raise
            time.sleep(base_delay * (2**attempt))
        except Exception as exc:
            last_exc = exc
            if attempt == max_attempts - 1:
                raise
            time.sleep(base_delay * (2**attempt))
    assert last_exc is not None
    raise last_exc
