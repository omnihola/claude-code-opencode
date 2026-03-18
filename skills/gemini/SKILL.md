---
name: gemini
description: Gemini review skill using configurable model. Trigger with "review with gemini", "have gemini review", "get second opinion", "critique this".
---

# Gemini Review Skill

Use Google Gemini CLI for high-quality reviews. Model is configurable via config file.

## Quick Usage

### Inline (simplest)
```bash
gemini -m gemini-3.1-pro-preview "Review this code for issues: function login(u,p) { }"
```

### Heredoc (for multi-line)
```bash
gemini -m gemini-3.1-pro-preview "Review this code" << 'EOF'
def process_data(items):
    for item in items:
        save(item)
    return True
EOF
```

### Pipe content
```bash
cat file.py | gemini -m gemini-3.1-pro-preview "review this code"
```

## Configuration

Settings are stored in `.gemini-config.json`:

| Setting | Description | Default |
|---------|-------------|---------|
| `model` | Gemini model to use | `gemini-3.1-pro-preview` |
| `timeouts.default` | Request timeout (seconds) | 120 |
| `file_limits.text_max_bytes` | Max text file size | 2097152 (2MB) |
| `file_limits.binary_max_bytes` | Max binary file size | 20971520 (20MB) |

To change the default model, edit the config file:
```json
{
  "model": "gemini-3.1-pro-preview"
}
```

## Review Types

| Use... | For |
|--------|-----|
| "review for bugs, security" | Code review |
| "review this plan" | Plan review |
| "from a chemistry perspective" | Domain-specific |

## Example Prompts

```bash
# Code review
gemini -m gemini-3.1-pro-preview "Review for security issues:" < main.py

# Plan critique
gemini -m gemini-3.1-pro-preview "Review for risks:" < plan.md

# Domain-specific
gemini -m gemini-3.1-pro-preview "From physics perspective, review:"
```

## Folder Review

For entire directory review, use the separate **gemini-folder** skill:
- Trigger: "review folder", "analyze directory", "scan project"
- Uses sub-agents for parallel processing
- Automatically synthesizes results

## Constraints

1. **Feedback only** - Gemini critiques, doesn't modify
2. **Auth first** - Run `gemini auth` if needed
3. **Large files** - Split manually or use gemini-folder for directories
