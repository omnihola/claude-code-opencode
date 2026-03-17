---
name: gemini
description: Gemini review skill using gemini-3-pro-preview model. Trigger with "review with gemini", "have gemini review", "get second opinion", "critique this".
---

# Gemini Review Skill

Use Google Gemini CLI with gemini-3-pro-preview for high-quality reviews.

## Quick Usage

### Inline (simplest)
```bash
gemini -m gemini-3-pro-preview "Review this code for issues: function login(u,p) { }"
```

### Heredoc (for multi-line)
```bash
gemini -m gemini-3-pro-preview "Review this code" << 'EOF'
def process_data(items):
    for item in items:
        save(item)
    return True
EOF
```

### Pipe content
```bash
cat file.py | gemini -m gemini-3-pro-preview "review this code"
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
gemini -m gemini-3-pro-preview "Review for security issues:" < main.py

# Plan critique
gemini -m gemini-3-pro-preview "Review for risks:" < plan.md

# Domain-specific
gemini -m gemini-3-pro-preview "From physics perspective, review:"
```

## Constraints

1. **Feedback only** - Gemini critiques, doesn't modify
2. **Auth first** - Run `gemini auth` if needed
3. **Large files** - Split manually
