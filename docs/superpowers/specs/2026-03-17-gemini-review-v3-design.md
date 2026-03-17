# Gemini Review Skill v3.0 - Unified Review System

## Overview

A unified `gemini:review` skill that replaces the existing 4 skills (diff-review, plan-review, web-search, codebase-analysis) with a single, intelligent review system that auto-detects content type and domain expertise required.

## Core Design

### Single Entry Point
- **Skill name**: `gemini:review`
- **Triggers**: "review with Gemini", "have Gemini review", "get second opinion", "critique this"
- **Model**: `gemini-3.1-pro-preview` (upgradable)

### Auto-Detection System

#### Confidence Threshold
- **Default threshold**: 0.7 (70% confidence)
- **Below threshold**: Prompt user to confirm or clarify
- **No detection**: Default to "General" review type

**How confidence is calculated:**
- Extension-based detection (Code): confidence = 0.95 (high certainty)
- Path-based detection (Plan): confidence = 0.90
- Keyword-based detection (Academic, Technical): confidence = 0.70-0.85 based on keyword density
- Fallback (General): confidence = 0.50

**Keyword search scope**: Detection triggers are searched in the user's prompt/request only, not in file contents. This prevents false positives from variable names like `abstract_syntax_tree`.

#### Content Type Detection
| Type | Detection Method | Review Format |
|------|------------------|---------------|
| Code | File extension (.py, .js, .ts, .go, .java, .rs, .cpp, etc.) | Line-by-line analysis, bug detection, style |
| Diff/Git | `git diff` output, .diff files | Changed lines, impact assessment |
| Plan | `.md` files in plans/, "implementation plan" keywords | Completeness, risks, alternatives |
| Academic | .pdf, .tex, .md with "abstract", "methodology", "conclusion" | Structure, methodology, clarity |
| Technical | .md in docs/, "technical", "architecture" keywords | Clarity, accuracy, completeness |
| Research | "research", "study", "analysis" keywords | Methodology, evidence, conclusions |
| Mathematics | .tex, .math files, "theorem", "proof", "equation" | Mathematical notation, correctness |
| General | Fallback for uncategorized | Context-appropriate feedback |

#### Domain Detection
| Domain | Detection Triggers | Specialized Focus |
|--------|-------------------|-------------------|
| Default | No keywords specified | General best practices |
| Chemistry | "chemist", "chemical", "molecular", "reaction", "catalyst" | Chemistry notation, scientific accuracy |
| Materials | "materials", "material science", "composite", "polymer" | Materials properties, processing |
| Physics | "physics", "quantum", "thermodynamic", "mechanics" | Physical correctness, units |
| Biology | "biology", "bio", "protein", "cellular", "genetics" | Biological accuracy, terminology |
| Software Engineering | "software", "code", "backend", "frontend", "architecture" | Code quality, architecture patterns |
| Mathematics | "math", "theorem", "proof", "equation", "calculus" | Mathematical correctness |
| Custom | Any domain explicitly specified | Domain-specific expertise |

#### Domain Detection Priority & Conflict Resolution
| Scenario | Resolution Rule |
|----------|-----------------|
| Multiple domains match equally | Use first match in table order (top to bottom) |
| Code content + Software Engineering domain | Domain applies to Code review (enriches context) |
| Academic + Technical keywords both present | Prefer Academic (more specific content focus) |
| Explicit override vs auto-detect | Explicit override always wins |

**Note**: Content Type and Domain are complementary, not competing. Content Type determines the review format/structure, Domain adds specialized perspective/context.

#### Explicit Override
- User can explicitly specify: "review as a chemist", "from materials engineering perspective"
- Override takes precedence over auto-detection

### Review Format Variation

#### Code Review Format
```
## Summary
[Overall assessment]

## Issues Found
### Critical
- [Line X]: [Issue description]

### Warnings
- [Line Y]: [Warning description]

### Suggestions
- [File]: [Improvement suggestion]

## Security Check
[Security findings]

## Performance
[Performance observations]
```

#### Plan Review Format
```
## Summary
[Overall assessment]

## Completeness
- [Missing steps or gaps]

## Risks Identified
- [Risk 1 with likelihood and impact]
- [Risk 2]

## Alternatives
- [Alternative approaches to consider]

## Recommendations
[Prioritized improvements]
```

#### Academic Review Format
```
## Structure
[Paper organization assessment]

## Methodology
[Methodological soundness]

## Clarity
[Writing and presentation]

## Evidence
[Evidence and citation quality]

## Suggestions
[Specific improvements]
```

#### Technical Review Format
```
## Accuracy
[Technical correctness]

## Completeness
[Coverage of topic]

## Clarity
[Explanation quality]

## Best Practices
[Industry standard compliance]

## Improvements
[Specific suggestions]
```

#### Research Review Format
```
## Methodology
[Research design assessment]

## Evidence Quality
[Data and citation analysis]

## Analysis
[Logical soundness]

## Conclusions
[Validity of findings]

## Suggestions
[Improvements for rigor and clarity]
```

## Edge Cases & Limits

### File Size Limits
- **Text files**: Max 2MB (≈ 500K tokens) - chunk if larger with map-reduce synthesis
- **Binary/PDF**: Max 20MB (skip with warning)
- **Large diffs**: Paginate if >1000 lines using map-reduce to synthesize final review

### Multi-file Review Support
- User can request "review src/" or "review changes in src/"
- detector.py aggregates all relevant files
- executor.py uses map-reduce: each file reviewed individually, then synthesized
- Output format: Per-file findings + Summary section

### Mixed Content
- If file contains multiple types, use primary type based on majority content
- Document can have code blocks + prose: prefer content type based on dominant element

### Unsupported Types
- Binary files that cannot be read: Skip with user warning
- Unknown extensions: Default to "General" review

## Implementation Architecture

### Components

1. **Detection Engine** (`detector.py`)
   - Content type classifier with confidence scoring
   - Domain extractor with keyword matching
   - Fallback chain handling

2. **Prompt Template Manager** (`templates/`)
   - Content-type-specific prompts
   - Domain-specific context injection
   - Format templates

3. **Review Executor** (`executor.py`)
   - Gemini CLI invocation
   - Structured output enforcement (request JSON, render to Markdown)
   - Timeout handling (120s default, 300s for large files)
   - Retry logic (3 attempts with exponential backoff)
   - Output parsing

4. **Skill Interface** (`SKILL.md`)
   - User-facing documentation
   - Usage examples

### File Structure
```
skills/review/
├── SKILL.md              # Main skill documentation
├── detector.py           # Content/domain detection logic
├── executor.py           # Gemini invocation
├── config.py             # Configuration (thresholds, limits)
└── templates/
    ├── code.md           # Code review prompt template
    ├── plan.md           # Plan review prompt template
    ├── academic.md       # Academic review prompt template
    ├── technical.md      # Technical review prompt template
    ├── research.md       # Research review prompt template
    └── general.md        # General fallback template
```

### Error Handling

| Error Type | Handling |
|------------|----------|
| Detection failure | Default to General, notify user |
| Low confidence (<0.7) | Ask user to confirm detection |
| Gemini API error | Retry 3x, then return error with retry instructions |
| File read error | Skip file, notify user |
| Unsupported file | Skip, suggest alternative |
| Timeout | Extend timeout or notify user |

## Usage Examples

### Auto-detection
```bash
# Code review - auto-detected by .py extension
gemini "Review the code in src/main.py" ...

# Plan review - auto-detected by path
cat ~/.claude/plans/feature.md | gemini "Review this plan" ...

# Academic paper - auto-detected by content
gemini "Review my paper at research/paper.pdf" ...
```

### Explicit override
```bash
# Specify domain
gemini "Review this code as a chemist" ...
gemini "From materials engineering perspective, review this plan" ...

# Specify content type + domain
gemini "Code review from a software engineering perspective" ...
gemini "Academic review of this paper as a physics researcher" ...
```

### Mixed detection
```bash
# Domain + content type + explicit
gemini "Review this as academic writing, from a chemistry perspective" ...
```

## Constraints & Requirements

1. **Gemini cannot make changes** - feedback only, no modifications
2. **File access limited to workspace** - cannot read outside project directory
3. **Authentication required** - Gemini CLI must be authenticated before use

### Security Implementation

| Security Measure | Implementation |
|-----------------|----------------|
| Path sanitization | Resolve absolute path, verify within workspace root using `os.path.realpath()` |
| Directory traversal prevention | Reject paths containing `..` or absolute paths outside workspace |
| Secrets redaction | Regex pass to redact API keys, passwords, `.env` contents before sending to API |
| No sandbox bypass needed | Read-only operations don't require sandbox bypass |

## Future Extensibility

- Add new content types (e.g., legal, financial documents)
- Add new domains as needed
- Support custom prompt templates per user/project
- Add multi-turn review sessions for follow-up questions
- Integrate with MCP for broader file access

## Acceptance Criteria

1. ✅ Single skill replaces 4 existing skills
2. ✅ Auto-detects content type with confidence scoring
3. ✅ Auto-detects domain from user request keywords
4. ✅ Explicit override takes precedence over auto-detection
5. ✅ Each content type has distinct review format
6. ✅ Uses gemini-3.1-pro-preview model
7. ✅ Requires no changes to user workflow
8. ✅ Easy to extend for new types/domains
9. ✅ Handles edge cases (large files, mixed content)
10. ✅ Includes error handling and retry logic

### Implementation Notes (from review)

1. **Chunked file line numbers**: When chunking large files, inject line number offsets into prompt so model can reference correct `[Line X]`
2. **Secrets scanning**: Consider using existing libraries (trufflehog, gitleaks patterns) instead of custom regex
3. **Documentation alignment**: Ensure old `gemini-review-spec.md` is updated to match this v3 design (no sandbox bypass needed)

### Review Status
✅ **Approved for implementation** - Gemini review passed (2026-03-17)