"""Job orchestration, status, cancellation, and result retrieval endpoints."""

from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_job, get_owned_project, require_auth
from app.core.config import get_settings
from app.core.rate_limit import enforce_rate_limit
from app.db.models import ExportedFile, JobEvent, Project, RenderingJob, User
from app.db.session import get_db
from app.schemas.job import JobOut, JobStatus, StartRecreationRequest, StartRenderRequest
from app.schemas.project import ExportedFileOut
from app.workers.tasks import execute_recreation_sync, execute_render_sync, run_recreation_task, run_render_task

router = APIRouter(prefix="/api", tags=["jobs"], dependencies=[Depends(enforce_rate_limit)])


@router.get("/jobs", response_model=list[JobOut])
def list_jobs(user: User = Depends(require_auth), db: Session = Depends(get_db)) -> list[RenderingJob]:
    return (
        db.query(RenderingJob)
        .filter(RenderingJob.user_id == user.id)
        .order_by(RenderingJob.created_at.desc())
        .all()
    )


@router.post("/jobs/recreation", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def start_recreation(
    payload: StartRecreationRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> RenderingJob:
    if payload.project_id:
        project = get_owned_project(payload.project_id, user, db)
    else:
        project = Project(
            user_id=user.id,
            name=payload.project_name or "Untitled Recreation",
            instructions=payload.instructions,
            aspect_ratio=payload.export_config.aspect_ratio,
            resolution=payload.export_config.resolution,
        )
        db.add(project)
        db.commit()
        db.refresh(project)

    if payload.instructions:
        project.instructions = payload.instructions
    project.status = "PROCESSING"

    job = RenderingJob(
        project_id=project.id,
        user_id=user.id,
        job_type="recreation",
        status=JobStatus.QUEUED.value,
        progress_percent=0.0,
        current_stage_message="Queued for autonomous recreation",
    )
    db.add(job)
    db.flush()
    db.add(
        JobEvent(
            job_id=job.id,
            status=JobStatus.QUEUED.value,
            progress_percent=0.0,
            message="Queued for autonomous recreation",
        )
    )
    db.commit()
    db.refresh(job)

    settings = get_settings()
    cfg_dict = payload.export_config.model_dump()
    if settings.CELERY_TASK_ALWAYS_EAGER:
        background_tasks.add_task(execute_recreation_sync, str(job.id), cfg_dict)
    else:
        task = run_recreation_task.delay(str(job.id), cfg_dict)
        job.celery_task_id = task.id
        db.commit()

    return job


@router.post("/projects/{project_id}/render", response_model=JobOut, status_code=status.HTTP_202_ACCEPTED)
def start_render(
    project_id: UUID,
    payload: StartRenderRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> RenderingJob:
    project = get_owned_project(project_id, user, db)
    job = RenderingJob(
        project_id=project.id,
        user_id=user.id,
        job_type="render_only",
        status=JobStatus.QUEUED.value,
        progress_percent=0.0,
        current_stage_message="Queued for FFmpeg rendering",
    )
    db.add(job)
    db.flush()
    db.add(
        JobEvent(
            job_id=job.id,
            status=JobStatus.QUEUED.value,
            progress_percent=0.0,
            message="Queued for FFmpeg rendering",
        )
    )
    db.commit()
    db.refresh(job)

    settings = get_settings()
    cfg_dict = payload.export_config.model_dump()
    if settings.CELERY_TASK_ALWAYS_EAGER:
        background_tasks.add_task(execute_render_sync, str(job.id), cfg_dict)
    else:
        task = run_render_task.delay(str(job.id), cfg_dict)
        job.celery_task_id = task.id
        db.commit()

    return job


@router.get("/jobs/{job_id}", response_model=JobOut)
def get_job_status(
    job_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> RenderingJob:
    return get_owned_job(job_id, user, db)


@router.post("/jobs/{job_id}/cancel", response_model=JobOut)
def cancel_job(
    job_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> RenderingJob:
    job = get_owned_job(job_id, user, db)
    if job.status in (JobStatus.COMPLETED.value, JobStatus.FAILED.value, JobStatus.CANCELLED.value):
        return job
    job.cancel_requested = True
    if job.status == JobStatus.QUEUED.value:
        job.status = JobStatus.CANCELLED.value
        job.current_stage_message = "Cancelled while queued."
    db.commit()
    db.refresh(job)
    return job


@router.get("/jobs/{job_id}/result")
def get_job_result(
    job_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> dict:
    job = get_owned_job(job_id, user, db)
    if job.status != JobStatus.COMPLETED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Job is not completed yet (current status: {job.status}).",
        )
    exports = db.query(ExportedFile).filter(ExportedFile.job_id == job.id).all()
    return {
        "job_id": str(job.id),
        "project_id": str(job.project_id),
        "status": job.status,
        "exports": [ExportedFileOut.model_validate(e).model_dump() for e in exports],
    }
