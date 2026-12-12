# LADO RANI — Autonomous AI Video Recreation and Editing Studio

LADO RANI is an autonomous AI video production platform and Model Context Protocol (MCP) ecosystem. It analyses reference videos, inspects source footage, generates Pydantic-validated editing plans, executes deterministic FFmpeg edits, renders validated MP4s, exports editable project files, and exposes all capabilities to AI coding agents through the `/recreatelado` skill and `ladorani` MCP server.

---

## Architecture Overview

```
External AI Agent (Antigravity / Claude / Cursor / Windsurf / Gemini / Copilot)
       │
       │  /recreatelado  (or natural-language skill prompt)
       ▼
skills/recreatelado/SKILL.md
       │
       ▼
LADO RANI MCP Server (mcp_server/server.py — 12 ladorani_* tools)
       │  Authenticated HTTP (X-API-Token)
       ▼
LADO RANI Backend (FastAPI + SQLAlchemy + Celery/Redis or Eager Local Worker)
       │
       ├── Reference Analyzer (FFprobe/FFmpeg + PySceneDetect + OpenCV)
       ├── Audio Analyzer (FFmpeg + Librosa + optional Whisper)
       ├── Footage Analyzer (OpenCV + quality/motion scoring)
       ├── AI Editing Planner (OpenAI / Anthropic / Gemini / OpenRouter / Ollama / Local Test)
       └── Editing & Rendering Engine (FFmpeg → MP4 + Editable Project JSON)

Graphical Studio (Next.js 15 + React + TypeScript + Tailwind + Framer Motion)
       │  Same-origin server proxy (/api/bff/*) — backend origin & API token stay server-side
       ▼
LADO RANI Backend (:8000)
```

---

## 1. Running Locally on Your Machine

### Prerequisites
- **Python 3.11+**
- **Node.js 20+** and **npm**
- **FFmpeg** (on `PATH`, or bundled automatically via `imageio-ffmpeg` when you install backend dependencies)
- Optional: **Docker & Docker Compose** (for PostgreSQL + Redis + Celery production stack)

### Step-by-Step Local Setup

1. **Clone the repository and configure environment:**
   ```bash
   git clone <your-repo-url>
   cd "laddo rani"
   cp .env.example .env
   ```

2. **Install Python backend and MCP server packages:**
   ```bash
   pip install -e "./backend[dev]" -e ./mcp_server
   ```

3. **Start the Backend API (Terminal 1):**
   On **Windows PowerShell**:
   ```powershell
   cd backend
   $env:CELERY_TASK_ALWAYS_EAGER="true"
   $env:DATABASE_URL="sqlite:///../storage/ladorani.db"
   $env:STORAGE_DIR="../storage"
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   On **macOS / Linux**:
   ```bash
   cd backend
   CELERY_TASK_ALWAYS_EAGER=true DATABASE_URL="sqlite:///../storage/ladorani.db" STORAGE_DIR="../storage" uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

4. **Build and Start the Frontend Studio (Terminal 2):**
   ```bash
   cd frontend
   npm install
   npm run build
   npm run start
   ```
   *(For hot-reload development, you can use `npm run dev` instead of `npm run build && npm run start`.)*

5. **Open the Studio:**
   Visit `http://localhost:3000` in your browser.

---

## 2. Operating from Other Local Devices (Phone, Tablet, Second Laptop on LAN)

Because LADO RANI's Next.js frontend proxies all API requests through its server-side BFF route (`/api/bff/[...path]`), other devices on your local Wi-Fi / LAN **only need access to port `3000`** — the backend (`:8000`) and `X-API-Token` remain completely hidden on your host machine.

### How to Connect from Another Device
1. Ensure the frontend is running with `npm run start` (Next.js listens on `0.0.0.0:3000` by default) and the backend is running on port `8000` on the same machine.
2. Find your host machine's local IP address:
   - **Windows**: Run `ipconfig` and look for `IPv4 Address` (e.g., `192.168.1.42` or `10.x.x.x`).
   - **macOS / Linux**: Run `ifconfig` or `ip addr`.
3. On Windows, allow inbound TCP port `3000` in Windows Defender Firewall if prompted (or add an inbound rule for port `3000` on Private networks).
4. On your phone, tablet, or second laptop (connected to the same Wi-Fi), open:
   ```
   http://<HOST-LOCAL-IP>:3000
   ```
5. From any local device you can:
   - Upload reference videos & source clips from your phone/laptop gallery (`New Project` → `+` center dock button)
   - Monitor timeline tracks (`Timeline Editor`), tweak AI plans (`AI Workspace`), download or delete rendered MP4s (`Export Center`), and configure AI providers (`Settings` → `AI Providers`).

> **Note:** If you run the frontend on a different host than the backend, set `BACKEND_URL=http://<backend-host>:8000` and `BACKEND_API_TOKEN=<your-token>` in `frontend/.env.local`.

---

## 3. Using LADO RANI with AI Coding Agents (`/recreatelado`)

LADO RANI is designed as an independent production engine. Even when the web UI is closed, any MCP-compatible AI agent can run full video recreations as long as the backend (`:8000`) is running.

### A. Register the MCP Server

Add the `ladorani` server to your agent's MCP configuration file (replace `<REPO_PATH>` with the absolute path to your cloned folder):

```json
{
  "mcpServers": {
    "ladorani": {
      "command": "python",
      "args": ["-m", "mcp_server.server"],
      "cwd": "<REPO_PATH>",
      "env": {
        "LADORANI_BACKEND_URL": "http://localhost:8000",
        "LADORANI_API_TOKEN": "ladorani-dev-token-change-in-production",
        "LADORANI_FRONTEND_URL": "http://localhost:3000"
      }
    }
  }
}
```

#### Where Each Coding Agent Stores MCP Config & Skills

| Coding Agent | MCP Config Location | Skill Installation Location | How to Invoke |
| :--- | :--- | :--- | :--- |
| **Google Antigravity** | `~/.gemini/antigravity/mcp_config.json` | Copy `skills/recreatelado/` → `~/.gemini/antigravity/skills/recreatelado/` (or `.agent/skills/recreatelado/` in workspace) | Type `/recreatelado` in chat |
| **Claude Code (CLI)** | `.mcp.json` in repo root or `~/.claude.json` | Copy `skills/recreatelado/` → `~/.claude/skills/recreatelado/` (or `.claude/skills/recreatelado/`) | Type `/recreatelado` in chat |
| **Claude Desktop** | `%APPDATA%\Claude\claude_desktop_config.json` (Win) or `~/Library/Application Support/Claude/claude_desktop_config.json` (Mac) | Attach `skills/recreatelado/SKILL.md` or paste instructions | Ask Claude: *"Use LADO RANI to recreate `<ref>` using `<clips>`"* |
| **Cursor** | `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global) | Copy `skills/recreatelado/SKILL.md` to `.cursor/rules/` or reference it | Prompt: *"Use the recreatelado skill with ladorani MCP to recreate..."* |
| **Windsurf** | `~/.codeium/windsurf/mcp_config.json` | Add to `.windsurfrules` or workspace skills | Prompt: *"Use ladorani MCP tools to recreate..."* |
| **VS Code / GitHub Copilot** | `.vscode/mcp.json` (`"servers": { "ladorani": ... }`) | Reference `skills/recreatelado/SKILL.md` in `.github/copilot-instructions.md` | Use Copilot Agent mode with `ladorani` tools |
| **Gemini CLI** | `~/.gemini/settings.json` (`mcpServers`) | Copy `skills/recreatelado/SKILL.md` to `~/.gemini/skills/recreatelado/` | Run `/recreatelado` or prompt Gemini with the MCP tools |

### B. Example `/recreatelado` Prompts

```text
/recreatelado
Reference: C:\videos\ref_reel.mp4
Source clips: C:\videos\clip1.mp4, C:\videos\clip2.mp4
Instructions: Match the fast cuts of the reference video in 9:16 1080p MP4.
```

What happens automatically:
1. Agent reads `skills/recreatelado/SKILL.md`
2. Calls `ladorani_start_recreation` → receives `project_id` and `job_id`
3. Polls `ladorani_get_job_status(job_id)` through `ANALYSING_REFERENCE` → `ANALYSING_AUDIO` → `ANALYSING_FOOTAGE` → `GENERATING_EDIT_PLAN` → `EDITING` → `RENDERING` → `QUALITY_CHECK` → `COMPLETED`
4. Calls `ladorani_get_result(job_id)` and returns the validated MP4 + editable project JSON.

### C. All 12 MCP Tools Exposed

| Tool | Purpose |
| :--- | :--- |
| `ladorani_start_recreation` | Create/use project, upload reference & source clips, and launch full recreation job |
| `ladorani_analyze_reference` | Upload or register a reference video and run technical + scene analysis |
| `ladorani_upload_media` | Upload source video or audio clips into a project |
| `ladorani_get_job_status` | Poll real-time job state machine status, progress %, and logs |
| `ladorani_get_editing_plan` | Retrieve the current Pydantic-validated `EditingPlanSchema` JSON |
| `ladorani_update_editing_plan` | Validate and save an updated editing plan |
| `ladorani_start_render` | Trigger FFmpeg rendering from the project's current editing plan |
| `ladorani_cancel_job` | Request cancellation of a queued or running job |
| `ladorani_get_result` | Retrieve validated MP4 and `project_json` export metadata |
| `ladorani_list_projects` | List all projects owned by the authenticated studio user |
| `ladorani_get_project` | Inspect project details, media assets, reference videos, and exports |
| `ladorani_open_project` | Get direct Studio URLs (`/timeline/<id>`) for a project |

---

## 4. AI Providers & Hardware Notes

- **Supported AI Providers**: OpenAI, Anthropic Claude, Google Gemini, OpenRouter, Ollama (local), OpenAI-compatible APIs, and `local_test` (deterministic planner fallback when no API keys are configured).
- **Configuring Providers**: Open `http://localhost:3000/settings` → **AI Providers** tab. Keys are encrypted at rest with Fernet on the backend and never exposed to frontend JavaScript.
- **GPU vs. CPU Rendering**: Set `USE_GPU_ACCELERATION=false` (default) for reliable CPU `libx264` rendering on laptops without dedicated NVENC or with 6 GB VRAM (such as RTX 3050 laptops). Whisper and heavy vision models are optional so VRAM is never overloaded.

---

## 5. Docker Compose & Automated Tests

### Docker Compose (Full PostgreSQL + Redis + Celery Stack)
```bash
cp .env.example .env
docker compose up --build -d
```

### Run Automated Test Suite (Includes Real MP4 Rendering & MCP E2E)
```bash
pytest -v
```

### Additional Documentation
- [docs/INSTALLATION.md](docs/INSTALLATION.md)
- [docs/API.md](docs/API.md)
- [docs/MCP_CONFIGURATION.md](docs/MCP_CONFIGURATION.md)
- [docs/SKILL_INSTALLATION.md](docs/SKILL_INSTALLATION.md)
- [docs/PROVIDERS.md](docs/PROVIDERS.md)
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)
- [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)
