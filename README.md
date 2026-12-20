# Upsaa

AI-powered desktop agent platform integrating Freefall for voice + screen automation.

## Stack
- Python 3.11+
- Freefall (voice/screen agent, MCP server)
- Anthropic Claude (primary AI provider)

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

## Run

```bash
python -m upsaa
```

## MCP Server (for Claude Code)

```bash
python -m upsaa mcp
```

Or add to Claude Code:
```bash
claude mcp add upsaa -- python -m upsaa mcp
```
