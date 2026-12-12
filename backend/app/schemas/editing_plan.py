"""Validated Pydantic schemas for autonomous AI editing plans."""

from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator


class CropSettings(BaseModel):
    x: int = 0
    y: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    mode: Literal["center_fill", "fit_pad", "custom"] = "center_fill"


class ColorAdjustment(BaseModel):
    brightness: float = Field(default=0.0, ge=-1.0, le=1.0)
    contrast: float = Field(default=1.0, ge=0.0, le=3.0)
    saturation: float = Field(default=1.0, ge=0.0, le=3.0)
    gamma: float = Field(default=1.0, ge=0.1, le=5.0)


class CaptionItem(BaseModel):
    text: str = Field(..., min_length=1, max_length=240)
    start_time: float = Field(..., ge=0.0)
    end_time: float = Field(..., gt=0.0)
    position: Literal["bottom_center", "top_center", "center"] = "bottom_center"
    font_size: int = Field(default=42, ge=12, le=120)
    color: str = Field(default="#FFFFFF")
    animation: Literal["none", "fade", "pop"] = "fade"

    @model_validator(mode="after")
    def validate_times(self) -> "CaptionItem":
        if self.end_time <= self.start_time:
            raise ValueError("Caption end_time must be greater than start_time.")
        return self


class ClipOperation(BaseModel):
    clip_id: str
    media_asset_id: str
    source_filename: str
    source_in: float = Field(..., ge=0.0)
    source_out: float = Field(..., gt=0.0)
    timeline_start: float = Field(..., ge=0.0)
    timeline_end: float = Field(..., gt=0.0)
    speed: float = Field(default=1.0, ge=0.25, le=4.0)
    transition_in: Optional[Literal["none", "fade", "crossfade", "whip_pan", "zoom_in"]] = "none"
    transition_duration: float = Field(default=0.35, ge=0.0, le=2.0)
    zoom_factor: float = Field(default=1.0, ge=1.0, le=2.5)
    crop: CropSettings = Field(default_factory=CropSettings)
    color: ColorAdjustment = Field(default_factory=ColorAdjustment)
    volume: float = Field(default=1.0, ge=0.0, le=2.0)

    @model_validator(mode="after")
    def validate_durations(self) -> "ClipOperation":
        if self.source_out <= self.source_in:
            raise ValueError("source_out must be greater than source_in.")
        if self.timeline_end <= self.timeline_start:
            raise ValueError("timeline_end must be greater than timeline_start.")
        return self


class AudioPlacement(BaseModel):
    media_asset_id: Optional[str] = None
    source_filename: Optional[str] = None
    role: Literal["bgm", "voiceover", "sfx"] = "bgm"
    start_time: float = Field(default=0.0, ge=0.0)
    end_time: Optional[float] = Field(default=None, gt=0.0)
    volume: float = Field(default=0.35, ge=0.0, le=2.0)
    duck_under_speech: bool = True


class TimelineTrackSchema(BaseModel):
    track_index: int = Field(..., ge=0)
    track_type: Literal["video", "audio", "caption", "overlay"]
    name: str
    is_muted: bool = False
    clips: list[ClipOperation] = Field(default_factory=list)


class ExportConfiguration(BaseModel):
    format: Literal["mp4"] = "mp4"
    codec: Literal["h264", "h265"] = "h264"
    resolution: Literal["720p", "1080p", "4k"] = "1080p"
    aspect_ratio: Literal["9:16", "16:9", "1:1"] = "9:16"
    fps: int = Field(default=30, ge=15, le=120)
    watermark_text: Optional[str] = None


class EditingPlanSchema(BaseModel):
    """Strict, validated editing plan consumed by the deterministic FFmpeg Editing Engine."""

    summary: str = Field(..., min_length=3)
    target_duration: float = Field(..., gt=0.0)
    tracks: list[TimelineTrackSchema] = Field(..., min_length=1)
    captions: list[CaptionItem] = Field(default_factory=list)
    audio_placements: list[AudioPlacement] = Field(default_factory=list)
    export_config: ExportConfiguration = Field(default_factory=ExportConfiguration)
