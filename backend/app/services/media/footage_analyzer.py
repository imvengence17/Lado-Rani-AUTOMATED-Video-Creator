"""Source Footage Analyzer: inspects uploaded clips without modifying originals."""

from pathlib import Path
from typing import Any

import cv2
import numpy as np

from app.services.media.ffmpeg_utils import probe_media


class FootageAnalyzer:
    """Analyses source video/audio clips for duration, quality, motion, and useful segments."""

    def analyze_clip(self, file_path: Path, original_filename: str) -> dict[str, Any]:
        probe = probe_media(file_path)
        if probe.width == 0:
            return {
                "original_filename": original_filename,
                "media_kind": "audio",
                "duration_seconds": probe.duration_seconds,
                "quality_score": 0.9,
                "useful_segments": [
                    {"start_time": 0.0, "end_time": probe.duration_seconds, "label": "full_audio"}
                ],
            }

        cap = cv2.VideoCapture(str(file_path))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        sample_indices = np.linspace(0, max(total_frames - 1, 0), num=min(6, max(total_frames, 1)), dtype=int)

        sharpness_scores: list[float] = []
        brightness_scores: list[float] = []
        motion_scores: list[float] = []
        prev_gray = None

        for idx in sample_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(idx))
            ok, frame = cap.read()
            if not ok or frame is None:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            sharpness_scores.append(min(lap_var / 500.0, 1.0))
            brightness_scores.append(float(np.mean(gray) / 255.0))
            if prev_gray is not None and prev_gray.shape == gray.shape:
                motion_scores.append(float(np.mean(cv2.absdiff(prev_gray, gray)) / 255.0))
            prev_gray = gray

        cap.release()

        sharpness = round(float(np.mean(sharpness_scores)) if sharpness_scores else 0.7, 3)
        brightness = round(float(np.mean(brightness_scores)) if brightness_scores else 0.5, 3)
        motion = round(float(np.mean(motion_scores)) if motion_scores else 0.1, 3)
        camera_movement = "dynamic" if motion > 0.08 else "steady"
        scene_category = "dark_cinematic" if brightness < 0.38 else "daylight_or_studio"
        quality_score = round(min(max((sharpness * 0.6) + (0.4 if 0.15 < brightness < 0.9 else 0.2), 0.1), 1.0), 3)

        dur = max(probe.duration_seconds, 0.5)
        useful_segments = [
            {
                "start_time": 0.0,
                "end_time": round(dur, 3),
                "label": f"{scene_category}_{camera_movement}",
                "quality_score": quality_score,
            }
        ]

        return {
            "original_filename": original_filename,
            "media_kind": "video",
            "duration_seconds": probe.duration_seconds,
            "width": probe.width,
            "height": probe.height,
            "fps": probe.fps,
            "scene_category": scene_category,
            "camera_movement": camera_movement,
            "quality_score": quality_score,
            "useful_segments": useful_segments,
        }
