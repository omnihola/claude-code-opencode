# OpenCode Integration Patterns

Shared patterns for the opencode review skill.

## Core Principle

Claude Code handles all code writing, file operations, and command execution.
OpenCode provides second opinions, reviews, and analysis. The consultant pattern:
**Claude writes, OpenCode critiques.**

## Model Selection

```
Deep analysis or complex review?
├── Yes → Use default from .opencode-review.json (e.g., anthropic/claude-sonnet-4-6)
└── No  → Use a faster/cheaper model (e.g., anthropic/claude-haiku-4-5)
```

Override inline: "review with opencode using `google/gemini-2.5-pro`"

## Sub-Agent Pattern

All OpenCode calls must go through sub-agents:

```
Main Claude session
  └── dispatch sub-agent
        └── sub-agent calls: opencode run "prompt" -f file -m model
        └── sub-agent returns output
  └── main session presents result
```

This protects the main context window from large review outputs.

## Batching for Directory Reviews

Group files semantically (by parent directory) rather than arbitrarily:

```
100 files in repo
├── src/ (30 files) → batch 1 (if ≤ max_files_per_batch)
├── tests/ (25 files) → batch 2
├── docs/ (10 files) → batch 3
└── root files (5 files) → batch 4
```

Dispatch batches in parallel waves, capped by `max_concurrent_agents`.

## Temp File Convention

When content is inline (not a file path), save to `.opencode-review-input.tmp`:

```bash
# Write inline content
echo "$content" > .opencode-review-input.tmp

# Pass to opencode via sub-agent
opencode run "Review this" -f .opencode-review-input.tmp -m anthropic/claude-sonnet-4-6

# Always clean up
rm -f .opencode-review-input.tmp
```

## Validation

Always validate OpenCode's recommendations:
1. **Test suggestions before applying** — don't blindly implement feedback
2. **Consider project context** — OpenCode may miss project-specific constraints
3. **Use Claude's judgment** — evaluate OpenCode's output critically

## Best Practices

**Use OpenCode for:**
- Code review and security audits
- Plan critique and risk analysis
- Architecture second opinions
- Directory-wide quality analysis

**Don't use OpenCode for:**
- Primary code generation (Claude Code's job)
- File operations (use Claude Code's tools)
- Running build/test commands (use Claude Code's Bash tool)
