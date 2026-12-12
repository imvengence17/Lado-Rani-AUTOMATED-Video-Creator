# Installation Guide

## Prerequisites

- Python 3.11+
- Node.js 20+ and npm
- FFmpeg (installed on `PATH`, or provided automatically via `imageio-ffmpeg`)
- Optional: Docker & Docker Compose (for PostgreSQL + Redis + Celery worker stack)

## Local Development Setup

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```
2. Install backend and MCP server packages:
   ```bash
   pip install -e "./backend[dev]" -e ./mcp_server
   ```
3. Run database migrations (PostgreSQL or SQLite):
   ```bash
   cd backend
   alembic upgrade head
   ```
4. Start the FastAPI backend:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
5. Start the Next.js frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
