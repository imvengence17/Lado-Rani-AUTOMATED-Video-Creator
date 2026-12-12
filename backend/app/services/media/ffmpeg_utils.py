"""Safe FFmpeg & FFprobe discovery and restricted execution utilities."""

import json
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import cv2

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_VIDEO_RE = re.compile(r"Video:.*?,\s*(\d+)x(\d+).*?(?:,\s*([\d.]+)\s*(?:fps|tbr))?")


@dataclass
class MediaProbe:
    duration_seconds: float
    width: int
    height: int
    fps: float
    has_audio: bool
    codec: str


def get_ffmpeg_bin() -> str:
    settings = get_settings()
    if settings.FFMPEG_PATH and Path(settings.FFMPEG_PATH).exists():
        return settings.FFMPEG_PATH
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError("FFmpeg binary not found on PATH or via imageio-ffmpeg.") from exc


def get_ffprobe_bin() -> Optional[str]:
    settings = get_settings()
    if settings.FFPROBE_PATH and Path(settings.FFPROBE_PATH).exists():
        return settings.FFPROBE_PATH
    return shutil.which("ffprobe")


def run_ffmpeg(args: list[str], timeout: int = 600) -> tuple[int, str]:
    """Execute FFmpeg with an explicit argument list (never shell=True)."""
    ffmpeg_bin = get_ffmpeg_bin()
    cmd = [ffmpeg_bin, "-y", *args]
    logger.debug("Running FFmpeg: %s", " ".join(cmd))
    proc = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=timeout,
        shell=False,
    )
    return proc.returncode, proc.stdout


def probe_media(file_path: Path) -> MediaProbe:
    """Inspect technical metadata using FFprobe when available, else FFmpeg + OpenCV."""
    ffprobe_bin = get_ffprobe_bin()
    if ffprobe_bin:
        cmd = [
            ffprobe_bin,
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(file_path),
        ]
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=False)
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            fmt = data.get("format", {})
            streams = data.get("streams", [])
            v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
            a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
            duration = float(fmt.get("duration") or (v_stream or {}).get("duration") or 0.0)
            width = int((v_stream or {}).get("width") or 0)
            height = int((v_stream or {}).get("height") or 0)
            codec = str((v_stream or {}).get("codec_name") or (a_stream or {}).get("codec_name") or "unknown")
            fps = 0.0
            if v_stream and v_stream.get("r_frame_rate"):
                num, _, den = str(v_stream["r_frame_rate"]).partition("/")
                if den and float(den) > 0:
                    fps = round(float(num) / float(den), 3)
            return MediaProbe(
                duration_seconds=round(duration, 3),
                width=width,
                height=height,
                fps=fps,
                has_audio=a_stream is not None,
                codec=codec,
            )

    # Fallback: OpenCV for video properties + ffmpeg -i stderr for audio/duration
    cap = cv2.VideoCapture(str(file_path))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    frame_count = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
    cap.release()

    duration = (frame_count / fps) if (fps > 0 and frame_count > 0) else 0.0
    ffmpeg_bin = get_ffmpeg_bin()
    proc = subprocess.run(
        [ffmpeg_bin, "-i", str(file_path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        shell=False,
    )
    out = proc.stdout or ""
    has_audio = "Audio:" in out
    if duration <= 0.0:
        m = _DURATION_RE.search(out)
        if m:
            h, mn, sec = int(m.group(1)), int(m.group(2)), float(m.group(3))
            duration = h * 3600 + mn * 60 + sec
    if width == 0 or height == 0:
        vm = _VIDEO_RE.search(out)
        if vm:
            width = int(vm.group(1))
            height = int(vm.group(2))
            if vm.group(3):
                fps = float(vm.group(3))

    return MediaProbe(
        duration_seconds=round(duration, 3),
        width=width,
        height=height,
        fps=round(fps, 3) if fps else 30.0,
        has_audio=has_audio,
        codec="h264" if width > 0 else "audio",
    )
