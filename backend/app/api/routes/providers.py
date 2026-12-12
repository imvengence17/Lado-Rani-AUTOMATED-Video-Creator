"""AI Provider management endpoints with encrypted credential storage."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_auth
from app.core.rate_limit import enforce_rate_limit
from app.core.security import decrypt_secret, encrypt_secret, mask_secret
from app.db.models import AIProvider, ProviderUsage, User
from app.db.session import get_db
from app.schemas.provider import AIProviderCreate, AIProviderOut, ProviderUsageOut
from app.services.ai_providers.manager import AIProviderManager

router = APIRouter(prefix="/api/providers", tags=["providers"], dependencies=[Depends(enforce_rate_limit)])


def _to_out(row: AIProvider) -> AIProviderOut:
    raw = decrypt_secret(row.encrypted_api_key) if row.encrypted_api_key else ""
    return AIProviderOut(
        id=row.id,
        name=row.name,
        display_name=row.display_name,
        base_url=row.base_url,
        has_api_key=bool(raw),
        masked_api_key=mask_secret(raw) if raw else "",
        default_model=row.default_model,
        is_default=row.is_default,
        is_fallback=row.is_fallback,
        is_enabled=row.is_enabled,
        last_test_status=row.last_test_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


@router.get("", response_model=list[AIProviderOut])
def list_providers(user: User = Depends(require_auth), db: Session = Depends(get_db)) -> list[AIProviderOut]:
    rows = db.query(AIProvider).order_by(AIProvider.name.asc()).all()
    return [_to_out(r) for r in rows]


@router.post("", response_model=AIProviderOut, status_code=status.HTTP_201_CREATED)
def upsert_provider(
    payload: AIProviderCreate,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> AIProviderOut:
    if payload.is_default:
        db.query(AIProvider).update({AIProvider.is_default: False})
    if payload.is_fallback:
        db.query(AIProvider).update({AIProvider.is_fallback: False})

    row = db.query(AIProvider).filter(AIProvider.name == payload.name).first()
    if row is None:
        row = AIProvider(
            name=payload.name,
            display_name=payload.display_name,
            base_url=payload.base_url,
            encrypted_api_key=encrypt_secret(payload.api_key or ""),
            default_model=payload.default_model,
            is_default=payload.is_default,
            is_fallback=payload.is_fallback,
            is_enabled=payload.is_enabled,
        )
        db.add(row)
    else:
        row.display_name = payload.display_name
        row.base_url = payload.base_url
        if payload.api_key:
            row.encrypted_api_key = encrypt_secret(payload.api_key)
        row.default_model = payload.default_model
        row.is_default = payload.is_default
        row.is_fallback = payload.is_fallback
        row.is_enabled = payload.is_enabled

    db.commit()
    db.refresh(row)
    return _to_out(row)


@router.post("/{provider_id}/test")
def test_provider(
    provider_id: UUID,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> dict:
    row = db.get(AIProvider, provider_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Provider not found.")
    adapter = AIProviderManager(db=db).build_adapter(provider_row=row)
    ok, msg = adapter.test_connection()
    row.last_test_status = "connected" if ok else "failed"
    db.commit()
    return {"provider": row.name, "connected": ok, "message": msg}


@router.get("/usage", response_model=list[ProviderUsageOut])
def list_provider_usage(
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> list[ProviderUsage]:
    return db.query(ProviderUsage).order_by(ProviderUsage.created_at.desc()).limit(100).all()
