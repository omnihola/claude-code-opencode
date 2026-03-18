# omnihola — Gemini Plugin for Claude Code

A Claude Code plugin that integrates Google Gemini CLI to provide review capabilities across code, plans, and entire directories.

## Skills

| Skill | Trigger phrases | Description |
|-------|----------------|-------------|
| `omnihola:gemini` | "review with gemini", "have gemini review", "get second opinion", "critique this" | Review a file or content with Gemini |
| `omnihola:gemini-folder` | "review folder", "analyze directory", "scan project" | Review an entire directory using parallel sub-agents |

## Installation

```bash
# Clone the repository
git clone https://github.com/omnihola/claude-code-gemini.git

# Ensure Gemini CLI is installed and authenticated
gemini auth
```

Then install the plugin in Claude Code:

```bash
claude plugin install ./claude-code-gemini
```

## Quick Start

Just ask Claude Code naturally:

```
"Have Gemini review my changes"
"Get a second opinion on this plan"
"Review the src/ folder with Gemini"
```

## Configuration

Settings are stored in `.gemini-config.json` at the project root:

| Setting | Description | Default |
|---------|-------------|---------|
| `model` | Gemini model to use | `gemini-3.1-pro-preview` |
| `concurrency_limit` | Max parallel agents (folder review) | `3` |
| `timeouts.default` | Request timeout (seconds) | `120` |
| `file_limits.text_max_bytes` | Max text file size | `2MB` |

See `references/setup.md` for full setup and troubleshooting.

## Version

3.0.0
