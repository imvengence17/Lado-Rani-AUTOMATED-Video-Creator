"""Authenticated HTTP client communicating with the LADO RANI backend API."""

import os
from pathlib import Path
from typing import Any, Optional

import httpx


class LadoRaniBackendClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_token: Optional[str] = None,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self.base_url = (base_url or os.getenv("LADORANI_BACKEND_URL", "http://localhost:8000")).rstrip("/")
        self.api_token = api_token or os.getenv("LADORANI_API_TOKEN", "ladorani-dev-token-change-in-production")
        self._client = http_client

    def _headers(self) -> dict[str, str]:
        return {"X-API-Token": self.api_token}

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = {**self._headers(), **kwargs.pop("headers", {})}
        if self._client is not None:
            resp = self._client.request(method, path, headers=headers, **kwargs)
        else:
            with httpx.Client(base_url=self.base_url, timeout=60.0) as client:
                resp = client.request(method, path, headers=headers, **kwargs)
        if resp.status_code >= 400:
            raise RuntimeError(f"LADO RANI API error ({resp.status_code}): {resp.text}")
        if resp.status_code == 204:
            return {"ok": True}
        return resp.json()

    def heartbeat(self, tool_name: str) -> None:
        try:
            self._request(
                "POST",
                "/api/mcp/heartbeat",
                json={"client_name": "ladorani-mcp", "transport": "stdio", "last_tool_called": tool_name},
            )
        except Exception:
            pass

    def list_projects(self) -> list[dict[str, Any]]:
        self.heartbeat("ladorani_list_projects")
        return self._request("GET", "/api/projects")

    def create_project(
        self, name: str, instructions: str = "", aspect_ratio: str = "9:16", resolution: str = "1080p"
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/projects",
            json={
                "name": name,
                "instructions": instructions,
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
            },
        )

    def get_project(self, project_id: str) -> dict[str, Any]:
        self.heartbeat("ladorani_get_project")
        return self._request("GET", f"/api/projects/{project_id}")

    def upload_media(self, project_id: str, file_path: str, asset_type: str = "source_clip") -> dict[str, Any]:
        self.heartbeat("ladorani_upload_media")
        p = Path(file_path)
        if not p.exists() or not p.is_file():
            raise FileNotFoundError(f"Media file not found: {file_path}")
        with p.open("rb") as fh:
            return self._request(
                "POST",
                f"/api/projects/{project_id}/media",
                files={"file": (p.name, fh, "application/octet-stream")},
                data={"asset_type": asset_type},
            )

    def analyze_reference(
        self, project_id: str, file_path: Optional[str] = None, reference_url: Optional[str] = None
    ) -> dict[str, Any]:
        self.heartbeat("ladorani_analyze_reference")
        if file_path:
            p = Path(file_path)
            if not p.exists() or not p.is_file():
                raise FileNotFoundError(f"Reference video not found: {file_path}")
            with p.open("rb") as fh:
                return self._request(
                    "POST",
                    f"/api/projects/{project_id}/reference/upload",
                    files={"file": (p.name, fh, "video/mp4")},
                )
        if reference_url:
            return self._request(
                "POST",
                f"/api/projects/{project_id}/reference/url",
                json={"url": reference_url},
            )
        raise ValueError("Provide either file_path or reference_url.")

    def start_recreation(
        self,
        project_id: Optional[str] = None,
        project_name: Optional[str] = None,
        instructions: str = "",
        aspect_ratio: str = "9:16",
        resolution: str = "1080p",
    ) -> dict[str, Any]:
        self.heartbeat("ladorani_start_recreation")
        return self._request(
            "POST",
            "/api/jobs/recreation",
            json={
                "project_id": project_id,
                "project_name": project_name,
                "instructions": instructions,
                "export_config": {
                    "format": "mp4",
                    "codec": "h264",
                    "resolution": resolution,
                    "aspect_ratio": aspect_ratio,
                    "fps": 30,
                },
            },
        )

    def get_job_status(self, job_id: str) -> dict[str, Any]:
        self.heartbeat("ladorani_get_job_status")
        return self._request("GET", f"/api/jobs/{job_id}")

    def get_editing_plan(self, project_id: str) -> dict[str, Any]:
        self.heartbeat("ladorani_get_editing_plan")
        return self._request("GET", f"/api/projects/{project_id}/editing-plan")

    def update_editing_plan(self, project_id: str, plan_json: dict[str, Any]) -> dict[str, Any]:
        self.heartbeat("ladorani_update_editing_plan")
        return self._request("PUT", f"/api/projects/{project_id}/editing-plan", json=plan_json)

    def start_render(self, project_id: str, aspect_ratio: str = "9:16", resolution: str = "1080p") -> dict[str, Any]:
        self.heartbeat("ladorani_start_render")
        return self._request(
            "POST",
            f"/api/projects/{project_id}/render",
            json={
                "export_config": {
                    "format": "mp4",
                    "codec": "h264",
                    "resolution": resolution,
                    "aspect_ratio": aspect_ratio,
                    "fps": 30,
                }
            },
        )

    def cancel_job(self, job_id: str) -> dict[str, Any]:
        self.heartbeat("ladorani_cancel_job")
        return self._request("POST", f"/api/jobs/{job_id}/cancel")

    def get_result(self, job_id: str) -> dict[str, Any]:
        self.heartbeat("ladorani_get_result")
        return self._request("GET", f"/api/jobs/{job_id}/result")
