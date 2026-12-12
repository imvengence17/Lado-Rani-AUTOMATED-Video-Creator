---
name: recreatelado
description: "Autonomous AI video recreation and editing workflow powered by LADO RANI Studio and its MCP server. Use when the user invokes /recreatelado or asks to recreate a reference video using their source footage."
disable-model-invocation: false
---

# /recreatelado — LADO RANI Autonomous Video Recreation Skill

LADO RANI is an independent AI video production studio. This skill operates LADO RANI through its MCP server (`ladorani`) so any compatible AI agent can initiate, monitor, and retrieve video recreations even when the graphical Studio UI is closed.

## Architecture

`External AI Agent` → `/recreatelado` → `SKILL.md` → `LADO RANI MCP Server` → `LADO RANI FastAPI Backend` → `Job Queue` → `FFmpeg Video Engine` → `MP4 + Editable Project JSON`

## Required Workflow

When the user invokes `/recreatelado` (or asks to recreate a video with LADO RANI):

1. **Interpret Instructions**: Extract the editing goal, target aspect ratio (`9:16`, `16:9`, or `1:1`), and target resolution (`720p`, `1080p`, or `4k`).
2. **Identify Reference Media**: Locate the reference video file path or authorized reference URL.
3. **Identify Source Footage**: Locate one or more source video/audio clip file paths.
4. **Collect Missing Mandatory Info Only**: If the user already provided reference media, source clips, and instructions, do **not** ask unnecessary questions. Only ask for missing mandatory inputs.
5. **Start Recreation**: Call `ladorani_start_recreation` with `instructions`, `reference_file_path` (or `reference_url`), `source_file_paths`, `aspect_ratio`, and `resolution`.
6. **Receive IDs**: Record the returned `project_id` and `job_id`.
7. **Monitor Progress**: Poll `ladorani_get_job_status(job_id)` until the status reaches a terminal state (`COMPLETED`, `FAILED`, or `CANCELLED`). Report real backend stage messages and progress percentages (never fabricate progress).
8. **Optional Plan Review**: If the user asks to inspect or tweak cuts, call `ladorani_get_editing_plan(project_id)`, update via `ladorani_update_editing_plan(project_id, plan)`, and re-render via `ladorani_start_render(project_id)`.
9. **Retrieve Result**: Once `COMPLETED`, call `ladorani_get_result(job_id)` to retrieve the validated MP4 and editable project JSON exports.
10. **Present Final Output**: Share the output export filenames, download endpoint (`/api/exports/{export_id}/download`), and `ladorani_open_project(project_id)` Studio URL.

## Error Handling

- If `ladorani_analyze_reference` fails on a URL, ask the user for a local reference video file path.
- If a job enters `FAILED`, inspect `error_message` and `render_logs` from `ladorani_get_job_status` and report the exact failure.
- To abort a running job, call `ladorani_cancel_job(job_id)`.

## Platform-Specific Invocation

- **Antigravity / Claude Code**: Invoke `/recreatelado` directly after installing this skill and registering `ladorani` in `mcp_config.json`.
- **Cursor / Windsurf / Other MCP Clients**: If slash commands are not supported natively, instruct the agent: `"Use the recreatelado skill with the ladorani MCP server to recreate..."`.
