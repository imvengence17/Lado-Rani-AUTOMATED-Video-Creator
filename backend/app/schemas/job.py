"""Job state machine and event schemas."""

from datetime import datetime
from enum import Enum
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel

from app.schemas.editing_plan import ExportConfiguration


class JobStatus(str, Enum):
    QUEUED = "QUEUED"
    ANALYSING_REFERENCE = "ANALYSING_REFERENCE"
    ANALYSING_AUDIO = "ANALYSING_AUDIO"
    ANALYSING_FOOTAGE = "ANALYSING_FOOTAGE"
    GENERATING_EDIT_PLAN = "GENERATING_EDIT_PLAN"
    EDITING = "EDITING"
    RENDERING = "RENDERING"
    QUALITY_CHECK = "QUALITY_CHECK"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


TERMINAL_JOB_STATUSES = {JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED}


class StartRecreationRequest(BaseModel):
    project_id: Optional[UUID] = None
    project_name: Optional[str] = None
    instructions: str = ""
    reference_url: Optional[str] = None
    export_config: ExportConfiguration = ExportConfiguration()


class StartRenderRequest(BaseModel):
    export_config: ExportConfiguration = ExportConfiguration()


class JobEventOut(BaseModel):
    id: UUID
    job_id: UUID
    status: str
    progress_percent: float
    message: str
    payload_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class JobOut(BaseModel):
    id: UUID
    project_id: UUID
    user_id: UUID
    job_type: str
    status: str
    progress_percent: float
    current_stage_message: str
    error_message: Optional[str]
    render_logs: str
    cancel_requested: bool
    created_at: datetime
    updated_at: datetime
    completed_at: Optional[datetime]
    events: list[JobEventOut] = []

    model_config = {"from_attributes": True}
