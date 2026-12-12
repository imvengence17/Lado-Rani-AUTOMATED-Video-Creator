# MCP Server Configuration

The LADO RANI MCP server (`mcp_server/server.py`) communicates with the FastAPI backend over HTTP using `LADORANI_BACKEND_URL` and `LADORANI_API_TOKEN`.

## Registering in `mcp_config.json` (Antigravity / Claude Desktop / Cursor)

```json
{
  "mcpServers": {
    "ladorani": {
      "command": "python",
      "args": ["-m", "mcp_server.server"],
      "cwd": "c:/VScode/PROJECTS/Mega Projects/laddo rani",
      "env": {
        "LADORANI_BACKEND_URL": "http://localhost:8000",
        "LADORANI_API_TOKEN": "ladorani-dev-token-change-in-production"
      }
    }
  }
}
```

## Available Tools (12)

- `ladorani_start_recreation`
- `ladorani_analyze_reference`
- `ladorani_upload_media`
- `ladorani_get_job_status`
- `ladorani_get_editing_plan`
- `ladorani_update_editing_plan`
- `ladorani_start_render`
- `ladorani_cancel_job`
- `ladorani_get_result`
- `ladorani_list_projects`
- `ladorani_get_project`
- `ladorani_open_project`
