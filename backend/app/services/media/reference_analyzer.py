"""Reference Video Analyzer using FFprobe/FFmpeg, PySceneDetect, OpenCV, and optional AI Vision."""

from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scenedetect import ContentDetector, SceneManager, open_video

from app.core.logging import get_logger
from app.services.media.ffmpeg_utils import probe_media

logger = get_logger(__name__)


class ReferenceAnalyzer:
    """Analyses reference video structure, pacing, scenes, and visual characteristics."""

    def analyze(self, video_path: Path, ai_manager: Any = None) -> dict[str, Any]:
        probe = probe_media(video_path)
        scenes = self._detect_scenes(video_path, probe.duration_seconds)
        visual_stats = self._analyze_frames(video_path, probe.duration_seconds)

        avg_shot_duration = (
            round(probe.duration_seconds / max(len(scenes), 1), 3)
            if probe.duration_seconds > 0
            else 0.0
        )
        pace = "fast" if avg_shot_duration < 2.0 else ("medium" if avg_shot_duration < 4.5 else "slow")

        report: dict[str, Any] = {
            "technical": {
                "duration_seconds": probe.duration_seconds,
                "width": probe.width,
                "height": probe.height,
                "fps": probe.fps,
                "has_audio": probe.has_audio,
                "codec": probe.codec,
            },
            "scene_boundaries": scenes,
            "scene_count": len(scenes),
            "editing_pace": pace,
            "avg_shot_duration_seconds": avg_shot_duration,
            "color_characteristics": visual_stats["color_characteristics"],
            "visual_rhythm": {
                "motion_intensity": visual_stats["motion_intensity"],
                "cut_frequency_per_min": round((len(scenes) / max(probe.duration_seconds, 0.1)) * 60.0, 2),
            },
            "caption_analysis": {
                "detected": False,
                "note": "Caption OCR/vision not executed unless vision model is enabled.",
            },
            "vision_interpretation": None,
        }

        if ai_manager is not None:
            try:
                report["vision_interpretation"] = ai_manager.analyze_reference_summary(report)
            except Exception as exc:
                logger.warning("AI vision interpretation skipped: %s", exc)

        return report

    def _detect_scenes(self, video_path: Path, duration: float) -> list[dict[str, float]]:
        scenes_out: list[dict[str, float]] = []
        try:
            video = open_video(str(video_path))
            scene_manager = SceneManager()
            scene_manager.add_detector(ContentDetector(threshold=27.0))
            scene_manager.detect_scenes(video)
            scene_list = scene_manager.get_scene_list()
            for idx, (start, end) in enumerate(scene_list):
                scenes_out.append(
                    {
                        "scene_index": idx,
                        "start_time": round(start.get_seconds(), 3),
                        "end_time": round(end.get_seconds(), 3),
                    }
                )
        except Exception as exc:
            logger.warning("PySceneDetect fallback triggered: %s", exc)

        if not scenes_out and duration > 0:
            scenes_out.append({"scene_index": 0, "start_time": 0.0, "end_time": round(duration, 3)})
        return scenes_out

    def _analyze_frames(self, video_path: Path, duration: float) -> dict[str, Any]:
        cap = cv2.VideoCapture(str(video_path))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        sample_indices = np.linspace(0, max(total_frames - 1, 0), num=min(8, max(total_frames, 1)), dtype=int)

        brightness_vals: list[float] = []
        saturation_vals: list[float] = []
        motion_diffs: list[float] = []
        prev_gray = None

        for idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            brightness_vals.append(float(np.mean(hsv[:, :, 2]) / 255.0))
            saturation_vals.append(float(np.mean(hsv[:, :, 1]) / 255.0))
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            if prev_gray is not None and prev_gray.shape == gray.shape:
                motion_diffs.append(float(np.mean(cv2.absdiff(prev_gray, gray)) / 255.0))
            prev_gray = gray

        cap.release()

        avg_bright = round(float(np.mean(brightness_vals)) if brightness_vals else 0.5, 3)
        avg_sat = round(float(np.mean(saturation_vals)) if saturation_vals else 0.5, 3)
        avg_motion = round(float(np.mean(motion_diffs)) if motion_diffs else 0.1, 3)

        tone = "dark_moody" if avg_bright < 0.38 else ("bright_airy" if avg_bright > 0.65 else "balanced")
        return {
            "color_characteristics": {
                "mean_brightness": avg_bright,
                "mean_saturation": avg_sat,
                "visual_tone": tone,
            },
            "motion_intensity": avg_motion,
        }
