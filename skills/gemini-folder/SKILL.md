---
name: gemini-folder
description: Review entire folder/directory with Gemini using sub-agents. Trigger with "review folder", "analyze directory", "scan project".
---

# Gemini Folder Review Skill

Review entire directories using Gemini with parallel sub-agents for comprehensive analysis.

## Quick Usage

```bash
# Review current directory
gemini-folder .

# Review specific folder
gemini-folder ./src

# Review with specific focus
gemini-folder . "focus on security issues"
```

## How It Works

### 1. File Discovery
- Uses `git ls-files` if in git repo (respects .gitignore)
- Falls back to `find` with exclude patterns
- Filters by file size limits from config

### 2. Grouping Strategy
Files are grouped into:
- **Root files** - files in the target directory
- **src/** - source code
- **tests/** - test files
- **docs/** - documentation
- **other/** - everything else

### 3. Sub-Agent Dispatch
- Dispatches up to 3 parallel agents (configurable)
- Each agent reviews its assigned group
- Uses gemini CLI with the configured model

### 4. Synthesis
- Stage 1: Each agent writes a group summary
- Stage 2: Main agent synthesizes all summaries into unified feedback

## Configuration

Edit `.gemini-config.json`:

| Setting | Description | Default |
|---------|-------------|---------|
| `model` | Gemini model to use | gemini-3.1-pro-preview |
| `concurrency_limit` | Max parallel agents | 3 |
| `timeouts.default` | Timeout per agent | 120s |
| `file_limits.text_max_bytes` | Max text file size | 2MB |
| `exclude_patterns` | Directories to skip | node_modules, .git, etc. |

## Example Output

```
=== Folder Review: ./src ===

## Summary
[Synthesized overview of the codebase]

## src/ (Source Files)
[Detailed review of source code]

## tests/ (Test Files)
[Detailed review of tests]

## Recommendations
[Actionable items based on analysis]
```

## Requirements

- Gemini CLI installed and authenticated (`gemini auth`)
- Config file at `.gemini-config.json`
