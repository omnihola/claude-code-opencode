# OpenCode CLI Setup & Troubleshooting

Shared reference for the opencode review skill.

## Prerequisites

OpenCode CLI must be installed and authenticated before using the opencode skill.

**Installation:**
```bash
# Cross-platform (npm)
npm install -g opencode-ai

# macOS (brew)
brew install opencode
```

**Verify:**
```bash
opencode --version
opencode run "test" -m anthropic/claude-haiku-4-5  # Should respond
```

## Authentication

Authenticate with your chosen provider:

```bash
opencode providers login
```

Claude Code will NOT configure authentication. Complete setup manually using the
[official OpenCode docs](https://opencode.ai/docs).

## Sandbox Bypass

OpenCode requires filesystem write access for session/tmp data. When Claude Code
calls `opencode run` via the Bash tool, use `dangerouslyDisableSandbox: true` to
prevent EPERM errors.

## File Access

Pass file paths directly via the `-f` flag:

```bash
opencode run "Review this file for bugs" -f path/to/file.py -m anthropic/claude-sonnet-4-6
```

For inline content (diffs, code snippets), save to `.opencode-review-input.tmp`
in the project root first, then pass that path via `-f`. Delete the temp file
after the review completes.

## Model Selection

Models use `provider/model` format:

| Provider | Example model string |
|----------|---------------------|
| Anthropic | `anthropic/claude-sonnet-4-6` |
| Anthropic (fast) | `anthropic/claude-haiku-4-5` |
| OpenAI | `openai/gpt-4o` |
| Google | `google/gemini-2.5-pro` |

Run `opencode models` to list all available models for authenticated providers.

## Troubleshooting

### EPERM error
Ensure `dangerouslyDisableSandbox: true` is set when calling via Bash tool.

### Auth failure
Run `opencode providers login` and follow the prompts.

### Slow responses
Complex reviews may take several minutes. The default timeout in
`.opencode-review.json` covers most cases. Each sub-agent runs independently.
