"""FastAPI dependencies for authentication, authorization, and DB access."""

from typing import Optional
from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_api_token
from app.db.models import Project, RenderingJob, User
from app.db.session import get_db

DEFAULT_STUDIO_EMAIL = "studio@ladorani.local"


def get_or_create_default_user(db: Session) -> User:
    user = db.query(User).filter(User.email == DEFAULT_STUDIO_EMAIL).first()
    if not user:
        user = User(
            email=DEFAULT_STUDIO_EMAIL,
            name="LADO RANI Studio User",
            password_hash=hash_password("studio-local-password"),
            is_active=True,
        )
        db.add(user)
        try:
            db.commit()
            db.refresh(user)
        except IntegrityError:
            db.rollback()
            user = db.query(User).filter(User.email == DEFAULT_STUDIO_EMAIL).first()
            assert user is not None
    return user


def require_auth(
    authorization: Optional[str] = Header(default=None),
    x_api_token: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    token = ""
    if x_api_token:
        token = x_api_token
    elif authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    if not verify_api_token(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API token.",
        )
    return get_or_create_default_user(db)


def get_owned_project(project_id: UUID, user: User, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project or project.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found.")
    return project


def get_owned_job(job_id: UUID, user: User, db: Session) -> RenderingJob:
    job = db.get(RenderingJob, job_id)
    if not job or job.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")
    return job
