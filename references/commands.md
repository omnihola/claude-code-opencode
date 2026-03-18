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
