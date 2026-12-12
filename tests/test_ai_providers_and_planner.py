"""AI Provider Manager, fallback handling, and EditingPlanSchema validation tests."""

import pytest
from pydantic import ValidationError

from app.schemas.editing_plan import EditingPlanSchema, ExportConfiguration
from app.services.ai_providers.manager import AIProviderManager
from app.services.orchestrator.planner import EditingPlanner


def test_provider_manager_fallback_to_local():
    mgr = AIProviderManager()
    resp = mgr.generate_for_task("editing_planning", "Create a fast 9:16 edit")
    assert resp.provider == "local_test"
    assert resp.content


def test_editing_plan_validation_rejects_bad_times():
    with pytest.raises(ValidationError):
        EditingPlanSchema.model_validate(
            {
                "summary": "Invalid clip",
                "target_duration": 2.0,
                "tracks": [
                    {
                        "track_index": 0,
                        "track_type": "video",
                        "name": "V1",
                        "clips": [
                            {
                                "clip_id": "c1",
                                "media_asset_id": "00000000-0000-0000-0000-000000000001",
                                "source_filename": "a.mp4",
                                "source_in": 2.0,
                                "source_out": 1.0,  # invalid: out <= in
                                "timeline_start": 0.0,
                                "timeline_end": 1.0,
                            }
                        ],
                    }
                ],
            }
        )


def test_planner_generates_valid_plan():
    planner = EditingPlanner()
    plan = planner.generate_plan(
        instructions="Fast beat-synced vertical reel",
        reference_report={"technical": {"duration_seconds": 2.0}, "scene_boundaries": [{"start_time": 0.0, "end_time": 1.0}, {"start_time": 1.0, "end_time": 2.0}]},
        audio_report={"tempo_bpm": 120.0, "transcript_segments": []},
        footage_items=[
            {"media_asset_id": "11111111-1111-1111-1111-111111111111", "original_filename": "clip1.mp4", "duration_seconds": 1.5, "media_kind": "video"},
            {"media_asset_id": "22222222-2222-2222-2222-222222222222", "original_filename": "clip2.mp4", "duration_seconds": 1.5, "media_kind": "video"},
        ],
        export_config=ExportConfiguration(aspect_ratio="9:16", resolution="720p"),
    )
    assert len(plan.tracks[0].clips) == 2
    assert plan.target_duration > 0
