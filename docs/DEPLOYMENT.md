# Deployment Guide

1. Set strong production values in `.env` for `SECRET_KEY`, `ENCRYPTION_KEY`, and `API_TOKEN`.
2. Set `CELERY_TASK_ALWAYS_EAGER=false` and point `DATABASE_URL` to PostgreSQL and `REDIS_URL` / `CELERY_BROKER_URL` to Redis.
3. Run `alembic upgrade head` inside `backend/`.
4. Launch the stack with `docker compose up --build -d`.
