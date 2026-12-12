FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install --no-cache-dir -e .
COPY . ./mcp_server
CMD ["python", "-m", "mcp_server.server"]
