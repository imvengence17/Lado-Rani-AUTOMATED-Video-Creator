"""Deterministic FFmpeg Editing Engine that executes validated EditingPlanSchema operations."""

from pathlib import Path
from typing import Callable, Optional

from app.schemas.editing_plan import ClipOperation, EditingPlanSchema, ExportConfiguration
from app.services.media.ffmpeg_utils import probe_media, run_ffmpeg


RESOLUTION_DIMS: dict[tuple[str, str], tuple[int, int]] = {
    ("9:16", "720p"): (720, 1280),
    ("9:16", "1080p"): (1080, 1920),
    ("9:16", "4k"): (2160, 3840),
    ("16:9", "720p"): (1280, 720),
    ("16:9", "1080p"): (1920, 1080),
    ("16:9", "4k"): (3840, 2160),
    ("1:1", "720p"): (720, 720),
    ("1:1", "1080p"): (1080, 1080),
    ("1:1", "4k"): (2160, 2160),
}


def resolve_target_dimensions(export_cfg: ExportConfiguration) -> tuple[int, int]:
    return RESOLUTION_DIMS.get((export_cfg.aspect_ratio, export_cfg.resolution), (1080, 1920))


def _sanitize_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )


class EditingEngine:
    """Prepares trimmed, aspect-ratio-fitted, color-graded, speed-adjusted intermediate clips."""

    def prepare_segments(
        self,
        plan: EditingPlanSchema,
        asset_paths: dict[str, Path],
        temp_dir: Path,
        log_cb: Optional[Callable[[str], None]] = None,
    ) -> list[Path]:
        target_w, target_h = resolve_target_dimensions(plan.export_config)
        fps = plan.export_config.fps

        video_tracks = [t for t in plan.tracks if t.track_type == "video" and not t.is_muted]
        if not video_tracks:
            raise ValueError("EditingPlan has no active video tracks.")

        primary_track = sorted(video_tracks, key=lambda t: t.track_index)[0]
        if not primary_track.clips:
            raise ValueError("Primary video track contains no clips.")

        segment_paths: list[Path] = []
        for idx, clip in enumerate(sorted(primary_track.clips, key=lambda c: c.timeline_start)):
            src = asset_paths.get(clip.media_asset_id)
            if src is None or not src.exists():
                raise FileNotFoundError(f"Media asset {clip.media_asset_id} not found on disk.")

            seg_path = temp_dir / f"seg_{idx:03d}.mp4"
            self._process_single_clip(
                clip=clip,
                src_path=src,
                out_path=seg_path,
                target_w=target_w,
                target_h=target_h,
                fps=fps,
                log_cb=log_cb,
            )
            segment_paths.append(seg_path)

        return segment_paths

    def _process_single_clip(
        self,
        clip: ClipOperation,
        src_path: Path,
        out_path: Path,
        target_w: int,
        target_h: int,
        fps: int,
        log_cb: Optional[Callable[[str], None]] = None,
    ) -> None:
        probe = probe_media(src_path)
        trim_duration = max(clip.source_out - clip.source_in, 0.2)

        vf_parts: list[str] = []
        # Aspect-ratio fill + center crop
        if clip.crop.mode == "fit_pad":
            vf_parts.append(
                f"scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2:black"
            )
        else:
            vf_parts.append(
                f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase,"
                f"crop={target_w}:{target_h}"
            )

        if clip.zoom_factor > 1.01:
            zw = int(target_w * clip.zoom_factor)
            zh = int(target_h * clip.zoom_factor)
            vf_parts.append(f"scale={zw}:{zh},crop={target_w}:{target_h}")

        if abs(clip.speed - 1.0) > 0.01:
            vf_parts.append(f"setpts=PTS/{clip.speed:.3f}")

        c = clip.color
        if any(abs(v - d) > 0.01 for v, d in [(c.brightness, 0.0), (c.contrast, 1.0), (c.saturation, 1.0), (c.gamma, 1.0)]):
            vf_parts.append(
                f"eq=brightness={c.brightness:.3f}:contrast={c.contrast:.3f}:saturation={c.saturation:.3f}:gamma={c.gamma:.3f}"
            )

        vf_parts.append(f"fps={fps},format=yuv420p")

        args: list[str] = [
            "-ss",
            f"{clip.source_in:.3f}",
            "-t",
            f"{trim_duration:.3f}",
            "-i",
            str(src_path),
            "-vf",
            ",".join(vf_parts),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "20",
        ]

        if probe.has_audio:
            af_parts = [f"volume={clip.volume:.3f}"]
            if abs(clip.speed - 1.0) > 0.01 and 0.5 <= clip.speed <= 2.0:
                af_parts.append(f"atempo={clip.speed:.3f}")
            args.extend(["-af", ",".join(af_parts), "-c:a", "aac", "-ar", "44100", "-ac", "2"])
        else:
            # Generate silent stereo audio so concat stays uniform
            args.extend(["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100", "-shortest", "-c:a", "aac"])

        args.append(str(out_path))
        rc, out = run_ffmpeg(args)
        if log_cb:
            log_cb(f"[segment {clip.clip_id}] rc={rc}\n{out[-400:]}")
        if rc != 0 or not out_path.exists():
            raise RuntimeError(f"FFmpeg failed preparing segment {clip.clip_id}: {out[-500:]}")

    def build_caption_filters(self, plan: EditingPlanSchema, target_h: int) -> list[str]:
        filters: list[str] = []
        for cap in plan.captions:
            safe_txt = _sanitize_drawtext(cap.text)
            y_expr = "h-text_h-120" if cap.position == "bottom_center" else ("120" if cap.position == "top_center" else "(h-text_h)/2")
            filters.append(
                f"drawtext=text='{safe_txt}':fontcolor={cap.color}:fontsize={cap.font_size}:"
                f"x=(w-text_w)/2:y={y_expr}:box=1:boxcolor=black@0.55:boxborderw=10:"
                f"enable='between(t,{cap.start_time:.3f},{cap.end_time:.3f})'"
            )
        if plan.export_config.watermark_text:
            wm = _sanitize_drawtext(plan.export_config.watermark_text)
            filters.append(
                f"drawtext=text='{wm}':fontcolor=white@0.6:fontsize=22:x=w-text_w-24:y=24"
            )
        return filters
