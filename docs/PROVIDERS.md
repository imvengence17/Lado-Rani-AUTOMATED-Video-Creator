# AI Provider Configuration

LADO RANI supports:
- **OpenAI** (`gpt-4o`, `whisper-1`)
- **Anthropic Claude** (`claude-3-7-sonnet-latest`)
- **Google Gemini** (`gemini-2.5-pro`)
- **OpenRouter**
- **Ollama** (Local, e.g. `qwen2.5:7b` at `http://localhost:11434`)
- **OpenAI-Compatible APIs** (custom `base_url`)
- **Local Test Mode** (`local_test` — deterministic planner fallback when no external API keys are set)

Credentials configured in **AI Provider Settings** are encrypted at rest with Fernet (`ENCRYPTION_KEY` / `SECRET_KEY`) and are never exposed to frontend JavaScript.
