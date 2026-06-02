# DeepSeek MCP Server for Claude Desktop

This local MCP server gives Claude Desktop an `ask_deepseek` tool that sends a prompt to DeepSeek's chat completions API.

## Claude Desktop config

The server is registered in:

```text
~/Library/Application Support/Claude/claude_desktop_config.json
```

Replace the placeholder value:

```json
"DEEPSEEK_API_KEY": "PASTE_YOUR_DEEPSEEK_API_KEY_HERE"
```

with your actual DeepSeek API key, then fully quit and reopen Claude Desktop.

## Default model

The config currently uses:

```json
"DEEPSEEK_MODEL": "deepseek-v4-pro"
```

You can change it to another supported DeepSeek model if needed.

## Tool

Claude Desktop will see one tool:

```text
ask_deepseek
```

It accepts:

- `prompt` required
- `system` optional
- `model` optional
- `temperature` optional
- `max_tokens` optional
