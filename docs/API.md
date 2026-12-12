# LADO RANI REST, SSE & WebSocket API

All `/api/*` endpoints require `X-API-Token: <API_TOKEN>` or `Authorization: Bearer <API_TOKEN>`.

## Core Endpoints

- `GET /health` — Health check
- `GET /api/projects` / `POST /api/projects` — List or create projects
- `GET /api/projects/{id}` / `PATCH /api/projects/{id}` / `DELETE /api/projects/{id}`
- `POST /api/projects/{id}/media` — Multipart upload for source video/audio clips
- `POST /api/projects/{id}/reference/upload` — Upload reference video & run `ReferenceAnalyzer`
- `POST /api/projects/{id}/reference/url` — Register authorized reference URL
- `GET /api/projects/{id}/editing-plan` / `PUT /api/projects/{id}/editing-plan` — Get or update `EditingPlanSchema`
- `POST /api/jobs/recreation` — Start autonomous recreation job (non-blocking `202 Accepted`)
- `POST /api/projects/{id}/render` — Start render-only job from current editing plan
- `GET /api/jobs/{job_id}` — Poll job state machine (`QUEUED` → `ANALYSING_REFERENCE` → `ANALYSING_AUDIO` → `ANALYSING_FOOTAGE` → `GENERATING_EDIT_PLAN` → `EDITING` → `RENDERING` → `QUALITY_CHECK` → `COMPLETED`)
- `POST /api/jobs/{job_id}/cancel` — Request cancellation
- `GET /api/jobs/{job_id}/result` — Retrieve validated MP4 and `project_json` exports
- `GET /api/exports/{export_id}/download` — Download rendered MP4 or project JSON
- `GET /api/jobs/{job_id}/events` — Server-Sent Events (SSE) live progress stream
- `WS /ws/jobs/{job_id}?token=...` — WebSocket live progress stream
- `GET /api/providers` / `POST /api/providers` / `POST /api/providers/{id}/test` / `GET /api/providers/usage`
- `GET /api/mcp/status` / `POST /api/mcp/heartbeat`
