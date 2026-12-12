# Troubleshooting & Deployment

## Common Issues
- **FFmpeg not found**: LADO RANI automatically falls back to `imageio-ffmpeg`'s bundled binary if `ffmpeg` is not on `PATH`. You can also set `FFMPEG_PATH` in `.env`.
- **No external AI keys**: Leave `DEFAULT_AI_PROVIDER=local_test` to run deterministic editing plans from real FFmpeg/PySceneDetect/Librosa analysis.
- **GPU Acceleration**: Keep `USE_GPU_ACCELERATION=false` on systems without NVENC; CPU `libx264` rendering is always available.

## Docker Compose Deployment
```bash
cp .env.example .env
docker compose up --build -d
```
This starts PostgreSQL 16, Redis 7, FastAPI backend (`:8000`), Celery worker, Next.js frontend (`:3000`), and the MCP server container.
