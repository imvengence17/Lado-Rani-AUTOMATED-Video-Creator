"""Real-time SSE and WebSocket job progress endpoints."""

import asyncio
import json
from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_owned_job, require_auth
from app.core.security import verify_api_token
from app.db.models import RenderingJob, User
from app.db.session import SessionLocal, get_db
from app.schemas.job import TERMINAL_JOB_STATUSES, JobStatus
from app.services.orchestrator.workflow import event_bus

router = APIRouter(tags=["events"])


@router.get("/api/jobs/{job_id}/events")
async def stream_job_events(
    job_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    job = get_owned_job(job_id, user, db)
    initial_payload = {
        "job_id": str(job.id),
        "status": job.status,
        "progress_percent": job.progress_percent,
        "message": job.current_stage_message,
    }

    async def event_generator():
        yield f"data: {json.dumps(initial_payload)}\n\n"
        if job.status in {s.value for s in TERMINAL_JOB_STATUSES}:
            return
        q = event_bus.subscribe(str(job_id))
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(msg)}\n\n"
                    if msg.get("status") in {s.value for s in TERMINAL_JOB_STATUSES}:
                        break
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            event_bus.unsubscribe(str(job_id), q)

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.websocket("/ws/jobs/{job_id}")
async def ws_job_events(websocket: WebSocket, job_id: UUID, token: str = "") -> None:
    if not verify_api_token(token):
        await websocket.close(code=4401)
        return

    await websocket.accept()
    db = SessionLocal()
    try:
        job = db.get(RenderingJob, job_id)
        if not job:
            await websocket.send_json({"error": "Job not found"})
            await websocket.close()
            return
        await websocket.send_json(
            {
                "job_id": str(job.id),
                "status": job.status,
                "progress_percent": job.progress_percent,
                "message": job.current_stage_message,
            }
        )
        if job.status in {s.value for s in TERMINAL_JOB_STATUSES}:
            await websocket.close()
            return
    finally:
        db.close()

    q = event_bus.subscribe(str(job_id))
    try:
        while True:
            msg = await q.get()
            await websocket.send_json(msg)
            if msg.get("status") in {s.value for s in TERMINAL_JOB_STATUSES}:
                break
    except WebSocketDisconnect:
        pass
    finally:
        event_bus.unsubscribe(str(job_id), q)
