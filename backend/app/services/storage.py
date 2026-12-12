"""Safe storage service for uploads, references, exports, and isolated temp workspaces."""

import shutil
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings
from app.core.security import safe_join, sanitize_filename, validate_media_extension


class StorageService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.root = self.settings.storage_path
        for sub in ("uploads", "references", "exports", "temp"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)

    def resolve_key(self, storage_key: str) -> Path:
        return safe_join(self.root, storage_key)

    async def save_upload(
        self,
        file: UploadFile,
        project_id: uuid.UUID,
        category: str = "uploads",
        allow_audio: bool = True,
    ) -> tuple[str, Path, int, str]:
        if not file.filename:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing filename.")

        allowed = list(self.settings.video_extensions)
        if allow_audio:
            allowed.extend(self.settings.audio_extensions)
        validate_media_extension(file.filename, allowed)

        safe_name = sanitize_filename(file.filename)
        unique_name = f"{uuid.uuid4().hex}_{safe_name}"
        storage_key = f"{category}/{project_id}/{unique_name}"
        dest = safe_join(self.root, storage_key)
        dest.parent.mkdir(parents=True, exist_ok=True)

        total_bytes = 0
        max_bytes = self.settings.max_upload_bytes
        with dest.open("wb") as out:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_bytes += len(chunk)
                if total_bytes > max_bytes:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"File exceeds max upload limit of {self.settings.MAX_UPLOAD_MB} MB.",
                    )
                out.write(chunk)

        return storage_key, dest, total_bytes, file.filename

    def copy_local_file(self, src_path: Path, project_id: uuid.UUID, category: str = "uploads") -> tuple[str, Path, int]:
        safe_name = sanitize_filename(src_path.name)
        unique_name = f"{uuid.uuid4().hex}_{safe_name}"
        storage_key = f"{category}/{project_id}/{unique_name}"
        dest = safe_join(self.root, storage_key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_path, dest)
        return storage_key, dest, dest.stat().st_size

    def allocate_export_path(self, project_id: uuid.UUID, filename: str) -> tuple[str, Path]:
        safe_name = sanitize_filename(filename)
        storage_key = f"exports/{project_id}/{uuid.uuid4().hex}_{safe_name}"
        dest = safe_join(self.root, storage_key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        return storage_key, dest

    def create_temp_dir(self, job_id: uuid.UUID) -> Path:
        temp_dir = safe_join(self.root, f"temp/{job_id}")
        temp_dir.mkdir(parents=True, exist_ok=True)
        return temp_dir

    def cleanup_temp_dir(self, temp_dir: Path) -> None:
        resolved = temp_dir.resolve()
        temp_root = (self.root / "temp").resolve()
        if temp_root in resolved.parents and resolved.exists():
            shutil.rmtree(resolved, ignore_errors=True)
