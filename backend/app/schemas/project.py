"""Project, media, and reference schemas."""

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = ""
    instructions: str = ""
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = "9:16"
    resolution: Literal["720p", "1080p", "4k"] = "1080p"


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    instructions: Optional[str] = None
    aspect_ratio: Optional[Literal["9:16", "16:9", "1:1"]] = None
    resolution: Optional[Literal["720p", "1080p", "4k"]] = None


class MediaAssetOut(BaseModel):
    id: UUID
    project_id: UUID
    asset_type: str
    original_filename: str
    mime_type: str
    size_bytes: int
    duration_seconds: float
    width: int
    height: int
    fps: float
    analysis_json: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ReferenceVideoOut(BaseModel):
    id: UUID
    project_id: UUID
    source_type: str
    original_filename: Optional[str]
    source_url: Optional[str]
    duration_seconds: float
    width: int
    height: int
    fps: float
    analysis_report: dict[str, Any]
    audio_report: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class ReferenceUrlRequest(BaseModel):
    url: str = Field(..., min_length=8, max_length=1024)


class ExportedFileOut(BaseModel):
    id: UUID
    project_id: UUID
    job_id: Optional[UUID]
    export_type: str
    filename: str
    codec: str
    resolution: str
    aspect_ratio: str
    duration_seconds: float
    size_bytes: int
    validated: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectOut(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    description: str
    instructions: str
    aspect_ratio: str
    resolution: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProjectDetailOut(ProjectOut):
    media_assets: list[MediaAssetOut] = []
    reference_videos: list[ReferenceVideoOut] = []
    exported_files: list[ExportedFileOut] = []
