# OpenCode Review Plugin Implementation Plan

> **STATUS: COMPLETED** — This plan was fully executed on 2026-03-18. All tasks are done and committed. This document is a historical reference. Do not re-execute tasks — the workspace is already in the post-migration state (`skills/gemini/` and `.gemini-config.json` have been deleted, `skills/opencode/SKILL.md` exists, etc.).

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the Gemini CLI plugin with a unified, model-agnostic OpenCode CLI review skill.

**Architecture:** A single `skills/opencode/SKILL.md` replaces both `skills/gemini/` and `skills/gemini-folder/`. All `opencode run` calls are dispatched through sub-agents (for context window isolation). Configuration lives in `.opencode-review.json`. The plugin supports any AI provider via `provider/model` strings.

**Tech Stack:** Bash, OpenCode CLI (`opencode run`), Claude Code plugin system, JSON config

**Spec:** `docs/superpowers/specs/2026-03-18-opencode-review-design.md`

---

## File Map

| Action | File | Responsibility |
|--------|------|----------------|
| Create | `skills/opencode/SKILL.md` | Unified review skill instructions |
| Create | `.opencode-review.json` | Default config (model, batching, excludes) |
| Modify | `.claude-plugin/plugin.json` | Update skills list, version, description, keywords |
| Modify | `references/setup.md` | OpenCode install/auth instructions |
| Modify | `references/commands.md` | OpenCode CLI quick reference |
| Modify | `references/patterns.md` | OpenCode integration patterns |
| Modify | `tests/test.sh` | Update to check opencode skill, remove gemini refs |
| Modify | `CLAUDE.md` | Update project description |
| Modify | `README.md` | Update user-facing docs |
| Delete | `skills/gemini/` (directory) | Replaced by skills/opencode/SKILL.md |
| Delete | `skills/gemini-folder/` (directory, includes executor.sh) | Consolidated into skills/opencode/SKILL.md |
| Delete | `.gemini-config.json` | Replaced by .opencode-review.json |
| Decision | `gemini-review-spec.md` (project root) | Legacy Gemini spec — move to docs/archive/ or delete |

---

## Task 1: Update tests first (TDD)

Update `tests/test.sh` to reflect the new structure **before** creating any new files. Running the updated tests should fail, proving the tests are real guards.

**Files:**
- Modify: `tests/test.sh`

- [ ] **Step 1: Read the current test.sh to understand all sections**

Run: `cat -n tests/test.sh`
Note which sections reference `gemini` CLI, skill names, and integration tests.

- [ ] **Step 2: Rewrite tests/test.sh**

Replace the full file with the following content:

```bash
#!/usr/bin/env bash
# Test script for omnihola opencode plugin
# Run from the plugin root directory

set -eo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$(dirname "$SCRIPT_DIR")"
PLUGIN_NAME=$(basename "$PLUGIN_DIR")
TEST_DIR="$PLUGIN_DIR/tests"

cleanup() {
    rm -f "$TEST_DIR/tmp/integration-test-"*.txt
    rm -f "$TEST_DIR/tmp/test."*
}
trap cleanup EXIT

# Resolve claude CLI path
if command -v claude >/dev/null 2>&1; then
    CLAUDE_CMD="claude"
elif [ -x "$HOME/.claude/local/claude" ]; then
    CLAUDE_CMD="$HOME/.claude/local/claude"
else
    CLAUDE_CMD=""
fi

# Check for opencode CLI
if command -v opencode >/dev/null 2>&1; then
    OPENCODE_CMD="opencode"
elif [ -x "$HOME/.opencode/bin/opencode" ]; then
    OPENCODE_CMD="$HOME/.opencode/bin/opencode"
else
    OPENCODE_CMD=""
fi

# Check for python3 (required for JSON validation tests)
if ! command -v python3 >/dev/null 2>&1; then
    echo "Warning: python3 not found — JSON validation tests will be skipped"
    PYTHON3_CMD=""
else
    PYTHON3_CMD="python3"
fi

INTEGRATION_TEST_TIMEOUT=300

run_with_timeout() {
    local timeout_secs="$1"
    local output_file="$2"
    shift 2
    ( "$@" 2>&1 | tee "$output_file" ) &
    local pid=$!
    (sleep "$timeout_secs" && kill -9 "$pid" 2>/dev/null) &
    local killer=$!
    wait "$pid" 2>/dev/null
    local result=$?
    kill "$killer" 2>/dev/null
    wait "$killer" 2>/dev/null
    return "$result"
}

TESTS_RUN=0
TESTS_PASSED=0
TESTS_SKIPPED=0

run_test() {
    local test_name="$1"
    TESTS_RUN=$((TESTS_RUN + 1))
    echo "  Running: $test_name"
}

pass_test() {
    echo -e "    ${GREEN}✓${NC} Passed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail_test() {
    local reason="$1"
    echo -e "    ${RED}✗${NC} $reason"
}

skip_test() {
    local reason="$1"
    echo -e "    ${YELLOW}⊘${NC} Skipped: $reason"
    TESTS_SKIPPED=$((TESTS_SKIPPED + 1))
}

echo "Running validation tests for $PLUGIN_NAME..."
echo

# --- Structural validation ---

run_test "Validate plugin with claude CLI"
if [ -z "$CLAUDE_CMD" ]; then
    skip_test "claude CLI not found"
else
    if "$CLAUDE_CMD" plugin validate "$PLUGIN_DIR"; then
        pass_test
    else
        fail_test "Plugin validation failed"
        exit 1
    fi
fi

SHARED_REFS=("setup.md" "commands.md" "patterns.md")
for ref_file in "${SHARED_REFS[@]}"; do
    run_test "Verify shared reference $ref_file exists"
    if [ -f "$PLUGIN_DIR/references/$ref_file" ]; then
        pass_test
    else
        fail_test "$ref_file missing from references/"
        exit 1
    fi
done

run_test "Verify opencode skill exists with frontmatter"
SKILL_FILE="$PLUGIN_DIR/skills/opencode/SKILL.md"
if [ ! -f "$SKILL_FILE" ]; then
    fail_test "skills/opencode/SKILL.md not found"
    exit 1
fi
if ! head -20 "$SKILL_FILE" | grep -q "^name:"; then
    fail_test "skills/opencode/SKILL.md missing 'name' frontmatter"
    exit 1
fi
if ! head -20 "$SKILL_FILE" | grep -q "^description:"; then
    fail_test "skills/opencode/SKILL.md missing 'description' frontmatter"
    exit 1
fi
pass_test

run_test "Verify old gemini skills are removed"
if [ -d "$PLUGIN_DIR/skills/gemini" ] || [ -d "$PLUGIN_DIR/skills/gemini-folder" ]; then
    fail_test "Old gemini skills still present — delete skills/gemini/ and skills/gemini-folder/"
    exit 1
fi
pass_test

run_test "Verify .opencode-review.json config exists"
if [ ! -f "$PLUGIN_DIR/.opencode-review.json" ]; then
    fail_test ".opencode-review.json not found"
    exit 1
fi
if [ -z "$PYTHON3_CMD" ]; then
    skip_test "python3 not found — skipping JSON syntax validation"
elif ! "$PYTHON3_CMD" -c "import json,sys; json.load(open('$PLUGIN_DIR/.opencode-review.json'))" 2>/dev/null; then
    fail_test ".opencode-review.json is not valid JSON"
    exit 1
else
    pass_test
fi

run_test "Verify .opencode-review.json has required fields"
# Uses python3 json.load() which validates both JSON syntax AND key presence.
# json.load() will raise an exception on malformed JSON (invalid syntax, single
# quotes, trailing commas, etc.), causing the test to fail with a clear message.
if [ -z "$PYTHON3_CMD" ]; then
    skip_test "python3 not found — skipping field validation"
else
    REQUIRED_FIELDS=("model" "max_files_per_batch" "max_concurrent_agents" "exclude_patterns")
    for field in "${REQUIRED_FIELDS[@]}"; do
        if ! "$PYTHON3_CMD" -c "import json,sys; d=json.load(open('$PLUGIN_DIR/.opencode-review.json')); sys.exit(0 if '$field' in d else 1)" 2>/dev/null; then
            fail_test ".opencode-review.json missing field: $field"
            exit 1
        fi
    done
    pass_test
fi

run_test "Verify old .gemini-config.json is removed"
if [ -f "$PLUGIN_DIR/.gemini-config.json" ]; then
    fail_test ".gemini-config.json still present — delete it"
    exit 1
fi
pass_test

run_test "Verify plugin.json references opencode skill"
if ! grep -q '"./skills/opencode"' "$PLUGIN_DIR/.claude-plugin/plugin.json"; then
    fail_test "plugin.json does not reference ./skills/opencode"
    exit 1
fi
if grep -q '"./skills/gemini"' "$PLUGIN_DIR/.claude-plugin/plugin.json"; then
    fail_test "plugin.json still references old ./skills/gemini"
    exit 1
fi
pass_test

# --- Integration test ---

run_test "End-to-end: opencode skill triggered by 'review with opencode'"
if [ -z "$CLAUDE_CMD" ]; then
    skip_test "claude CLI not found"
elif [ -z "$OPENCODE_CMD" ]; then
    skip_test "opencode CLI not found"
elif ! "$OPENCODE_CMD" run "respond with just the word HELLO" --format json -m anthropic/claude-haiku-4-5 >/dev/null 2>&1; then
    skip_test "opencode CLI not authenticated or not working"
else
    mkdir -p "$TEST_DIR/tmp"
    TEST_OUTPUT="$TEST_DIR/tmp/integration-test-$$.txt"
    TEST_FILE="$TEST_DIR/tmp/test.py"

    cat > "$TEST_FILE" << 'PYEOF'
def add(a, b):
    return a + b
PYEOF

    TEST_PROMPT="Use the omnihola:opencode skill to review the file at tests/tmp/test.py. Report what OpenCode found."

    if run_with_timeout "$INTEGRATION_TEST_TIMEOUT" "$TEST_OUTPUT" \
        "$CLAUDE_CMD" --plugin-dir "$PLUGIN_DIR" \
        --permission-mode bypassPermissions \
        --tools "Bash,Agent" \
        --print "$TEST_PROMPT"; then
        if grep -qi "opencode\|review" "$TEST_OUTPUT" && [ -s "$TEST_OUTPUT" ]; then
            pass_test
        else
            fail_test "Output doesn't contain expected OpenCode response"
            rm -f "$TEST_OUTPUT" "$TEST_FILE"
            exit 1
        fi
    else
        fail_test "claude CLI execution failed or timed out"
        rm -f "$TEST_OUTPUT" "$TEST_FILE"
        exit 1
    fi

    rm -f "$TEST_OUTPUT" "$TEST_FILE"
fi

echo
if [ "$((TESTS_PASSED + TESTS_SKIPPED))" -eq "$TESTS_RUN" ]; then
    if [ "$TESTS_SKIPPED" -gt 0 ]; then
        echo -e "${GREEN}All tests passed!${NC} ($TESTS_PASSED/$TESTS_RUN, $TESTS_SKIPPED skipped)"
    else
        echo -e "${GREEN}All tests passed!${NC} ($TESTS_PASSED/$TESTS_RUN)"
    fi
    exit 0
else
    echo -e "${RED}Some tests failed.${NC} ($TESTS_PASSED/$TESTS_RUN passed, $TESTS_SKIPPED skipped)"
    exit 1
fi
```

- [ ] **Step 3: Run tests to confirm they fail (expected)**

Run: `cd /Users/macbookpro/Documents/claude-code-opencode && bash tests/test.sh 2>&1 | head -40`
Expected: Tests for `skills/opencode/SKILL.md`, `.opencode-review.json`, and old-file-removal should FAIL.
If all pass, the tests aren't guarding what they should — re-check step 2.

- [ ] **Step 4: Commit the updated tests**

```bash
git add tests/test.sh
git commit -m "test: update test.sh for opencode skill structure"
```

---

## Task 2: Create the unified opencode skill

**Files:**
- Create: `skills/opencode/SKILL.md`

- [ ] **Step 0: Pre-flight — confirm opencode CLI is available**

Run: `which opencode || echo "NOT FOUND"`
Expected: a path (e.g., `/Users/.../.opencode/bin/opencode`).
If NOT FOUND: stop and instruct the user to install OpenCode CLI (`npm install -g opencode-ai`) before continuing. The SKILL.md can still be written, but it cannot be tested until opencode is installed.

- [ ] **Step 2: Verify opencode run flag syntax**

Run: `opencode run --help`
Confirm the correct positioning of the prompt (positional), `-f`/`--file` (repeatable array), and `-m`/`--model` flags.
If the ordering differs from `opencode run "prompt" -f file -m model`, adjust all command examples in Step 3 accordingly before writing the file.

- [ ] **Step 3: Create skills/opencode/ directory and SKILL.md**

Write `skills/opencode/SKILL.md` with the following content:

````markdown
---
name: opencode
description: Model-agnostic review skill using OpenCode CLI. Trigger with "review with opencode", "have opencode review", "get second opinion", "critique this", "review folder", "analyze directory", "scan project".
---

# OpenCode Review Skill

Use OpenCode CLI for high-quality, model-agnostic reviews of code, plans, diffs, and entire directories. All OpenCode calls are dispatched through sub-agents for context window isolation.

## Configuration

Read `.opencode-review.json` from the project root before every review.
- If the file is **missing**: use these defaults silently (no warning)
- If the file **exists but is malformed** (invalid JSON or missing required keys): fail-fast with a clear message, e.g. "`.opencode-review.json` is not valid JSON — please fix it or delete it to use defaults"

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
   - Fallback (non-git): `find . -type f` with explicit exclusions built from `exclude_patterns`. Quote each pattern to handle spaces: `find . -type f $(printf ' -not -path "./%s/*"' "${exclude_patterns[@]}")`. Note: default patterns (`node_modules`, `.git`, etc.) contain no special characters; patterns with spaces or glob characters would need additional escaping
3. Group files into batches of `max_files_per_batch`, grouped by top-level directory — all files immediately under `src/` in one batch, all under `tests/` in another, all root-level files in a final batch. Files deeper than one level (e.g., `src/utils/helper.py`) belong to their top-level ancestor's batch (`src/`)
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
| Config file missing | Use defaults silently (no warning) |
| Config file present but malformed | Fail-fast: "`.opencode-review.json` is not valid JSON — fix it or delete it to use defaults" |
| Sub-agent error (single-file) | Fail-fast, surface full error |
| Sub-agent error (directory) | Note failure in synthesis, continue other batches |

## Constraints

1. **Sub-agents only** — all `opencode run` calls go through sub-agents
2. **Feedback only** — OpenCode critiques, Claude Code writes/modifies
3. **`dangerouslyDisableSandbox: true`** — required for OpenCode filesystem access
4. **Temp file cleanup** — always delete `.opencode-review-input.tmp` when done (both on success AND on failure — use a try/finally pattern or trap in the sub-agent)
````

- [ ] **Step 4: Verify the file was created**

Run: `head -5 skills/opencode/SKILL.md`
Expected: frontmatter with `name: opencode`

- [ ] **Step 5: Run tests — opencode skill check should now pass**

Run: `bash tests/test.sh 2>&1 | grep -A1 "opencode skill"`
Expected: `✓ Passed` for the opencode skill frontmatter test.

- [ ] **Step 6: Commit**

```bash
git add skills/opencode/SKILL.md
git commit -m "feat: add unified opencode review skill"
```

---

## Task 3: Create .opencode-review.json config

**Files:**
- Create: `.opencode-review.json`

- [ ] **Step 1: Write the config file**

Note: all keys and string values use **double quotes** as required by the JSON spec.

```json
{
  "model": "anthropic/claude-sonnet-4-6",
  "max_files_per_batch": 20,
  "max_concurrent_agents": 5,
  "exclude_patterns": ["node_modules", ".git", "dist", ".claude-plugin", "tests/tmp"]
}
```

- [ ] **Step 2: Run tests — config check should now pass**

Run: `bash tests/test.sh 2>&1 | grep -A1 "opencode-review.json"`
Expected: both config tests show `✓ Passed`

- [ ] **Step 3: Commit**

```bash
git add .opencode-review.json
git commit -m "feat: add .opencode-review.json config"
```

---

## Task 4: Update plugin.json

**Files:**
- Modify: `.claude-plugin/plugin.json`

- [ ] **Step 1: Read current plugin.json**

Run: `cat .claude-plugin/plugin.json`

- [ ] **Step 2: Write updated plugin.json**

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

- [ ] **Step 3: Run tests — plugin.json check should now pass**

Run: `bash tests/test.sh 2>&1 | grep -A1 "plugin.json"`
Expected: `✓ Passed`

- [ ] **Step 4: Commit**

```bash
git add .claude-plugin/plugin.json
git commit -m "feat: update plugin.json for opencode v4.0.0"
```

---

## Task 5: Delete old files

**Files:**
- Delete: `skills/gemini/SKILL.md`
- Delete: `skills/gemini-folder/SKILL.md`
- Delete: `skills/gemini-folder/executor.sh`
- Delete: `.gemini-config.json`

- [ ] **Step 1: Delete old skill directories and config using git rm**

```bash
git rm -r skills/gemini skills/gemini-folder
git rm .gemini-config.json
```

- [ ] **Step 2: Handle gemini-review-spec.md (legacy file at project root)**

Decision: move to `docs/archive/` to preserve history without cluttering the root:
```bash
mkdir -p docs/archive
git mv gemini-review-spec.md docs/archive/gemini-review-spec.md
```

- [ ] **Step 3: Run tests — old-file-removal tests should now pass**

Run: `bash tests/test.sh 2>&1 | grep -A1 "gemini"`
Expected: both "old gemini skills removed" and ".gemini-config.json removed" show `✓ Passed`

- [ ] **Step 4: Commit deletions and archive as two separate commits**

```bash
# Commit 1: deletions only — specify explicit paths to avoid committing staged git mv
git commit skills/gemini skills/gemini-folder .gemini-config.json \
    -m "chore: remove old gemini skills and config"

# Commit 2: archive move only
git commit docs/archive/gemini-review-spec.md \
    -m "docs: archive legacy gemini spec to docs/archive/"
```
Using explicit file paths in `git commit` prevents accidentally committing staged changes from other steps.

---

## Task 6: Update references/

**Files:**
- Modify: `references/setup.md`
- Modify: `references/commands.md`
- Modify: `references/patterns.md`

- [ ] **Step 1: Write references/setup.md**

````markdown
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
````

- [ ] **Step 2: Write references/commands.md**

````markdown
# OpenCode CLI Quick Reference

For complete documentation, see [official OpenCode docs](https://opencode.ai/docs).

## Basic Usage

```bash
opencode run "prompt" -m provider/model
```

## Common Options

| Option | Description |
|--------|-------------|
| `-m provider/model` | Model to use (e.g., `anthropic/claude-sonnet-4-6`) |
| `-f path` | Attach a file (repeatable: `-f file1 -f file2`) |
| `--format json` | Output raw JSON events |
| `-c` | Continue the last session |
| `-s session-id` | Continue a specific session |

## Multi-file Review

```bash
opencode run "Review these files" -f src/main.py -f src/utils.py -m anthropic/claude-sonnet-4-6
```

## Multi-line Prompts (Heredoc)

```bash
opencode run -f file.py -m anthropic/claude-sonnet-4-6 << 'EOF'
Review this file for:
1. Security vulnerabilities
2. Performance issues
3. Code style
EOF
```

## List Available Models

```bash
opencode models                    # All providers
opencode models anthropic          # Specific provider
```

## Session Management

```bash
opencode session list              # List sessions
opencode run "follow-up" -c        # Continue last session
```

## More Information

- Full CLI reference: `opencode --help`
- Official docs: https://opencode.ai/docs
````

- [ ] **Step 3: Write references/patterns.md**

````markdown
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
````

- [ ] **Step 4: Run tests — references check should still pass**

Run: `bash tests/test.sh 2>&1 | grep -A1 "reference"`
Expected: all three reference files show `✓ Passed`

- [ ] **Step 5: Commit**

```bash
git add references/setup.md references/commands.md references/patterns.md
git commit -m "docs: update references for opencode CLI"
```

---

## Task 7: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Read current CLAUDE.md**

Run: `cat CLAUDE.md`

- [ ] **Step 2: Update the file**

Replace all Gemini-specific content with OpenCode equivalents:
- Update Overview section to describe OpenCode CLI integration
- Update Architecture section: 2 skills → 1 unified skill, rename skill dirs
- Update Skill Triggers to match new `opencode` skill triggers
- Update Important Constraints: replace Gemini constraints with OpenCode ones
- Update Model Selection to use `provider/model` format
- Update Integration Pattern for OpenCode workflow
- Keep all sections, just update content

Key changes:
- "Google Gemini CLI" → "OpenCode CLI"
- "gemini" command → "opencode run" command
- "4 Skills" → "1 unified skill: opencode"
- `.gemini-config.json` → `.opencode-review.json`
- `gemini auth` → `opencode providers login`
- Model format: `gemini-3.1-pro-preview` → `provider/model` (e.g., `anthropic/claude-sonnet-4-6`)

- [ ] **Step 3: Verify no Gemini references remain**

Run: `grep -in "gemini" CLAUDE.md | grep -v "docs/archive/gemini-review-spec.md"`
Expected: no output. Lines referencing `docs/archive/gemini-review-spec.md` are acceptable and filtered out. Any other "gemini" reference must be fixed before committing.

- [ ] **Step 4: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: update CLAUDE.md for opencode plugin"
```

---

## Task 8: Update README.md

**Files:**
- Modify: `README.md`

- [ ] **Step 1: Read current README.md**

Run: `cat README.md`

- [ ] **Step 2: Rewrite README.md**

````markdown
# omnihola — OpenCode Review Plugin for Claude Code

A Claude Code plugin that uses OpenCode CLI as a model-agnostic review harness.
Review code, plans, diffs, and entire directories using any AI provider.

## Skills

| Skill | Trigger phrases | Description |
|-------|----------------|-------------|
| `omnihola:opencode` | "review with opencode", "have opencode review", "get second opinion", "critique this", "review folder", "analyze directory", "scan project" | Review files or directories using OpenCode CLI |

## Installation

```bash
# Clone the repository
git clone <repo-url>

# Ensure OpenCode CLI is installed and authenticated
npm install -g opencode-ai
opencode providers login
```

Then install the plugin in Claude Code:

```bash
claude plugin install ./claude-code-opencode
```

## Quick Start

Just ask Claude Code naturally:

```
"Have opencode review my changes"
"Get a second opinion on this plan"
"Review the src/ folder with opencode"
"Review with opencode using google/gemini-2.5-pro"
```

## Configuration

Settings are stored in `.opencode-review.json` at the project root:

| Setting | Description | Default |
|---------|-------------|---------|
| `model` | AI model in `provider/model` format | `anthropic/claude-sonnet-4-6` |
| `max_files_per_batch` | Max files per sub-agent batch (directory mode) | `20` |
| `max_concurrent_agents` | Max parallel sub-agents | `5` |
| `exclude_patterns` | Directories/patterns to skip | `["node_modules", ".git", "dist", ".claude-plugin", "tests/tmp"]` |

**Supported providers:** Anthropic, OpenAI, Google, and any other provider
supported by your OpenCode CLI installation.

See `references/setup.md` for full setup and troubleshooting.

## Version

4.0.0
````

- [ ] **Step 3: Commit**

```bash
git add README.md
git commit -m "docs: update README for opencode v4.0.0"
```

---

## Task 9: Full test suite validation

- [ ] **Step 1: Run the complete test suite**

Run: `cd /Users/macbookpro/Documents/claude-code-opencode && bash tests/test.sh`
Expected: All structural tests pass. Integration test passes or is skipped (if opencode not authenticated).

- [ ] **Step 2: If any test fails, fix the issue before proceeding**

Read the failure message, identify which file is missing or incorrect, fix it, re-run.

- [ ] **Step 3: Verify git log looks clean**

Run: `git log --oneline -10`
Expected: clean sequence of commits from this plan.

- [ ] **Step 4: Final commit if any uncommitted changes remain**

Run: `git status`
If clean: done.
If dirty: review the output carefully, stage only known-good files explicitly (not `git add -A`), then commit with an appropriate message.
