# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Claude Code plugin that integrates OpenCode CLI to provide a unified, model-agnostic review skill. The plugin follows a **consultant pattern** — Claude Code handles all code writing, file operations, and command execution while OpenCode provides second opinions, reviews, and architectural analysis using any AI provider.

## Common Commands

```bash
# Run all tests (validation + integration tests)
./tests/test.sh

# Validate plugin structure only (no integration tests)
claude plugin validate <plugin-dir>
```

## Architecture

The plugin consists of:

- **1 unified skill** in `skills/` directory:
  - `opencode/` — Model-agnostic review skill for code, plans, diffs, and directories

- **Shared references** in `references/`:
  - `setup.md` — Installation, authentication, and troubleshooting
  - `commands.md` — OpenCode CLI quick reference
  - `patterns.md` — Integration patterns and best practices

- **Plugin metadata** in `.claude-plugin/plugin.json` — Defines skill activation and plugin configuration

- **Config file** `.opencode-review.json` — Sets default model (`provider/model` format), batching limits, and exclude patterns

## Skill Triggers

The `opencode` skill activates on these phrases:
- **Single-file review**: "review with opencode", "have opencode review", "get second opinion", "critique this"
- **Directory review**: "review folder", "analyze directory", "scan project"

Inline model override: "review with opencode using `google/gemini-2.5-pro`"

## Important Constraints

1. **OpenCode cannot run commands** — Claude must execute all shell commands; OpenCode reviews output saved to files
2. **File access limited to workspace** — pass file paths via `-f`, or save inline content to `.opencode-review-input.tmp`
3. **Requires sandbox bypass** — Use `dangerouslyDisableSandbox: true` when calling `opencode run` via Bash tool due to filesystem write requirements
4. **Authentication required** — OpenCode CLI must be installed and authenticated (`opencode providers login`) before using the skill
5. **Sub-agents only** — all `opencode run` calls go through sub-agents, never directly from the main session

## Model Selection

- Default model set in `.opencode-review.json` (default: `anthropic/claude-sonnet-4-6`)
- Use a faster model (e.g., `anthropic/claude-haiku-4-5`) for lower-priority reviews
- Override per-invocation inline: "review with opencode using `openai/gpt-4o`"
- Run `opencode models` to list all available models

## Integration Pattern

When using the opencode skill:
1. Read `.opencode-review.json` for model and config (fallback to defaults if missing)
2. Dispatch a sub-agent that calls `opencode run "prompt" -f <file> -m <provider/model>`
3. Clean up any temp files (`.opencode-review-input.tmp`) after completion
4. Present OpenCode's feedback without modification

## Additional Context

- `docs/superpowers/specs/` — Contains plugin specifications and design documents
- `docs/superpowers/plans/` — Contains implementation plans
- `docs/archive/gemini-review-spec.md` — Archived initial Gemini specification (historical reference)
