"""Official MCP SDK Python server exposing all 12 LADO RANI Studio tools."""

import os
from typing import Any, Optional

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # pragma: no cover - mcp 1.x fallback
    from mcp.server.fastmcp import FastMCP as MCPServer

from mcp_server.client import LadoRaniBackendClient

mcp = MCPServer("ladorani")
_default_client = LadoRaniBackendClient()


def get_client() -> LadoRaniBackendClient:
    return _default_client


@mcp.tool()
def ladorani_list_projects() -> dict[str, Any]:
    """List all LADO RANI video recreation projects owned by the authenticated user."""
    projects = get_client().list_projects()
    return {"projects": projects, "count": len(projects)}


@mcp.tool()
def ladorani_get_project(project_id: str) -> dict[str, Any]:
    """Get full details for a LADO RANI project including reference videos, source clips, and exports."""
    return get_client().get_project(project_id)


@mcp.tool()
def ladorani_open_project(project_id: str) -> dict[str, Any]:
    """Resolve a project and return its Studio UI URL alongside current project metadata."""
    project = get_client().get_project(project_id)
    frontend_url = os.getenv("LADORANI_FRONTEND_URL", "http://localhost:3000").rstrip("/")
    return {
        "project": project,
        "studio_url": f"{frontend_url}/timeline/{project_id}",
        "timeline_url": f"{frontend_url}/timeline/{project_id}",
    }


@mcp.tool()
def ladorani_upload_media(project_id: str, file_path: str, asset_type: str = "source_clip") -> dict[str, Any]:
    """Upload a source video or audio clip into a LADO RANI project."""
    return get_client().upload_media(project_id=project_id, file_path=file_path, asset_type=asset_type)


@mcp.tool()
def ladorani_analyze_reference(
    project_id: str,
    file_path: Optional[str] = None,
    reference_url: Optional[str] = None,
) -> dict[str, Any]:
    """Upload or register a reference video and run technical + scene analysis on the backend."""
    return get_client().analyze_reference(
        project_id=project_id,
        file_path=file_path,
        reference_url=reference_url,
    )


@mcp.tool()
def ladorani_start_recreation(
    instructions: str,
    project_id: Optional[str] = None,
    project_name: Optional[str] = None,
    reference_file_path: Optional[str] = None,
    reference_url: Optional[str] = None,
    source_file_paths: Optional[list[str]] = None,
    aspect_ratio: str = "9:16",
    resolution: str = "1080p",
) -> dict[str, Any]:
    """Initiate an autonomous video recreation workflow and return project_id and job_id."""
    client = get_client()
    if not project_id:
        created = client.create_project(
            name=project_name or "MCP Recreation Project",
            instructions=instructions,
            aspect_ratio=aspect_ratio,
            resolution=resolution,
        )
        project_id = created["id"]

    if reference_file_path or reference_url:
        client.analyze_reference(
            project_id=project_id,
            file_path=reference_file_path,
            reference_url=reference_url,
        )

    for src in source_file_paths or []:
        client.upload_media(project_id=project_id, file_path=src, asset_type="source_clip")

    job = client.start_recreation(
        project_id=project_id,
        instructions=instructions,
        aspect_ratio=aspect_ratio,
        resolution=resolution,
    )
    return {"project_id": project_id, "job_id": job["id"], "status": job["status"]}


@mcp.tool()
def ladorani_get_job_status(job_id: str) -> dict[str, Any]:
    """Poll real-time status, stage message, and progress percentage of a LADO RANI job."""
    return get_client().get_job_status(job_id)


@mcp.tool()
def ladorani_get_editing_plan(project_id: str) -> dict[str, Any]:
    """Retrieve the latest Pydantic-validated EditingPlan for a project."""
    return get_client().get_editing_plan(project_id)


@mcp.tool()
def ladorani_update_editing_plan(project_id: str, plan: dict[str, Any]) -> dict[str, Any]:
    """Validate and save an updated EditingPlan for a project."""
    return get_client().update_editing_plan(project_id, plan)


@mcp.tool()
def ladorani_start_render(project_id: str, aspect_ratio: str = "9:16", resolution: str = "1080p") -> dict[str, Any]:
    """Start background FFmpeg rendering from the project's current EditingPlan."""
    return get_client().start_render(project_id=project_id, aspect_ratio=aspect_ratio, resolution=resolution)


@mcp.tool()
def ladorani_cancel_job(job_id: str) -> dict[str, Any]:
    """Request cancellation of a queued or running LADO RANI job."""
    return get_client().cancel_job(job_id)


@mcp.tool()
def ladorani_get_result(job_id: str) -> dict[str, Any]:
    """Retrieve completed MP4 and editable project JSON export metadata for a finished job."""
    return get_client().get_result(job_id)


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
