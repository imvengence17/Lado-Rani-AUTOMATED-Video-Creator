"""AI Provider Manager with encrypted DB storage, task routing, fallback, and usage tracking."""

from typing import Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decrypt_secret
from app.db.models import AIProvider, ProviderUsage
from app.services.ai_providers.adapters import (
    AnthropicAdapter,
    GeminiAdapter,
    LocalTestAdapter,
    OllamaAdapter,
    OpenAICompatibleAdapter,
)
from app.services.ai_providers.base import AIProviderError, ProviderAdapter, ProviderResponse, with_retries


class AIProviderManager:
    """Manages provider adapters, task routing, retries, fallback, and usage telemetry."""

    def __init__(self, db: Optional[Session] = None) -> None:
        self.db = db
        self.settings = get_settings()

    def build_adapter(self, provider_row: Optional[AIProvider] = None, name: Optional[str] = None) -> ProviderAdapter:
        pname = (provider_row.name if provider_row else name or self.settings.DEFAULT_AI_PROVIDER).lower()
        api_key = ""
        base_url = provider_row.base_url if provider_row else None
        model = provider_row.default_model if provider_row else ""

        if provider_row and provider_row.encrypted_api_key:
            api_key = decrypt_secret(provider_row.encrypted_api_key)

        if pname == "openai":
            return OpenAICompatibleAdapter(
                name="openai",
                api_key=api_key or self.settings.OPENAI_API_KEY,
                base_url=base_url or "https://api.openai.com/v1",
                default_model=model or "gpt-4o",
            )
        if pname == "openrouter":
            return OpenAICompatibleAdapter(
                name="openrouter",
                api_key=api_key or self.settings.OPENROUTER_API_KEY,
                base_url=base_url or "https://openrouter.ai/api/v1",
                default_model=model or "anthropic/claude-3.5-sonnet",
            )
        if pname == "openai_compatible":
            return OpenAICompatibleAdapter(
                name="openai_compatible",
                api_key=api_key,
                base_url=base_url or "http://localhost:8080/v1",
                default_model=model or "default",
            )
        if pname == "anthropic":
            return AnthropicAdapter(
                api_key=api_key or self.settings.ANTHROPIC_API_KEY,
                default_model=model or "claude-3-7-sonnet-latest",
            )
        if pname == "gemini":
            return GeminiAdapter(
                api_key=api_key or self.settings.GEMINI_API_KEY,
                default_model=model or "gemini-2.5-pro",
            )
        if pname == "ollama":
            return OllamaAdapter(
                base_url=base_url or self.settings.OLLAMA_BASE_URL,
                default_model=model or "qwen2.5:7b",
            )
        return LocalTestAdapter()

    def _get_ordered_providers(self) -> list[tuple[Optional[UUID], ProviderAdapter]]:
        ordered: list[tuple[Optional[UUID], ProviderAdapter]] = []
        if self.db is not None:
            rows = self.db.query(AIProvider).filter(AIProvider.is_enabled.is_(True)).all()
            defaults = [r for r in rows if r.is_default]
            fallbacks = [r for r in rows if r.is_fallback and not r.is_default]
            others = [r for r in rows if not r.is_default and not r.is_fallback]
            for r in defaults + fallbacks + others:
                ordered.append((r.id, self.build_adapter(provider_row=r)))

        if not ordered:
            ordered.append((None, self.build_adapter(name=self.settings.DEFAULT_AI_PROVIDER)))
        ordered.append((None, LocalTestAdapter()))
        return ordered

    def generate_for_task(self, task_type: str, prompt: str, system_prompt: str = "") -> ProviderResponse:
        last_error: Optional[Exception] = None
        for provider_id, adapter in self._get_ordered_providers():
            try:
                resp = with_retries(lambda: adapter.generate_text(prompt, system_prompt))
                self._record_usage(provider_id, task_type, resp, success=True)
                return resp
            except Exception as exc:
                last_error = exc
                self._record_error(provider_id, task_type, getattr(adapter, "default_model", adapter.name), str(exc))
                continue
        raise AIProviderError("all", f"All providers failed: {last_error}")

    def analyze_reference_summary(self, report: dict[str, Any]) -> str:
        resp = self.generate_for_task(
            task_type="reference_understanding",
            prompt=f"Summarize editing style for this reference analysis: {report}",
            system_prompt="You are a concise video director.",
        )
        return resp.content

    def _record_usage(self, provider_id: Optional[UUID], task_type: str, resp: ProviderResponse, success: bool) -> None:
        if self.db is None or provider_id is None:
            return
        self.db.add(
            ProviderUsage(
                provider_id=provider_id,
                task_type=task_type,
                model_name=resp.model,
                prompt_tokens=resp.prompt_tokens,
                completion_tokens=resp.completion_tokens,
                latency_ms=resp.latency_ms,
                success=success,
            )
        )
        self.db.commit()

    def _record_error(self, provider_id: Optional[UUID], task_type: str, model_name: str, error_message: str) -> None:
        if self.db is None or provider_id is None:
            return
        self.db.add(
            ProviderUsage(
                provider_id=provider_id,
                task_type=task_type,
                model_name=model_name,
                success=False,
                error_message=error_message[:1000],
            )
        )
        self.db.commit()
