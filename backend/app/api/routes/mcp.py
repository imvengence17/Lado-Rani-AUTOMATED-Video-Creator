"""MCP status and connection telemetry endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import require_auth
from app.db.models import MCPConnection, User
from app.db.session import get_db

router = APIRouter(prefix="/api/mcp", tags=["mcp"])

MCP_TOOL_NAMES = [
    "ladorani_start_recreation",
    "ladorani_analyze_reference",
    "ladorani_upload_media",
    "ladorani_get_job_status",
    "ladorani_get_editing_plan",
    "ladorani_update_editing_plan",
    "ladorani_start_render",
    "ladorani_cancel_job",
    "ladorani_get_result",
    "ladorani_list_projects",
    "ladorani_get_project",
    "ladorani_open_project",
]


class MCPHeartbeat(BaseModel):
    client_name: str
    transport: str = "stdio"
    last_tool_called: str | None = None


@router.get("/status")
def get_mcp_status(user: User = Depends(require_auth), db: Session = Depends(get_db)) -> dict:
    connections = db.query(MCPConnection).order_by(MCPConnection.last_seen_at.desc()).limit(20).all()
    return {
        "status": "ready",
        "primary_command": "/recreatelado",
        "tools": MCP_TOOL_NAMES,
        "connections": [
            {
                "id": str(c.id),
                "client_name": c.client_name,
                "transport": c.transport,
                "status": c.status,
                "last_tool_called": c.last_tool_called,
                "last_seen_at": c.last_seen_at.isoformat(),
            }
            for c in connections
        ],
    }


@router.post("/heartbeat")
def record_mcp_heartbeat(
    payload: MCPHeartbeat,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
) -> dict:
    conn = db.query(MCPConnection).filter(MCPConnection.client_name == payload.client_name).first()
    if not conn:
        conn = MCPConnection(
            client_name=payload.client_name,
            transport=payload.transport,
            status="active",
            last_tool_called=payload.last_tool_called,
        )
        db.add(conn)
    else:
        conn.last_tool_called = payload.last_tool_called or conn.last_tool_called
        conn.last_seen_at = datetime.now(timezone.utc)
        conn.status = "active"
    db.commit()
    return {"ok": True, "client_name": conn.client_name}
