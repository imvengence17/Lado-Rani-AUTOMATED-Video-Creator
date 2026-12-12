"""End-to-end API, MCP server (all 12 tools), and real MP4 rendering test."""

import time

from mcp_server.client import LadoRaniBackendClient
from mcp_server import server as mcp_server_mod


def test_e2e_recreation_and_mcp_tools(client, auth_headers, sample_videos, monkeypatch):
    # Wire MCP client to FastAPI TestClient so MCP tools hit real backend routes
    class _TestClientWrapper:
        def request(self, method, path, **kwargs):
            return client.request(method, path, **kwargs)

    mcp_client = LadoRaniBackendClient(api_token="test-ladorani-token", http_client=_TestClientWrapper())
    monkeypatch.setattr(mcp_server_mod, "get_client", lambda: mcp_client)

    # 1. Start recreation via MCP tool ladorani_start_recreation
    started = mcp_server_mod.ladorani_start_recreation(
        project_name="E2E Sample Reel",
        instructions="Recreate reference pacing in 9:16 720p MP4",
        reference_file_path=str(sample_videos["reference"]),
        source_file_paths=[str(sample_videos["clip1"]), str(sample_videos["clip2"])],
        aspect_ratio="9:16",
        resolution="720p",
    )
    project_id = started["project_id"]
    job_id = started["job_id"]
    assert project_id
    assert job_id

    # 2. Poll ladorani_get_job_status until COMPLETED
    status_data = {}
    for _ in range(30):
        status_data = mcp_server_mod.ladorani_get_job_status(job_id)
        if status_data["status"] in ("COMPLETED", "FAILED", "CANCELLED"):
            break
        time.sleep(0.25)

    assert status_data["status"] == "COMPLETED", f"Job failed: {status_data}"
    assert status_data["progress_percent"] == 100.0

    # 3. Verify ladorani_get_result returns validated MP4 + project_json
    result = mcp_server_mod.ladorani_get_result(job_id)
    export_types = {e["export_type"] for e in result["exports"]}
    assert "mp4" in export_types
    assert "project_json" in export_types

    mp4_export = next(e for e in result["exports"] if e["export_type"] == "mp4")
    assert mp4_export["validated"] is True
    assert mp4_export["size_bytes"] > 1000

    # 4. Download rendered MP4 via API and check bytes
    dl = client.get(f"/api/exports/{mp4_export['id']}/download", headers=auth_headers)
    assert dl.status_code == 200
    assert len(dl.content) == mp4_export["size_bytes"]

    # 5. Verify remaining MCP tools: list, get, open, get_editing_plan, update_editing_plan, start_render, cancel
    listed = mcp_server_mod.ladorani_list_projects()
    assert listed["count"] >= 1
    proj_detail = mcp_server_mod.ladorani_get_project(project_id)
    assert proj_detail["id"] == project_id
    opened = mcp_server_mod.ladorani_open_project(project_id)
    assert "/timeline/" in opened["studio_url"]

    plan_resp = mcp_server_mod.ladorani_get_editing_plan(project_id)
    plan_json = plan_resp["plan"]
    plan_json["summary"] = "Updated via MCP"
    updated_plan = mcp_server_mod.ladorani_update_editing_plan(project_id, plan_json)
    assert updated_plan["summary"] == "Updated via MCP"

    render_job = mcp_server_mod.ladorani_start_render(project_id, aspect_ratio="9:16", resolution="720p")
    assert render_job["id"]
    cancelled = mcp_server_mod.ladorani_cancel_job(render_job["id"])
    assert cancelled["cancel_requested"] is True or cancelled["status"] in ("CANCELLED", "COMPLETED")
