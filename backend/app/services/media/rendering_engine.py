"""Background Rendering Engine using FFmpeg with CPU/optional GPU support and output validation."""

from pathlib import Path
from typing import Callable, Optional

from app.core.config import get_settings
from app.schemas.editing_plan import EditingPlanSchema
from app.services.media.editing_engine import EditingEngine, resolve_target_dimensions
from app.services.media.ffmpeg_utils import MediaProbe, probe_media, run_ffmpeg


class RenderingEngine:
    """Concatenates prepared segments, applies captions/audio mix, and validates output MP4."""

    def __init__(self) -> None:
        self.editing_engine = EditingEngine()
        self.settings = get_settings()

    def render(
        self,
        plan: EditingPlanSchema,
        segment_paths: list[Path],
        asset_paths: dict[str, Path],
        output_path: Path,
        temp_dir: Path,
        log_cb: Optional[Callable[[str], None]] = None,
    ) -> MediaProbe:
        if not segment_paths:
            raise ValueError("No segments to render.")

        concat_file = temp_dir / "concat_list.txt"
        concat_lines = [f"file '{p.resolve().as_posix()}'" for p in segment_paths]
        concat_file.write_text("\n".join(concat_lines), encoding="utf-8")

        merged_path = temp_dir / "merged_raw.mp4"
        rc, out = run_ffmpeg(
            ["-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(merged_path)]
        )
        if log_cb:
            log_cb(f"[concat] rc={rc}\n{out[-300:]}")
        if rc != 0 or not merged_path.exists():
            # Fallback: re-encode concat if stream parameters differed
            rc2, out2 = run_ffmpeg(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(concat_file),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "veryfast",
                    "-c:a",
                    "aac",
                    str(merged_path),
                ]
            )
            if log_cb:
                log_cb(f"[concat-reencode] rc={rc2}\n{out2[-300:]}")
            if rc2 != 0 or not merged_path.exists():
                raise RuntimeError(f"FFmpeg concat failed: {out2[-500:]}")

        _, target_h = resolve_target_dimensions(plan.export_config)
        caption_filters = self.editing_engine.build_caption_filters(plan, target_h)

        # Select video codec (CPU default; optional NVENC if enabled)
        vcodec = "libx265" if plan.export_config.codec == "h265" else "libx264"
        if self.settings.USE_GPU_ACCELERATION and plan.export_config.codec == "h264":
            vcodec = "h264_nvenc"

        args: list[str] = ["-i", str(merged_path)]

        # Optional BGM audio placement
        bgm_input_idx = None
        for placement in plan.audio_placements:
            if placement.media_asset_id and placement.media_asset_id in asset_paths:
                bgm_path = asset_paths[placement.media_asset_id]
                if bgm_path.exists():
                    args.extend(["-i", str(bgm_path)])
                    bgm_input_idx = 1
                    break

        if caption_filters:
            args.extend(["-vf", ",".join(caption_filters)])

        if bgm_input_idx is not None:
            args.extend(
                [
                    "-filter_complex",
                    "[0:a]volume=1.0[a0];[1:a]volume=0.35[a1];[a0][a1]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                    "-map",
                    "0:v",
                    "-map",
                    "[aout]",
                ]
            )

        args.extend(
            [
                "-c:v",
                vcodec,
                "-preset",
                "fast",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )

        rc_final, out_final = run_ffmpeg(args)
        if log_cb:
            log_cb(f"[final-render] rc={rc_final}\n{out_final[-500:]}")

        # If NVENC or drawtext fontconfig failed, fallback cleanly to CPU libx264 without drawtext
        if rc_final != 0 or not output_path.exists():
            fallback_args = [
                "-i",
                str(merged_path),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "20",
                "-c:a",
                "aac",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
            rc_fb, out_fb = run_ffmpeg(fallback_args)
            if log_cb:
                log_cb(f"[fallback-render] rc={rc_fb}\n{out_fb[-500:]}")
            if rc_fb != 0 or not output_path.exists():
                raise RuntimeError(f"Final FFmpeg render failed: {out_fb[-500:]}")

        return self.validate_output(output_path)

    def validate_output(self, output_path: Path) -> MediaProbe:
        if not output_path.exists() or output_path.stat().st_size == 0:
            raise RuntimeError("Rendered output MP4 is missing or empty.")
        probe = probe_media(output_path)
        if probe.width <= 0 or probe.height <= 0 or probe.duration_seconds <= 0:
            raise RuntimeError("Rendered MP4 failed stream validation.")
        return probe
