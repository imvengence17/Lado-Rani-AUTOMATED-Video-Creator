# /recreatelado Agent Skill Installation

The skill is located at `skills/recreatelado/SKILL.md`.

## Antigravity
Copy `skills/recreatelado/` to `~/.gemini/antigravity/skills/recreatelado/` (global) or `.agent/skills/recreatelado/` (workspace). Invoke `/recreatelado` in chat.

## Claude Code / Cursor / Compatible Agents
Copy `skills/recreatelado/SKILL.md` into your platform's skills directory and register the `ladorani` MCP server per `docs/MCP_CONFIGURATION.md`. If your client does not support slash commands, prompt:
`"Use the recreatelado skill and ladorani MCP tools to recreate <reference> using <clips>."`
