"""Explicit state-machine workflow orchestrator for LADO RANI recreation and render jobs."""

import asyncio
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import (
    EditingPlan,
    ExportedFile,
    JobEvent,
    MediaAsset,
    Project,
    ReferenceVideo,
    RenderingJob,
    TimelineClip,
    TimelineTrack,
)
from app.schemas.editing_plan import EditingPlanSchema, ExportConfiguration
from app.schemas.job import JobStatus
from app.services.ai_providers.manager import AIProviderManager
from app.services.media.audio_analyzer import AudioAnalyzer
from app.services.media.editing_engine import EditingEngine
from app.services.media.export_engine import ExportEngine
from app.services.media.footage_analyzer import FootageAnalyzer
from app.services.media.reference_analyzer import ReferenceAnalyzer
from app.services.media.rendering_engine import RenderingEngine
from app.services.orchestrator.planner import EditingPlanner
from app.services.storage import StorageService

logger = get_logger(__name__)


class JobEventBus:
    """In-process pub/sub for SSE & WebSocket live job progress."""

    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue[dict[str, Any]]]] = defaultdict(set)

    def subscribe(self, job_id: str) -> asyncio.Queue[dict[str, Any]]:
        q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        self._subscribers[job_id].add(q)
        return q

    def unsubscribe(self, job_id: str, q: asyncio.Queue[dict[str, Any]]) -> None:
        self._subscribers[job_id].discard(q)

    def publish(self, job_id: str, payload: dict[str, Any]) -> None:
        for q in list(self._subscribers.get(job_id, set())):
            try:
                q.put_nowait(payload)
            except Exception:
                pass


event_bus = JobEventBus()


class RecreationWorkflow:
    """Executes the full LADO RANI state machine synchronously inside a worker task."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.storage = StorageService()
        self.ai_manager = AIProviderManager(db=db)
        self.ref_analyzer = ReferenceAnalyzer()
        self.audio_analyzer = AudioAnalyzer()
        self.footage_analyzer = FootageAnalyzer()
        self.planner = EditingPlanner(ai_manager=self.ai_manager)
        self.editing_engine = EditingEngine()
        self.rendering_engine = RenderingEngine()
        self.export_engine = ExportEngine()

    def _transition(self, job: RenderingJob, status: JobStatus, progress: float, message: str) -> None:
        job.status = status.value
        job.progress_percent = round(progress, 1)
        job.current_stage_message = message
        if status in (JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED):
            job.completed_at = datetime.now(timezone.utc)
        ev = JobEvent(
            job_id=job.id,
            status=status.value,
            progress_percent=round(progress, 1),
            message=message,
            payload_json={"status": status.value, "progress": round(progress, 1)},
        )
        self.db.add(ev)
        self.db.commit()
        self.db.refresh(job)
        event_bus.publish(
            str(job.id),
            {
                "job_id": str(job.id),
                "status": status.value,
                "progress_percent": round(progress, 1),
                "message": message,
            },
        )

    def _check_cancelled(self, job: RenderingJob) -> bool:
        self.db.refresh(job)
        if job.cancel_requested:
            self._transition(job, JobStatus.CANCELLED, job.progress_percent, "Cancelled by user.")
            return True
        return False

    def run_recreation(self, job_id: UUID, export_config: Optional[ExportConfiguration] = None) -> None:
        job = self.db.get(RenderingJob, job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found.")
        project = self.db.get(Project, job.project_id)
        if not project:
            raise ValueError(f"Project {job.project_id} not found.")

        temp_dir = self.storage.create_temp_dir(job.id)
        logs: list[str] = []
        try:
            # 1. ANALYSING_REFERENCE
            if self._check_cancelled(job):
                return
            self._transition(job, JobStatus.ANALYSING_REFERENCE, 10.0, "Analysing reference video...")
            ref_video = (
                self.db.query(ReferenceVideo)
                .filter(ReferenceVideo.project_id == project.id)
                .order_by(ReferenceVideo.created_at.desc())
                .first()
            )
            ref_report: dict[str, Any] = {}
            audio_report: dict[str, Any] = {}
            if ref_video and ref_video.storage_key:
                ref_path = self.storage.resolve_key(ref_video.storage_key)
                ref_report = self.ref_analyzer.analyze(ref_path, ai_manager=self.ai_manager)
                ref_video.analysis_report = ref_report
                tech = ref_report.get("technical", {})
                ref_video.duration_seconds = float(tech.get("duration_seconds", 0.0))
                ref_video.width = int(tech.get("width", 0))
                ref_video.height = int(tech.get("height", 0))
                ref_video.fps = float(tech.get("fps", 0.0))
                self.db.commit()

                # 2. ANALYSING_AUDIO
                if self._check_cancelled(job):
                    return
                self._transition(job, JobStatus.ANALYSING_AUDIO, 25.0, "Analysing reference audio and beats...")
                audio_report = self.audio_analyzer.analyze(ref_path, temp_dir)
                ref_video.audio_report = audio_report
                self.db.commit()
            else:
                self._transition(job, JobStatus.ANALYSING_AUDIO, 25.0, "No reference file uploaded; using project defaults.")

            # 3. ANALYSING_FOOTAGE
            if self._check_cancelled(job):
                return
            self._transition(job, JobStatus.ANALYSING_FOOTAGE, 40.0, "Analysing uploaded source clips...")
            assets = self.db.query(MediaAsset).filter(MediaAsset.project_id == project.id).all()
            if not assets:
                raise ValueError("No source media assets found for project.")

            asset_paths: dict[str, Path] = {}
            footage_items: list[dict[str, Any]] = []
            for asset in assets:
                p = self.storage.resolve_key(asset.storage_key)
                asset_paths[str(asset.id)] = p
                analysis = self.footage_analyzer.analyze_clip(p, asset.original_filename)
                asset.analysis_json = analysis
                asset.duration_seconds = float(analysis.get("duration_seconds", asset.duration_seconds))
                asset.width = int(analysis.get("width", asset.width))
                asset.height = int(analysis.get("height", asset.height))
                asset.fps = float(analysis.get("fps", asset.fps))
                analysis["media_asset_id"] = str(asset.id)
                footage_items.append(analysis)
            self.db.commit()

            # 4. GENERATING_EDIT_PLAN
            if self._check_cancelled(job):
                return
            self._transition(job, JobStatus.GENERATING_EDIT_PLAN, 55.0, "Generating structured AI editing plan...")
            cfg = export_config or ExportConfiguration(
                aspect_ratio=project.aspect_ratio,  # type: ignore[arg-type]
                resolution=project.resolution,  # type: ignore[arg-type]
            )
            plan_schema = self.planner.generate_plan(
                instructions=project.instructions,
                reference_report=ref_report,
                audio_report=audio_report,
                footage_items=footage_items,
                export_config=cfg,
            )
            self._persist_editing_plan(project.id, plan_schema)

            # 5-7. EDITING -> RENDERING -> QUALITY_CHECK -> COMPLETED
            self._execute_render_pipeline(job, project, plan_schema, asset_paths, temp_dir, logs)

        except Exception as exc:
            logger.exception("Recreation workflow failed for job %s", job_id)
            job.error_message = str(exc)
            job.render_logs = "\n".join(logs)
            self._transition(job, JobStatus.FAILED, job.progress_percent, f"Failed: {str(exc)[:180]}")
        finally:
            self.storage.cleanup_temp_dir(temp_dir)

    def run_render_only(self, job_id: UUID, export_config: Optional[ExportConfiguration] = None) -> None:
        job = self.db.get(RenderingJob, job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found.")
        project = self.db.get(Project, job.project_id)
        if not project:
            raise ValueError(f"Project {job.project_id} not found.")

        latest_plan = (
            self.db.query(EditingPlan)
            .filter(EditingPlan.project_id == project.id)
            .order_by(EditingPlan.version.desc())
            .first()
        )
        if not latest_plan:
            raise ValueError("No editing plan exists for this project.")

        plan_schema = EditingPlanSchema.model_validate(latest_plan.plan_json)
        if export_config is not None:
            plan_schema.export_config = export_config

        assets = self.db.query(MediaAsset).filter(MediaAsset.project_id == project.id).all()
        asset_paths = {str(a.id): self.storage.resolve_key(a.storage_key) for a in assets}
        temp_dir = self.storage.create_temp_dir(job.id)
        logs: list[str] = []
        try:
            self._execute_render_pipeline(job, project, plan_schema, asset_paths, temp_dir, logs)
        except Exception as exc:
            logger.exception("Render-only workflow failed for job %s", job_id)
            job.error_message = str(exc)
            job.render_logs = "\n".join(logs)
            self._transition(job, JobStatus.FAILED, job.progress_percent, f"Failed: {str(exc)[:180]}")
        finally:
            self.storage.cleanup_temp_dir(temp_dir)

    def _execute_render_pipeline(
        self,
        job: RenderingJob,
        project: Project,
        plan_schema: EditingPlanSchema,
        asset_paths: dict[str, Path],
        temp_dir: Path,
        logs: list[str],
    ) -> None:
        if self._check_cancelled(job):
            return
        self._transition(job, JobStatus.EDITING, 68.0, "Trimming and preparing timeline clips...")
        segments = self.editing_engine.prepare_segments(
            plan=plan_schema,
            asset_paths=asset_paths,
            temp_dir=temp_dir,
            log_cb=logs.append,
        )

        if self._check_cancelled(job):
            return
        self._transition(job, JobStatus.RENDERING, 82.0, "Rendering final MP4 via FFmpeg...")
        out_filename = f"{project.name.replace(' ', '_')}_render.mp4"
        out_key, out_path = self.storage.allocate_export_path(project.id, out_filename)
        probe = self.rendering_engine.render(
            plan=plan_schema,
            segment_paths=segments,
            asset_paths=asset_paths,
            output_path=out_path,
            temp_dir=temp_dir,
            log_cb=logs.append,
        )

        if self._check_cancelled(job):
            return
        self._transition(job, JobStatus.QUALITY_CHECK, 94.0, "Validating rendered MP4 stream and exporting project files...")

        mp4_export = ExportedFile(
            project_id=project.id,
            job_id=job.id,
            export_type="mp4",
            filename=out_path.name,
            storage_key=out_key,
            codec=plan_schema.export_config.codec,
            resolution=plan_schema.export_config.resolution,
            aspect_ratio=plan_schema.export_config.aspect_ratio,
            duration_seconds=probe.duration_seconds,
            size_bytes=out_path.stat().st_size,
            validated=True,
        )
        self.db.add(mp4_export)

        # Also export editable project JSON
        json_key, json_path = self.storage.allocate_export_path(project.id, f"{project.name}_project.json")
        json_size = self.export_engine.export_project_json(project.id, project.name, plan_schema, json_path)
        self.db.add(
            ExportedFile(
                project_id=project.id,
                job_id=job.id,
                export_type="project_json",
                filename=json_path.name,
                storage_key=json_key,
                codec="json",
                resolution=plan_schema.export_config.resolution,
                aspect_ratio=plan_schema.export_config.aspect_ratio,
                duration_seconds=probe.duration_seconds,
                size_bytes=json_size,
                validated=True,
            )
        )

        project.status = "COMPLETED"
        job.render_logs = "\n".join(logs)
        self._transition(job, JobStatus.COMPLETED, 100.0, "Recreation and MP4 render completed.")

    def _persist_editing_plan(self, project_id: UUID, plan_schema: EditingPlanSchema) -> EditingPlan:
        latest = (
            self.db.query(EditingPlan)
            .filter(EditingPlan.project_id == project_id)
            .order_by(EditingPlan.version.desc())
            .first()
        )
        next_ver = (latest.version + 1) if latest else 1
        plan_row = EditingPlan(
            project_id=project_id,
            version=next_ver,
            summary=plan_schema.summary,
            plan_json=plan_schema.model_dump(),
            is_approved=True,
        )
        self.db.add(plan_row)
        self.db.flush()

        for track in plan_schema.tracks:
            tr_row = TimelineTrack(
                editing_plan_id=plan_row.id,
                track_index=track.track_index,
                track_type=track.track_type,
                name=track.name,
            )
            self.db.add(tr_row)
            self.db.flush()
            for clip in track.clips:
                self.db.add(
                    TimelineClip(
                        track_id=tr_row.id,
                        media_asset_id=UUID(clip.media_asset_id),
                        label=clip.source_filename,
                        source_in=clip.source_in,
                        source_out=clip.source_out,
                        timeline_start=clip.timeline_start,
                        timeline_end=clip.timeline_end,
                        speed=clip.speed,
                        transition_in=clip.transition_in,
                    )
                )
        self.db.commit()
        return plan_row
