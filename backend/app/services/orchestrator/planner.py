"""Autonomous AI Editing Planner producing strict Pydantic-validated EditingPlanSchema."""

import json
import re
from typing import Any, Optional

from app.schemas.editing_plan import (
    AudioPlacement,
    CaptionItem,
    ClipOperation,
    ColorAdjustment,
    CropSettings,
    EditingPlanSchema,
    ExportConfiguration,
    TimelineTrackSchema,
)
from app.services.ai_providers.manager import AIProviderManager

_JSON_BLOCK_RE = re.compile(r"\{.*\}", re.DOTALL)


class EditingPlanner:
    """Generates and validates a structured EditingPlanSchema from real media analyses."""

    def __init__(self, ai_manager: Optional[AIProviderManager] = None) -> None:
        self.ai_manager = ai_manager or AIProviderManager()

    def generate_plan(
        self,
        instructions: str,
        reference_report: dict[str, Any],
        audio_report: dict[str, Any],
        footage_items: list[dict[str, Any]],
        export_config: ExportConfiguration,
    ) -> EditingPlanSchema:
        video_clips = [f for f in footage_items if f.get("media_kind", "video") == "video"]
        audio_clips = [f for f in footage_items if f.get("media_kind") == "audio"]

        if not video_clips:
            raise ValueError("At least one source video clip is required to generate an editing plan.")

        # Try AI provider if configured; validate strictly against EditingPlanSchema
        prompt = self._build_prompt(instructions, reference_report, audio_report, video_clips, export_config)
        try:
            resp = self.ai_manager.generate_for_task(
                task_type="editing_planning",
                prompt=prompt,
                system_prompt="Return ONLY valid JSON matching EditingPlanSchema.",
            )
            match = _JSON_BLOCK_RE.search(resp.content)
            if match:
                parsed = json.loads(match.group(0))
                if "tracks" in parsed and "summary" in parsed:
                    return EditingPlanSchema.model_validate(parsed)
        except Exception:
            pass

        # Deterministic structured fallback built from real scene boundaries, beats, and source durations
        return self._build_deterministic_plan(
            instructions=instructions,
            reference_report=reference_report,
            audio_report=audio_report,
            video_clips=video_clips,
            audio_clips=audio_clips,
            export_config=export_config,
        )

    def _build_prompt(
        self,
        instructions: str,
        reference_report: dict[str, Any],
        audio_report: dict[str, Any],
        video_clips: list[dict[str, Any]],
        export_config: ExportConfiguration,
    ) -> str:
        return json.dumps(
            {
                "instructions": instructions,
                "reference_scenes": reference_report.get("scene_boundaries", [])[:12],
                "editing_pace": reference_report.get("editing_pace", "medium"),
                "tempo_bpm": audio_report.get("tempo_bpm", 0),
                "source_clips": [
                    {
                        "media_asset_id": c["media_asset_id"],
                        "filename": c["original_filename"],
                        "duration": c["duration_seconds"],
                    }
                    for c in video_clips
                ],
                "export_config": export_config.model_dump(),
            }
        )

    def _build_deterministic_plan(
        self,
        instructions: str,
        reference_report: dict[str, Any],
        audio_report: dict[str, Any],
        video_clips: list[dict[str, Any]],
        audio_clips: list[dict[str, Any]],
        export_config: ExportConfiguration,
    ) -> EditingPlanSchema:
        ref_scenes = reference_report.get("scene_boundaries") or []
        ref_dur = float(reference_report.get("technical", {}).get("duration_seconds") or 0.0)

        # Determine target cut slots from reference scenes or source clips
        clips_ops: list[ClipOperation] = []
        cursor = 0.0
        slot_count = max(len(ref_scenes), len(video_clips))
        slot_count = min(slot_count, 12)

        for idx in range(slot_count):
            src = video_clips[idx % len(video_clips)]
            src_dur = max(float(src.get("duration_seconds") or 2.0), 0.5)
            if idx < len(ref_scenes):
                sc = ref_scenes[idx]
                desired = max(float(sc["end_time"]) - float(sc["start_time"]), 0.8)
            else:
                desired = min(src_dur, 3.0)

            clip_dur = round(min(src_dur, desired), 3)
            if clip_dur < 0.3:
                clip_dur = round(min(src_dur, 1.0), 3)

            clips_ops.append(
                ClipOperation(
                    clip_id=f"clip_{idx + 1:02d}",
                    media_asset_id=str(src["media_asset_id"]),
                    source_filename=str(src["original_filename"]),
                    source_in=0.0,
                    source_out=clip_dur,
                    timeline_start=round(cursor, 3),
                    timeline_end=round(cursor + clip_dur, 3),
                    speed=1.0,
                    transition_in="fade" if idx > 0 else "none",
                    crop=CropSettings(mode="center_fill"),
                    color=ColorAdjustment(),
                )
            )
            cursor += clip_dur

        total_dur = round(max(cursor, 0.5), 3)
        captions: list[CaptionItem] = []
        for seg in (audio_report.get("transcript_segments") or [])[:10]:
            s_t = float(seg.get("start_time", 0.0))
            e_t = min(float(seg.get("end_time", s_t + 1.5)), total_dur)
            if e_t > s_t and seg.get("text"):
                captions.append(CaptionItem(text=seg["text"][:120], start_time=s_t, end_time=e_t))

        audio_placements: list[AudioPlacement] = []
        if audio_clips:
            ac = audio_clips[0]
            audio_placements.append(
                AudioPlacement(
                    media_asset_id=str(ac["media_asset_id"]),
                    source_filename=str(ac["original_filename"]),
                    role="bgm",
                    start_time=0.0,
                    end_time=total_dur,
                    volume=0.35,
                )
            )

        summary = (
            f"Autonomous edit matching {len(ref_scenes)} reference scenes "
            f"(ref {ref_dur:.1f}s) across {len(clips_ops)} source cuts. "
            f"Instructions: {instructions or 'Match reference pacing and aspect ratio.'}"
        )

        return EditingPlanSchema(
            summary=summary,
            target_duration=total_dur,
            tracks=[
                TimelineTrackSchema(
                    track_index=0,
                    track_type="video",
                    name="V1 - Primary Video",
                    clips=clips_ops,
                )
            ],
            captions=captions,
            audio_placements=audio_placements,
            export_config=export_config,
        )
