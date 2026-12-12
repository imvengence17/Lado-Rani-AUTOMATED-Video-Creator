"""Media processing tests: FFmpeg probe, ReferenceAnalyzer, AudioAnalyzer, FootageAnalyzer."""

from pathlib import Path

from app.services.media.audio_analyzer import AudioAnalyzer
from app.services.media.ffmpeg_utils import probe_media
from app.services.media.footage_analyzer import FootageAnalyzer
from app.services.media.reference_analyzer import ReferenceAnalyzer


def test_probe_media(sample_videos):
    probe = probe_media(sample_videos["reference"])
    assert probe.width == 640
    assert probe.height == 360
    assert probe.duration_seconds >= 1.5
    assert probe.has_audio is True


def test_reference_and_scene_analysis(sample_videos):
    report = ReferenceAnalyzer().analyze(sample_videos["reference"])
    assert report["technical"]["width"] == 640
    assert report["scene_count"] >= 1
    assert len(report["scene_boundaries"]) >= 1
    assert "color_characteristics" in report


def test_audio_extraction_and_beat_analysis(sample_videos, tmp_path: Path):
    audio_report = AudioAnalyzer().analyze(sample_videos["reference"], tmp_path)
    assert audio_report["has_audio"] is True
    assert audio_report["duration_seconds"] > 1.0


def test_footage_analyzer(sample_videos):
    meta = FootageAnalyzer().analyze_clip(sample_videos["clip1"], "source_clip_1.mp4")
    assert meta["original_filename"] == "source_clip_1.mp4"
    assert meta["media_kind"] == "video"
    assert len(meta["useful_segments"]) == 1
