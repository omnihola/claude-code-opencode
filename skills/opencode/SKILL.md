---
name: opencode
description: Model-agnostic review skill using OpenCode CLI. Trigger with "review with opencode", "have opencode review", "get second opinion", "critique this", "review folder", "analyze directory", "scan project".
---

# OpenCode Review Skill

Use OpenCode CLI for high-quality, model-agnostic reviews of code, plans, diffs, and entire directories. All OpenCode calls are dispatched through sub-agents for context window isolation.

## Configuration

Read `.opencode-review.json` from the project root before every review. If the file is missing, use these defaults silently. If the file is present but contains invalid JSON, fail-fast: "`.opencode-review.json` is malformed — fix the JSON syntax or delete it to use defaults."

```json
{
  "model": "anthropic/claude-sonnet-4-6",
  "max_files_per_batch": 20,
  "max_concurrent_agents": 5,
  "exclude_patterns": ["node_modules", ".git", "dist", ".claude-plugin"]
}
```

If the user specifies a model inline (e.g., "review with opencode using `google/gemini-2.5-pro`"), override the config value for this invocation only.

## Trigger Phrases and Mode Selection

| Phrase | Default Mode |
|--------|-------------|
| "review with opencode" | single or directory |
| "have opencode review" | single or directory |
| "get second opinion" | single-file |
| "critique this" | single-file |
| "review folder" | directory |
| "analyze directory" | directory |
| "scan project" | directory |

**Disambiguation rule** for "single or directory" phrases:
1. User provides a path to a directory → directory mode
2. User provides a path to a file → single-file mode
3. User references inline content (e.g., "review this diff") → single-file mode
4. Ambiguous → ask: "Should I review a specific file or the entire directory?"

## Sub-Agent Rule

**All `opencode run` calls go through sub-agents, always.** Never call `opencode run` directly from the main session — this applies to both single-file and directory modes.

## Single-File / Content Review

1. Read config, resolve model
2. Determine input:
   - If a file path is given, use it directly with `-f path`
   - If content is inline (pasted diff, code block, etc.), save to `.opencode-review-input.tmp` in project root
3. Dispatch one sub-agent with this task:
   - Run: `opencode run "Review the attached content. [user's specific focus if any]" -f <file> -m <provider/model>` (use `dangerouslyDisableSandbox: true`)
   - For multi-line prompts use heredoc syntax
   - Delete `.opencode-review-input.tmp` after completion (success or failure)
4. **On failure:** surface the full error immediately and stop
5. Present output without filtering or editing it — add the header block but do not modify, summarize, or omit any of OpenCode's output:

```
=== OpenCode Review: [file path or "inline content"] ===
Model: [provider/model]

[sub-agent output]
```

## Directory Review

1. Read config: model, max_files_per_batch, max_concurrent_agents, exclude_patterns
2. Discover files:
   - In a git repo: run `git ls-files` (respects .gitignore automatically)
   - Fallback: `find . -type f` filtered by exclude_patterns using quoted patterns, e.g.:
     `find . -type f -not -path "./node_modules/*" -not -path "./.git/*"`
3. Group files into batches of `max_files_per_batch`, grouped by **top-level directory** (e.g., `src/components/Button.tsx` and `src/utils/helpers.ts` both belong to the `src/` group; `tests/unit/foo.test.ts` belongs to `tests/`). Files at the root with no parent directory form their own group.
4. If total batches > max_concurrent_agents, split into sequential waves of max_concurrent_agents each. Wait for a full wave to complete before dispatching the next wave
5. Dispatch parallel sub-agents (one per batch in the current wave):
   - Each sub-agent runs: `opencode run "Review these files for quality, bugs, and improvement opportunities. [user's focus if specified]" -f file1 -f file2 ... -m <provider/model>` (use `dangerouslyDisableSandbox: true`)
   - Sub-agents are independent — no shared state between them
6. **On sub-agent failure:** record the failed batch and error; continue processing remaining batches (partial results)
7. After all waves complete, synthesize results into a unified report:

```
=== OpenCode Review: [target path] ===
Model: [provider/model]

## Summary
[Synthesized overview of all findings]

## [Group 1 — e.g., src/]
[Sub-agent output for that batch]

## [Group 2 — e.g., tests/]
[Sub-agent output for that batch]

## Failed Batches (if any)
[List failed batches and error messages]

## Recommendations
[Actionable items synthesized from all batches, prioritized]
```

## Error Handling

| Scenario | Behavior |
|----------|----------|
| `opencode` not installed | Fail-fast: "OpenCode CLI not found. Install with: `npm install -g opencode-ai`" |
| Auth failure | Fail-fast: "OpenCode authentication failed. Run: `opencode providers login`" |
| No files found (directory) | Fail-fast: "No files found in [path] matching current filters" |
| Config file missing | Use defaults silently |
| Config file present but malformed | Fail-fast: "`.opencode-review.json` is malformed — fix JSON or delete it" |
| Sub-agent error (single-file) | Fail-fast, surface full error |
| Sub-agent error (directory) | Note failure in synthesis, continue other batches |

## Constraints

1. **Sub-agents only** — all `opencode run` calls go through sub-agents
2. **Feedback only** — OpenCode critiques, Claude Code writes/modifies
3. **`dangerouslyDisableSandbox: true`** — required for OpenCode filesystem access
4. **Temp file cleanup** — always delete `.opencode-review-input.tmp` when done (use trap/try-finally so cleanup runs even on sub-agent failure)
