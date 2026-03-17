---
name: review
description: Unified Gemini review skill with auto-detection of content type and domain. Trigger with "review with Gemini", "have Gemini review", "get second opinion", "critique this". Replaces diff-review, plan-review, web-search, and codebase-analysis skills.
---

# Gemini Review Skill v3.0

Unified review system that auto-detects content type and domain expertise, providing tailored feedback across multiple disciplines.

## Quick Start

```bash
# Review a file - auto-detects content type
python skills/review/executor.py src/main.py "review this code" /path/to/workspace

# Review a plan - auto-detected as plan type
python skills/review/executor.py ~/.claude/plans/feature.md "review this plan" /path/to/workspace

# Review with explicit domain override
python skills/review/executor.py research/paper.pdf "review as a chemist" /path/to/workspace
```

## Auto-Detection

### Content Types
| Type | Detection | Review Format |
|------|-----------|---------------|
| Code | .py, .js, .ts, etc. | Issues, security, performance |
| Diff | .diff, .patch, git diff | Changed lines, impact |
| Plan | plans/ path, keywords | Completeness, risks, alternatives |
| Academic | .pdf, .tex, keywords | Structure, methodology, clarity |
| Technical | docs/ path, keywords | Accuracy, completeness, best practices |
| Research | keywords | Methodology, evidence, conclusions |
| Mathematics | .tex, math keywords | Theory, proof, notation |
| General | Fallback | Context-appropriate |

### Domain Expertise
| Domain | Triggers | Focus |
|--------|----------|-------|
| Default | None | General best practices |
| Chemistry | chemist, molecular, reaction | Scientific accuracy |
| Materials | materials, composite, polymer | Properties, processing |
| Physics | physics, quantum, thermodynamic | Physical correctness |
| Biology | biology, protein, cellular | Biological accuracy |
| Software Engineering | software, code, architecture | Code quality |
| Mathematics | math, theorem, proof | Mathematical correctness |
| Custom | Any explicit specification | Domain-specific |

## Usage Patterns

### Auto-Detection
```bash
# Code - detected by .py extension
"Review src/main.py"

# Plan - detected by path
"Review ~/.claude/plans/feature.md"

# Academic - detected by .pdf
"Review research/paper.pdf"
```

### Explicit Override
```bash
# Specify domain
"Review this as a chemist"
"From materials engineering perspective, review this"

# Specify content type + domain
"Code review from a software engineering perspective"
```

### Multi-File
```bash
# Review directory
"Review all changes in src/"
```

## Implementation

### Components
- `detector.py` - Content type and domain detection
- `executor.py` - Gemini CLI invocation with map-reduce
- `config.py` - Configuration constants
- `templates/` - Content-type-specific prompt templates

### Security
- Path sanitization prevents directory traversal
- File size limits prevent resource exhaustion
- Read-only operation (no sandbox bypass needed)

## Constraints

1. **Feedback only** - Gemini provides critique, no changes
2. **Workspace limited** - Cannot access files outside project
3. **Size limits** - 2MB text, 20MB binary, chunking for larger
4. **Authentication** - Gemini CLI must be authenticated

## Deprecation Notice

The following skills are deprecated in favor of this unified skill:
- `diff-review` - Use `gemini:review` instead
- `plan-review` - Use `gemini:review` instead
- `web-search` - Still available separately
- `codebase-analysis` - Use `gemini:review` instead
