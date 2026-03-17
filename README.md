# Gemini Code Plugin for Claude Code

A Claude Code plugin that integrates Google Gemini CLI to provide unified review capabilities across multiple content types and domains.

## Features

- **Unified Review Skill** (`gemini:review`) - Auto-detects content type and domain
- **Content Types**: Code, Plan, Academic, Technical, Research, Mathematics
- **Domain Expertise**: Chemistry, Materials, Physics, Biology, Software Engineering, Mathematics
- **Web Search** - Real-time web research capability
- **Map-Reduce** - Handles large files efficiently

## Installation

```bash
# Clone the repository
git clone <repo-url>

# Ensure Gemini CLI is installed and authenticated
gemini auth
```

## Quick Start

```bash
# Review code - auto-detected
python skills/review/executor.py src/main.py "review this code" .

# Review with explicit domain
python skills/review/executor.py research/paper.pdf "review as a chemist" .
```

## Skills

| Skill | Description |
|-------|-------------|
| `gemini:review` | Unified review with auto-detection (v3.0) |
| `gemini:web-search` | Web search capability |

## Deprecated Skills

The following skills are deprecated in favor of the unified `gemini:review`:
- `diff-review`
- `plan-review`
- `codebase-analysis`

## Configuration

See `references/setup.md` for installation and authentication details.

## Version

3.0.0