# OpenCode Review Plugin — Design Spec

**Date:** 2026-03-18
**Status:** Approved
**Replaces:** gemini (v3.0.0) plugin

---

## Overview

A Claude Code plugin that uses OpenCode CLI as a model-agnostic review harness. Replaces the Gemini-specific `gemini` and `gemini-folder` skills with a single unified `opencode` skill. All OpenCode calls are dispatched through sub-agents for context window isolation.

---

## Goals

- Replace Gemini CLI dependency with OpenCode CLI
- Support any AI provider (`anthropic/`, `openai/`, `google/`, etc.) via `provider/model` config
- Consolidate two skills into one unified skill
- Use sub-agents for all OpenCode invocations (single-file and directory)

---

## Architecture

### File Structure

```
.claude-plugin/plugin.json          ← update skills list, bump to v4.0.0
skills/opencode/SKILL.md            ← new unified skill
references/setup.md                 ← updated for opencode install/auth
references/commands.md              ← updated CLI reference
.opencode-review.json               ← default config (committed to repo)
```

**Removed:** `skills/gemini/`, `skills/gemini-folder/`, `.gemini-config.json`

### Config File

`.opencode-review.json` (committed to repo, one per project):

```json
{
  "model": "anthropic/claude-sonnet-4-6",
  "max_files_per_batch": 20,
  "max_concurrent_agents": 5,
  "exclude_patterns": ["node_modules", ".git", "dist", ".claude-plugin"]
}
```

| Field | Description | Default |
|-------|-------------|---------|
| `model` | Provider/model string for opencode | `anthropic/claude-sonnet-4-6` |
| `max_files_per_batch` | Max files per sub-agent batch (directory mode) | `20` |
| `max_concurrent_agents` | Cap on parallel sub-agents in directory mode | `5` |
| `exclude_patterns` | Directories/patterns to skip | `["node_modules", ".git", "dist", ".claude-plugin"]` |

**Note:** File size limits are not enforced at the plugin level — OpenCode handles oversized files internally. If a sub-agent errors due to file size, it is treated as a batch failure (partial results in directory mode, fail-fast in single-file mode).

Model can be overridden inline in the trigger phrase (e.g., "review with opencode using `google/gemini-2.5-pro`").

---

## Skill: `opencode`

### Triggers

| Phrase | Mode |
|--------|------|
| "review with opencode" | single or directory (see disambiguation below) |
| "have opencode review" | single or directory (see disambiguation below) |
| "get second opinion" | single |
| "critique this" | single |
| "review folder" | directory |
| "analyze directory" | directory |
| "scan project" | directory |

**Disambiguation rule** for "single or directory" triggers:
1. If the user provides a path that resolves to a directory → directory mode
2. If the user provides a path that resolves to a file → single-file mode
3. If the user provides no path but references content in the conversation (e.g., "review this diff") → single-file mode
4. If ambiguous, ask the user: "Should I review a specific file or the entire directory?"

### Single-File / Content Flow

1. Read `.opencode-review.json`; extract `model` (fallback: `anthropic/claude-sonnet-4-6`)
2. If user specified a model inline, override config value
3. Dispatch **one sub-agent** with:
   - The review prompt
   - The target file path, OR if content is inline (e.g., a pasted diff), save it to `.opencode-review-input.tmp` in the project root first
   - The resolved `provider/model` string
4. Sub-agent executes: `opencode run "review prompt" -f file -m provider/model`
   - For multi-line prompts, use a heredoc: `opencode run -f file -m model << 'EOF'\n...\nEOF`
   - **Implementer note:** Verify `-f` flag and positional argument ordering against `opencode run --help` before writing SKILL.md. The `-f`/`--file` flag accepts an array; repeated `-f file1 -f file2` is the correct multi-file syntax per current CLI output.
   - Temp file `.opencode-review-input.tmp` must be deleted after the sub-agent completes (whether success or failure)
5. **On failure:** surface error immediately, stop (fail-fast)
6. Present sub-agent output to user unmodified

### Directory Flow

1. Read `.opencode-review.json`; extract `model`, `max_files_per_batch`, `exclude_patterns`
2. Override model if specified inline
3. Discover files:
   - Use `git ls-files` if in a git repo (respects `.gitignore`)
   - Fallback: `find` with exclude patterns applied
4. Group files into batches of `max_files_per_batch`, grouped semantically by directory
5. Dispatch **parallel sub-agents** (one per batch, capped at `max_concurrent_agents`):
   - Each sub-agent calls: `opencode run "review prompt" -f file1 -f file2 ... -m provider/model`
   - Sub-agents are independent — no shared state
   - If total batches exceed `max_concurrent_agents`, process in sequential waves (wait for all agents in a wave to complete before dispatching the next wave; a failed batch in a wave does not block the next wave)
6. **On sub-agent failure:** note the failed batch in synthesis output, continue with remaining results (partial results)
7. Main agent synthesizes all sub-agent results into a unified report

### Sub-Agent Rule

**All OpenCode calls go through sub-agents, always.** No direct `opencode run` calls from the main session. This applies to both single-file and directory modes.

### Output Format

**Single-file:** Sub-agent output presented with a minimal header for consistency:
```
=== OpenCode Review: [file path] ===
Model: [provider/model]

[sub-agent output]
```

**Directory:**
```
=== OpenCode Review: [target path] ===
Model: [provider/model]

## Summary
[Synthesized overview]

## [Group 1 — e.g., src/]
[Sub-agent output for batch]

## [Group 2 — e.g., tests/]
[Sub-agent output for batch]

## Failed Batches (if any)
[List of batches that errored and why]

## Recommendations
[Actionable items synthesized from all batches]
```

---

## Error Handling

| Scenario | Mode | Behavior |
|----------|------|----------|
| `opencode` not installed | Both | Fail-fast, show install instructions |
| Auth failure | Both | Fail-fast, show `opencode providers login` instructions |
| Sub-agent errors | Single-file | Fail-fast, surface full error |
| Sub-agent errors | Directory | Note failure in synthesis, continue with other batches |
| Config file missing | Both | Use defaults silently |
| No files found | Directory | Fail-fast with clear message |

---

## plugin.json Changes

Only `version`, `skills`, `description`, and `keywords` change. All other fields (`name`, `author`, `license`) are preserved as-is. The full updated file should look like:

```json
{
  "name": "omnihola",
  "description": "OpenCode CLI integration: model-agnostic review skill for code, plans, and directories. Supports any AI provider via provider/model config.",
  "version": "4.0.0",
  "author": {
    "name": "robbyt",
    "email": "robbyt@robbyt.net"
  },
  "license": "MIT",
  "keywords": [
    "opencode",
    "ai",
    "code-review",
    "plan-review",
    "directory-review",
    "model-agnostic",
    "multi-provider"
  ],
  "skills": ["./skills/opencode"]
}
```

---

## Migration Notes

- Delete `skills/gemini/` and `skills/gemini-folder/`
- Delete `.gemini-config.json`
- Add `.opencode-review.json` with project-appropriate model
- Update `references/setup.md` and `references/commands.md`
- Users must have OpenCode CLI installed: `npm install -g opencode-ai` or via brew
- `plugin.json` retains all existing fields (`description`, `author`, `license`, `keywords`) — only `version` and `skills` array change
- **Sandbox bypass:** OpenCode requires filesystem write access for session/tmp data. Use `dangerouslyDisableSandbox: true` when calling `opencode run` via Bash tool, same as the previous Gemini integration.
