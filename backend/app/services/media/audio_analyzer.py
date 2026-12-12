"""Audio Analyzer using FFmpeg extraction, Librosa beat/silence detection, and optional Whisper."""

from pathlib import Path
from typing import Any

import librosa
import numpy as np

from app.core.logging import get_logger
from app.services.media.ffmpeg_utils import probe_media, run_ffmpeg

logger = get_logger(__name__)


class AudioAnalyzer:
    """Extracts audio, detects beats, silences, and speech transcripts."""

    def analyze(self, media_path: Path, temp_dir: Path) -> dict[str, Any]:
        probe = probe_media(media_path)
        if not probe.has_audio and probe.width > 0:
            return {
                "has_audio": False,
                "duration_seconds": probe.duration_seconds,
                "tempo_bpm": 0.0,
                "beats": [],
                "silences": [],
                "transcript_segments": [],
                "note": "Source video has no audio stream.",
            }

        wav_path = temp_dir / f"{media_path.stem}_audio.wav"
        rc, out = run_ffmpeg(
            ["-i", str(media_path), "-vn", "-acodec", "pcm_s16le", "-ar", "22050", "-ac", "1", str(wav_path)]
        )
        if rc != 0 or not wav_path.exists():
            logger.warning("Audio extraction failed or empty: %s", out[-300:])
            return {
                "has_audio": False,
                "duration_seconds": probe.duration_seconds,
                "tempo_bpm": 0.0,
                "beats": [],
                "silences": [],
                "transcript_segments": [],
            }

        y, sr = librosa.load(str(wav_path), sr=22050, mono=True)
        if y.size == 0:
            return {
                "has_audio": True,
                "duration_seconds": probe.duration_seconds,
                "tempo_bpm": 0.0,
                "beats": [],
                "silences": [],
                "transcript_segments": [],
            }

        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr)
        tempo_val = float(np.atleast_1d(tempo)[0]) if tempo is not None else 0.0
        beat_times = [round(float(t), 3) for t in librosa.frames_to_time(beat_frames, sr=sr)]

        # Silence detection via non-silent interval inversion
        non_silent = librosa.effects.split(y, top_db=30)
        silences: list[dict[str, float]] = []
        cursor = 0.0
        total_dur = len(y) / float(sr)
        for start_idx, end_idx in non_silent:
            s_sec = start_idx / float(sr)
            e_sec = end_idx / float(sr)
            if s_sec - cursor > 0.25:
                silences.append({"start_time": round(cursor, 3), "end_time": round(s_sec, 3)})
            cursor = e_sec
        if total_dur - cursor > 0.25:
            silences.append({"start_time": round(cursor, 3), "end_time": round(total_dur, 3)})

        transcript_segments = self._transcribe_optional(wav_path)

        return {
            "has_audio": True,
            "duration_seconds": round(total_dur, 3),
            "tempo_bpm": round(tempo_val, 2),
            "beats": beat_times[:120],
            "silences": silences,
            "transcript_segments": transcript_segments,
        }

    def _transcribe_optional(self, wav_path: Path) -> list[dict[str, Any]]:
        try:
            import whisper  # type: ignore

            model = whisper.load_model("base")
            result = model.transcribe(str(wav_path))
            return [
                {
                    "start_time": round(float(seg["start"]), 3),
                    "end_time": round(float(seg["end"]), 3),
                    "text": seg["text"].strip(),
                }
                for seg in result.get("segments", [])
            ]
        except Exception:
            return []
