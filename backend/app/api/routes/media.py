"""Media upload, reference analysis, and safe export download endpoints."""

import mimetypes
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project, require_auth
from app.core.rate_limit import enforce_rate_limit
from app.db.models import ExportedFile, MediaAsset, ReferenceVideo, User
from app.db.session import get_db
from app.schemas.project import MediaAssetOut, ReferenceUrlRequest, ReferenceVideoOut
from app.services.media.ffmpeg_utils import probe_media
from app.services.media.footage_analyzer import FootageAnalyzer
from app.services.media.reference_analyzer import ReferenceAnalyzer
from app.services.storage import StorageService

router = APIRouter(prefix="/api", tags=["media"], dependencies=[Depends(enforce_rate_limit)])


@router.post("/projects/{project_id}/media", response_model=MediaAssetOut, status_code=status.HTTP_201_CREATED)
async def upload_media_asset(
    project_id: UUID,
    file: UploadFile = File(...),
    asset_type: str = Form(default="source_clip"),
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> MediaAsset:
    project = get_owned_project(project_id, user, db)
    storage = StorageService()
    storage_key, dest, size_bytes, orig_name = await storage.save_upload(file, project.id, category="uploads")

    probe = probe_media(dest)
    analysis = FootageAnalyzer().analyze_clip(dest, orig_name)
    mime = file.content_type or mimetypes.guess_type(orig_name)[0] or "video/mp4"

    asset = MediaAsset(
        project_id=project.id,
        asset_type=asset_type,
        original_filename=orig_name,
        storage_key=storage_key,
        mime_type=mime,
        size_bytes=size_bytes,
        duration_seconds=probe.duration_seconds,
        width=probe.width,
        height=probe.height,
        fps=probe.fps,
        analysis_json=analysis,
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


@router.post("/projects/{project_id}/reference/upload", response_model=ReferenceVideoOut, status_code=status.HTTP_201_CREATED)
async def upload_reference_video(
    project_id: UUID,
    file: UploadFile = File(...),
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> ReferenceVideo:
    project = get_owned_project(project_id, user, db)
    storage = StorageService()
    storage_key, dest, _, orig_name = await storage.save_upload(
        file, project.id, category="references", allow_audio=False
    )
    report = ReferenceAnalyzer().analyze(dest)
    tech = report.get("technical", {})

    ref = ReferenceVideo(
        project_id=project.id,
        source_type="upload",
        original_filename=orig_name,
        storage_key=storage_key,
        duration_seconds=float(tech.get("duration_seconds", 0.0)),
        width=int(tech.get("width", 0)),
        height=int(tech.get("height", 0)),
        fps=float(tech.get("fps", 0.0)),
        analysis_report=report,
        audio_report={},
    )
    db.add(ref)
    db.commit()
    db.refresh(ref)
    return ref


@router.post("/projects/{project_id}/reference/url", response_model=ReferenceVideoOut, status_code=status.HTTP_201_CREATED)
def register_reference_url(
    project_id: UUID,
    payload: ReferenceUrlRequest,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> ReferenceVideo:
    project = get_owned_project(project_id, user, db)
    if not payload.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reference URL must start with http:// or https://")

    ref = ReferenceVideo(
        project_id=project.id,
        source_type="url",
        source_url=payload.url,
        analysis_report={
            "source_url": payload.url,
            "note": "URL registered. If remote download is restricted, upload the reference file directly.",
        },
        audio_report={},
    )
    db.add(ref)
    db.commit()
    db.refresh(ref)
    return ref


@router.get("/exports/{export_id}/download")
def download_export(
    export_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> FileResponse:
    export = db.get(ExportedFile, export_id)
    if not export:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export not found.")
    get_owned_project(export.project_id, user, db)
    path = StorageService().resolve_key(export.storage_key)
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export file missing on storage.")
    media_type = "video/mp4" if export.export_type == "mp4" else "application/json"
    return FileResponse(path=path, filename=export.filename, media_type=media_type)


@router.delete("/exports/{export_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_export(
    export_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> None:
    export = db.get(ExportedFile, export_id)
    if not export:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Export not found.")
    get_owned_project(export.project_id, user, db)
    path = StorageService().resolve_key(export.storage_key)
    path.unlink(missing_ok=True)
    db.delete(export)
    db.commit()
