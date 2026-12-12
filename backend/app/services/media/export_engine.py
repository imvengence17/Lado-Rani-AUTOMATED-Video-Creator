"""Export Engine for generating editable project JSON and CMX3600 EDL files."""

import json
from pathlib import Path
from uuid import UUID

from app.schemas.editing_plan import EditingPlanSchema


class ExportEngine:
    """Exports editable project timelines in JSON and EDL formats."""

    def export_project_json(
        self,
        project_id: UUID,
        project_name: str,
        plan: EditingPlanSchema,
        dest_path: Path,
    ) -> int:
        payload = {
            "schema_version": "ladorani.project.v1",
            "project_id": str(project_id),
            "project_name": project_name,
            "editing_plan": plan.model_dump(),
        }
        content = json.dumps(payload, indent=2)
        dest_path.write_text(content, encoding="utf-8")
        return dest_path.stat().st_size

    def export_edl(self, project_name: str, plan: EditingPlanSchema, dest_path: Path) -> int:
        lines = [f"TITLE: {project_name}", "FCM: NON-DROP FRAME", ""]
        event_num = 1
        fps = plan.export_config.fps

        def to_tc(sec: float) -> str:
            total_frames = int(round(sec * fps))
            ff = total_frames % fps
            ss = (total_frames // fps) % 60
            mm = (total_frames // (fps * 60)) % 60
            hh = total_frames // (fps * 3600)
            return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"

        for track in plan.tracks:
            if track.track_type != "video":
                continue
            for clip in track.clips:
                lines.append(
                    f"{event_num:03d}  AX       V     C        "
                    f"{to_tc(clip.source_in)} {to_tc(clip.source_out)} "
                    f"{to_tc(clip.timeline_start)} {to_tc(clip.timeline_end)}"
                )
                lines.append(f"* FROM CLIP NAME: {clip.source_filename}")
                event_num += 1

        dest_path.write_text("\n".join(lines), encoding="utf-8")
        return dest_path.stat().st_size
