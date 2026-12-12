"""Project CRUD and editing plan endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_owned_project, require_auth
from app.core.rate_limit import enforce_rate_limit
from app.db.models import EditingPlan, Project, User
from app.db.session import get_db
from app.schemas.editing_plan import EditingPlanSchema
from app.schemas.project import ProjectCreate, ProjectDetailOut, ProjectOut, ProjectUpdate
from app.services.orchestrator.workflow import RecreationWorkflow

router = APIRouter(prefix="/api/projects", tags=["projects"], dependencies=[Depends(enforce_rate_limit)])


@router.get("", response_model=list[ProjectOut])
def list_projects(user: User = Depends(require_auth), db: Session = Depends(get_db)) -> list[Project]:
    return (
        db.query(Project)
        .filter(Project.user_id == user.id)
        .order_by(Project.updated_at.desc())
        .all()
    )


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> Project:
    project = Project(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        instructions=payload.instructions,
        aspect_ratio=payload.aspect_ratio,
        resolution=payload.resolution,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetailOut)
def get_project(
    project_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> Project:
    return get_owned_project(project_id, user, db)


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    project_id: UUID,
    payload: ProjectUpdate,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> Project:
    project = get_owned_project(project_id, user, db)
    for field, val in payload.model_dump(exclude_unset=True).items():
        setattr(project, field, val)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> None:
    project = get_owned_project(project_id, user, db)
    db.delete(project)
    db.commit()


@router.get("/{project_id}/editing-plan")
def get_editing_plan(
    project_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> dict:
    project = get_owned_project(project_id, user, db)
    plan = (
        db.query(EditingPlan)
        .filter(EditingPlan.project_id == project.id)
        .order_by(EditingPlan.version.desc())
        .first()
    )
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No editing plan found for project.")
    return {
        "id": str(plan.id),
        "project_id": str(plan.project_id),
        "version": plan.version,
        "summary": plan.summary,
        "is_approved": plan.is_approved,
        "plan": plan.plan_json,
    }


@router.put("/{project_id}/editing-plan")
def update_editing_plan(
    project_id: UUID,
    plan_payload: EditingPlanSchema,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> dict:
    project = get_owned_project(project_id, user, db)
    saved = RecreationWorkflow(db)._persist_editing_plan(project.id, plan_payload)
    return {
        "id": str(saved.id),
        "project_id": str(saved.project_id),
        "version": saved.version,
        "summary": saved.summary,
        "is_approved": saved.is_approved,
        "plan": saved.plan_json,
    }
