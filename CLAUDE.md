# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a Claude Code plugin that integrates Google Gemini CLI to provide four specialized skills: web search, code review (diff-review), plan review, and codebase analysis. The plugin follows a **consultant pattern** — Claude Code handles all code writing, file operations, and command execution while Gemini provides second opinions, real-time research, and architectural analysis.

## Common Commands

```bash
# Run all tests (validation + integration tests)
./tests/test.sh

# Validate plugin structure only (no integration tests)
claude plugin validate <plugin-dir>
```

## Architecture

The plugin consists of:

- **4 Skills** in `skills/` directory:
  - `web-search/` — Real-time web research using Gemini's Google Search integration
  - `diff-review/` — Code review of git changes for a second perspective
  - `plan-review/` — Review and critique implementation plans
  - `codebase-analysis/` — Deep architectural analysis using Gemini's `codebase_investigator` tool

- **Shared references** in `references/`:
  - `setup.md` — Installation, authentication, and troubleshooting
  - `commands.md` — Gemini CLI quick reference
  - `patterns.md` — Integration patterns and best practices

- **Plugin metadata** in `.claude-plugin/plugin.json` — Defines skill activation and plugin configuration

## Skill Triggers

Each skill activates on specific phrases:
- **web-search**: "search with Gemini", "find current info about X", "what's the latest on Y"
- **diff-review**: "have Gemini review my changes", "get code review from Gemini", "review this diff"
- **plan-review**: "have Gemini review this plan", "get second opinion", "critique this plan"
- **codebase-analysis**: "analyze this codebase", "map dependencies"

## Important Constraints

1. **Gemini cannot run commands** — Claude must execute all shell commands and save output to files for Gemini to review
2. **File access limited to workspace** — Gemini can only read files within the project directory (not `/tmp/` or `~/.claude/plans/`)
3. **Requires sandbox bypass** — Use `dangerouslyDisableSandbox: true` when calling gemini via Bash tool due to EPERM errors
4. **Authentication required** — Gemini CLI must be installed and authenticated before using any skill

## Model Selection

- Default model (Gemini 3 Pro) for deep analysis, reviews, and complex tasks
- Use `-m gemini-2.5-flash` for faster, lower-priority searches

## Integration Pattern

When using any Gemini skill:
1. Save required data to project root (diffs, plans, etc.)
2. Call gemini CLI with appropriate `--allowed-tools` flag
3. Clean up temporary files after Gemini completes
4. Present Gemini's feedback to the user without modification

## Additional Context

- `docs/superpowers/specs/` — Contains plugin specifications and design documents
- `gemini-review-spec.md` — Initial specification reference at project root