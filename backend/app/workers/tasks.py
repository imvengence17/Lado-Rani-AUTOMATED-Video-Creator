"""Celery background tasks for autonomous recreation and rendering."""

from typing import Optional
from uuid import UUID

from app.db.session import SessionLocal
from app.schemas.editing_plan import ExportConfiguration
from app.services.orchestrator.workflow import RecreationWorkflow
from app.workers.celery_app import celery_app


def execute_recreation_sync(job_id_str: str, export_config_dict: Optional[dict] = None) -> None:
    db = SessionLocal()
    try:
        cfg = ExportConfiguration.model_validate(export_config_dict) if export_config_dict else None
        RecreationWorkflow(db).run_recreation(UUID(job_id_str), export_config=cfg)
    finally:
        db.close()


def execute_render_sync(job_id_str: str, export_config_dict: Optional[dict] = None) -> None:
    db = SessionLocal()
    try:
        cfg = ExportConfiguration.model_validate(export_config_dict) if export_config_dict else None
        RecreationWorkflow(db).run_render_only(UUID(job_id_str), export_config=cfg)
    finally:
        db.close()


@celery_app.task(name="ladorani.run_recreation")
def run_recreation_task(job_id_str: str, export_config_dict: Optional[dict] = None) -> str:
    execute_recreation_sync(job_id_str, export_config_dict)
    return job_id_str


@celery_app.task(name="ladorani.run_render")
def run_render_task(job_id_str: str, export_config_dict: Optional[dict] = None) -> str:
    execute_render_sync(job_id_str, export_config_dict)
    return job_id_str
