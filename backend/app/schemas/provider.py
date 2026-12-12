"""AI Provider configuration and usage schemas."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class AIProviderCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=64)
    display_name: str = Field(..., min_length=2, max_length=120)
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    default_model: str = Field(..., min_length=1, max_length=120)
    is_default: bool = False
    is_fallback: bool = False
    is_enabled: bool = True


class AIProviderOut(BaseModel):
    id: UUID
    name: str
    display_name: str
    base_url: Optional[str]
    has_api_key: bool
    masked_api_key: str
    default_model: str
    is_default: bool
    is_fallback: bool
    is_enabled: bool
    last_test_status: str
    created_at: datetime
    updated_at: datetime


class ProviderUsageOut(BaseModel):
    id: UUID
    provider_id: UUID
    task_type: str
    model_name: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    success: bool
    error_message: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
