"""Concrete AI provider adapters for OpenAI, Anthropic, Gemini, OpenRouter, Ollama, and Local Test Mode."""

import json
import time
from typing import Any, Optional

import httpx

from app.services.ai_providers.base import AIProviderError, ProviderAdapter, ProviderResponse


class OpenAICompatibleAdapter(ProviderAdapter):
    def __init__(self, name: str, api_key: str, base_url: str, default_model: str) -> None:
        self.name = name
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        if not self.api_key and self.name != "ollama":
            raise AIProviderError(self.name, "API key is not configured.", retryable=False)

        target_model = model or self.default_model
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        t0 = time.perf_counter()
        try:
            resp = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={"model": target_model, "messages": messages, "temperature": 0.2},
                timeout=60.0,
            )
        except httpx.HTTPError as exc:
            raise AIProviderError(self.name, f"Network error: {exc}", retryable=True) from exc

        latency_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code == 429 or resp.status_code >= 500:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}: {resp.text[:200]}", retryable=True)
        if resp.status_code >= 400:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}: {resp.text[:200]}", retryable=False)

        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        usage = data.get("usage", {})
        return ProviderResponse(
            provider=self.name,
            model=target_model,
            content=content,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
            latency_ms=round(latency_ms, 2),
        )

    def test_connection(self) -> tuple[bool, str]:
        if not self.api_key and self.name != "ollama":
            return False, "Missing API key."
        try:
            resp = httpx.get(
                f"{self.base_url}/models",
                headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else {},
                timeout=10.0,
            )
            if resp.status_code < 400:
                return True, f"Connected ({resp.status_code})"
            return False, f"HTTP {resp.status_code}: {resp.text[:150]}"
        except Exception as exc:
            return False, str(exc)


class AnthropicAdapter(ProviderAdapter):
    name = "anthropic"

    def __init__(self, api_key: str, default_model: str = "claude-3-7-sonnet-latest") -> None:
        self.api_key = api_key
        self.default_model = default_model

    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        if not self.api_key:
            raise AIProviderError(self.name, "API key is not configured.", retryable=False)
        target_model = model or self.default_model
        t0 = time.perf_counter()
        try:
            resp = httpx.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": target_model,
                    "max_tokens": 2048,
                    "system": system_prompt or "You are an expert video editing planner.",
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=60.0,
            )
        except httpx.HTTPError as exc:
            raise AIProviderError(self.name, f"Network error: {exc}", retryable=True) from exc

        latency_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code in (429, 529) or resp.status_code >= 500:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}", retryable=True)
        if resp.status_code >= 400:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}: {resp.text[:200]}", retryable=False)

        data = resp.json()
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
        usage = data.get("usage", {})
        return ProviderResponse(
            provider=self.name,
            model=target_model,
            content=text,
            prompt_tokens=int(usage.get("input_tokens", 0)),
            completion_tokens=int(usage.get("output_tokens", 0)),
            latency_ms=round(latency_ms, 2),
        )

    def test_connection(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "Missing API key."
        try:
            resp = httpx.get(
                "https://api.anthropic.com/v1/models",
                headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01"},
                timeout=10.0,
            )
            return (resp.status_code < 400, f"HTTP {resp.status_code}")
        except Exception as exc:
            return False, str(exc)


class GeminiAdapter(ProviderAdapter):
    name = "gemini"

    def __init__(self, api_key: str, default_model: str = "gemini-2.5-pro") -> None:
        self.api_key = api_key
        self.default_model = default_model

    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        if not self.api_key:
            raise AIProviderError(self.name, "API key is not configured.", retryable=False)
        target_model = model or self.default_model
        full_prompt = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt
        t0 = time.perf_counter()
        try:
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent",
                params={"key": self.api_key},
                json={"contents": [{"parts": [{"text": full_prompt}]}]},
                timeout=60.0,
            )
        except httpx.HTTPError as exc:
            raise AIProviderError(self.name, f"Network error: {exc}", retryable=True) from exc

        latency_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code == 429 or resp.status_code >= 500:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}", retryable=True)
        if resp.status_code >= 400:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}: {resp.text[:200]}", retryable=False)

        data = resp.json()
        candidates = data.get("candidates", [])
        text = candidates[0]["content"]["parts"][0]["text"] if candidates else ""
        return ProviderResponse(
            provider=self.name,
            model=target_model,
            content=text,
            latency_ms=round(latency_ms, 2),
        )

    def test_connection(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "Missing API key."
        try:
            resp = httpx.get(
                "https://generativelanguage.googleapis.com/v1beta/models",
                params={"key": self.api_key},
                timeout=10.0,
            )
            return (resp.status_code < 400, f"HTTP {resp.status_code}")
        except Exception as exc:
            return False, str(exc)


class OllamaAdapter(ProviderAdapter):
    name = "ollama"

    def __init__(self, base_url: str = "http://localhost:11434", default_model: str = "qwen2.5:7b") -> None:
        self.base_url = base_url.rstrip("/")
        self.default_model = default_model

    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        target_model = model or self.default_model
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        t0 = time.perf_counter()
        try:
            resp = httpx.post(
                f"{self.base_url}/api/chat",
                json={"model": target_model, "messages": messages, "stream": False},
                timeout=120.0,
            )
        except httpx.HTTPError as exc:
            raise AIProviderError(self.name, f"Ollama unreachable: {exc}", retryable=True) from exc

        latency_ms = (time.perf_counter() - t0) * 1000.0
        if resp.status_code >= 400:
            raise AIProviderError(self.name, f"HTTP {resp.status_code}: {resp.text[:200]}", retryable=False)

        data = resp.json()
        return ProviderResponse(
            provider=self.name,
            model=target_model,
            content=data.get("message", {}).get("content", ""),
            latency_ms=round(latency_ms, 2),
        )

    def test_connection(self) -> tuple[bool, str]:
        try:
            resp = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            return (resp.status_code < 400, f"HTTP {resp.status_code}")
        except Exception as exc:
            return False, str(exc)


class LocalTestAdapter(ProviderAdapter):
    """Deterministic local test adapter used when external AI credentials are unavailable."""

    name = "local_test"

    def generate_text(self, prompt: str, system_prompt: str = "", model: Optional[str] = None) -> ProviderResponse:
        payload: dict[str, Any] = {
            "mode": "local_test",
            "note": "Generated deterministically from real media analysis without external API credentials.",
        }
        return ProviderResponse(
            provider=self.name,
            model="deterministic-planner-v1",
            content=json.dumps(payload),
            prompt_tokens=len(prompt.split()),
            completion_tokens=40,
            latency_ms=2.0,
        )

    def test_connection(self) -> tuple[bool, str]:
        return True, "Local deterministic mode ready"
