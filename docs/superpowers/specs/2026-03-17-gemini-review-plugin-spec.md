# Gemini Review Plugin - Specification

**Date:** 2026-03-17
**Version:** 1.0
**Status:** Draft

## 1. Overview

### Purpose

Create a unified Claude Code plugin that integrates Google Gemini CLI to provide comprehensive review capabilities for multiple content types. The plugin serves as an "AI reviewer" that gives valuable, actionable feedback on code, plans, academic writing, technical documents, research papers, and design documents.

### Goals

1. **Easy to use** — Users can invoke review with minimal friction
2. **Powerful** — Leverages Gemini 3.1 Pro Preview for deep, insightful reviews
3. **Accurate** — Provides valuable, actionable suggestions, not generic feedback
4. **Multi-disciplinary** — Supports code, plans, academic, technical, research, and design reviews

---

## 2. Architecture

### Directory Structure

```
claude-code-gemini/
├── .claude-plugin/
│   └── plugin.json          # Plugin metadata
├── references/
│   ├── setup.md             # Installation & authentication
│   ├── commands.md          # Gemini CLI reference
│   ├── patterns.md          # Integration patterns
│   └── review-patterns.md   # Review-specific patterns (NEW)
├── skills/
│   └── gemini-review/       # Unified review skill (NEW)
│       └── SKILL.md
├── tests/
│   ├── test.sh
│   └── tmp/
├── CLAUDE.md
└── README.md
```

### Plugin Metadata

- **Name:** `gemini` (unchanged)
- **Description:** Gemini CLI integration with unified review skill for code, plans, academic writing, and more
- **Version:** 3.0.0 (major bump)

---

## 3. Skill Specification

### Skill Name

`gemini:review`

### Description

Comprehensive review skill using Gemini 3.1 Pro Preview. Provides valuable, actionable feedback on code, plans, academic papers, technical writing, research papers, and design documents.

### Triggers

The skill activates on these phrases (flexible matching):

| Category | Trigger Phrases |
|----------|-----------------|
| General | "review with Gemini", "Gemini review", "get review", "AI review" |
| Code | "review code", "review my code", "review this code", "code review" |
| Plan | "review plan", "review my plan", "review this plan", "plan review" |
| Academic | "review paper", "review my paper", "academic review", "review academic" |
| Technical | "review document", "review technical", "review writing", "technical review" |
| Research | "review research", "review methodology", "research review" |
| Design | "review design", "review architecture", "design review" |

### Behavior Flow

```
1. User invokes skill with trigger phrase
2. Skill extracts:
   a) Review type (explicit or auto-detected)
   b) Content (file path, diff, pasted text, or URL)
3. Skill prepares prompt based on review type
4. Gemini CLI executes with gemini-3.1-pro-preview
5. Output parsed and formatted
6. Results presented to user
```

---

## 4. Review Types

### 4.1 Code Review

**Focus Areas:**
- Bugs and logic errors
- Security vulnerabilities (OWASP Top 10)
- Performance issues
- Code style inconsistencies
- Error handling gaps
- Memory leaks and resource management
- Test coverage suggestions

**Input Types:**
- File paths (single or multiple)
- Git diffs (`git diff`, `git diff --cached`)
- Specific commits
- Code snippets in prompt

**Prompt Template:**
```
Review the following code for issues, improvements, and best practices.

[CONTENT]

Provide a structured review with:
1. Critical Issues (bugs, security)
2. Suggestions (improvements)
3. Best Practices (adherence to standards)
4. Summary Score (1-10)

Do not make any changes. Respond with feedback only.
```

### 4.2 Plan Review

**Focus Areas:**
- Completeness (all steps covered)
- Risk identification
- Alternative approaches
- Feasibility assessment
- Dependency analysis
- Testing strategy
- Rollback planning

**Input Types:**
- File paths to plan documents
- Piped content from `~/.claude/plans/`
- Pasted plan text

**Prompt Template:**
```
Review the following implementation plan for completeness, risks, and alternatives.

[CONTENT]

Provide a structured review with:
1. Gaps (missing steps or considerations)
2. Risks (potential issues)
3. Alternatives (other approaches to consider)
4. Feasibility (is this achievable?)
5. Recommendations

Do not make any changes. Respond with feedback only.
```

### 4.3 Academic Writing Review

**Focus Areas:**
- Thesis clarity
- Argument structure
- Evidence and citations
- Methodology description
- Conclusion strength
- Academic tone and style
- Grammar and readability

**Input Types:**
- File paths (PDF, Markdown, text)
- Pasted paper content
- URLs to papers

**Prompt Template:**
```
Review the following academic paper for clarity, rigor, and structure.

[CONTENT]

Provide a structured review with:
1. Thesis (is the main argument clear?)
2. Structure (logical flow of arguments)
3. Evidence (supporting data and citations)
4. Methodology (is it sound?)
5. Writing Quality (clarity, tone, grammar)
6. Overall Assessment

Do not make any changes. Respond with feedback only.
```

### 4.4 Technical Writing Review

**Focus Areas:**
- Clarity and conciseness
- Audience appropriateness
- Example quality
- Diagram adequacy
- API documentation accuracy
- Getting started guide usability
- Troubleshooting completeness

**Input Types:**
- File paths (Markdown, rst, txt)
- Pasted documentation
- URLs to docs

**Prompt Template:**
```
Review the following technical documentation for clarity, completeness, and usability.

[CONTENT]

Provide a structured review with:
1. Clarity (is it easy to understand?)
2. Completeness (any missing sections?)
3. Examples (are they helpful?)
4. Audience Fit (right level for users?)
5. Structure (logical organization?)
6. Suggestions

Do not make any changes. Respond with feedback only.
```

### 4.5 Research Review

**Focus Areas:**
- Hypothesis clarity
- Methodology soundness
- Data analysis quality
- Statistical rigor
- Conclusion validity
- Reproducibility
- Related work coverage

**Input Types:**
- File paths to research papers
- Pasted content
- URLs

**Prompt Template:**
```
Review the following research for methodology, rigor, and conclusions.

[CONTENT]

Provide a structured review with:
1. Hypothesis (clear and testable?)
2. Methodology (sound and appropriate?)
3. Data Analysis (statistically valid?)
4. Conclusions (supported by evidence?)
5. Reproducibility (enough detail?)
6. Related Work (adequate coverage?)
7. Overall Assessment

Do not make any changes. Respond with feedback only.
```

### 4.6 Design Review

**Focus Areas:**
- Architecture clarity
- Design pattern appropriateness
- Scalability considerations
- Trade-off analysis
- Component boundaries
- API design quality
- Error handling strategy

**Input Types:**
- Architecture diagrams (described in text)
- Design documents
- API specifications

**Prompt Template:**
```
Review the following design/architecture for best practices and potential issues.

[CONTENT]

Provide a structured review with:
1. Architecture (clear and maintainable?)
2. Patterns (appropriate for use case?)
3. Scalability (will it handle growth?)
4. Trade-offs (acknowledged and reasonable?)
5. Component Design (good boundaries?)
6. API Design (intuitive and consistent?)
7. Recommendations

Do not make any changes. Respond with feedback only.
```

---

## 5. Auto-Detection Logic

### Detection Rules

The skill uses keyword matching to auto-detect review type:

| Detected Type | Keywords |
|---------------|----------|
| Code | `code`, `function`, `class`, `bug`, `refactor`, `implement`, `.js`, `.ts`, `.py`, `.go`, etc. |
| Plan | `plan`, `implementation`, `steps`, `roadmap`, `timeline`, `milestones` |
| Academic | `paper`, `thesis`, `research`, `academic`, `journal`, `publication`, `abstract` |
| Technical | `documentation`, `docs`, `manual`, `guide`, `tutorial`, `readme` |
| Research | `hypothesis`, `methodology`, `statistical`, `experiment`, `dataset`, `analysis` |
| Design | `architecture`, `design`, `system`, `component`, `diagram`, `api`, `schema` |

### Explicit Override

Users can explicitly specify type with prefixes:
- `code: <content>` — Force code review
- `plan: <content>` — Force plan review
- `academic: <content>` — Force academic review
- `technical: <content>` — Force technical review
- `research: <content>` — Force research review
- `design: <content>` — Force design review

---

## 6. Input Handling

### File Path Resolution

1. If path is relative, resolve from project root
2. Verify file exists before passing to Gemini
3. For multiple files, concatenate with separators

### Git Integration

```bash
# Review staged changes
git diff --cached > review-input.diff
gemini "review: code review of review-input.diff" -o text

# Review all uncommitted
git diff HEAD > review-input.diff
gemini "review: code review of review-input.diff" -o text

# Review specific commit
git show abc123 > review-input.patch
gemini "review: code review of review-input.patch" -o text
```

### URL Handling

Gemini can read URLs directly:
```bash
gemini "Review the API docs at https://api.example.com/docs" -o text
```

---

## 7. Output Format

### Structured Response

All reviews follow this structure:

```
## Review Summary
[Overall assessment - 1-2 sentences]

## Strengths
- [Positive point 1]
- [Positive point 2]
...

## Issues Found
### Critical
- [Issue with severity: critical]
### Major
- [Issue with severity: major]
### Minor
- [Issue with severity: minor]

## Recommendations
1. [Specific actionable suggestion]
2. [Specific actionable suggestion]
...

## Score
[X/10] - Brief justification
```

---

## 8. Technical Implementation

### Gemini CLI Command

```bash
gemini "review: <type> <content>" \
  -m gemini-3.1-pro-preview \
  -o text \
  --allowed-tools read_file,codebase_investigator,glob,search_file_content,list_directory,write_todos,google_web_search \
  2>&1
```

### Key Implementation Notes

1. **Model:** Always use `gemini-3.1-pro-preview` (not flash)
2. **Sandbox:** Requires `dangerouslyDisableSandbox: true`
3. **Timeout:** 5-10 minutes for complex reviews
4. **Rate limits:** Free tier: 60/min, 1000/day

### Error Handling

| Error | Handling |
|-------|----------|
| No content provided | Ask user for input |
| File not found | Report error, suggest correct path |
| Gemini auth failed | Point to setup.md |
| Rate limited | Wait and retry with backoff |
| Timeout | Suggest smaller content or try flash |

---

## 9. Migration from Existing Skills

### Before (v2.x)

- `gemini:diff-review` — Code diff review
- `gemini:plan-review` — Plan review
- `gemini:codebase-analysis` — Architecture analysis
- `gemini:web-search` — Web search (separate)

### After (v3.0)

- `gemini:review` — Unified review (all types)
- `gemini:web-search` — Keep separate if needed

### Migration Path

1. Deprecate old skills (show warning)
2. Redirect to new `gemini:review` skill
3. Update documentation

---

## 10. Testing

### Test Cases

1. **Code review** — Review a diff, verify structure
2. **Plan review** — Review a plan file, verify structure
3. **Academic review** — Review sample paper, verify structure
4. **Technical review** — Review docs, verify structure
5. **Research review** — Review research, verify structure
6. **Design review** — Review architecture, verify structure
7. **Auto-detection** — Verify correct type detection
8. **Explicit override** — Verify forced type works
9. **Error handling** — Test file not found, no content
10. **Integration** — Full end-to-end with real Gemini

---

## 11. Documentation Updates

### README.md

Update to reflect new unified skill:
- Remove old skill list
- Add unified skill with all capabilities
- Show usage examples

### CLAUDE.md

Update with:
- New unified skill architecture
- Review types and triggers
- Input handling patterns

### references/review-patterns.md (New)

Create new reference with:
- Review-specific patterns
- Prompt templates
- Output formatting

---

## 12. Success Criteria

1. ✅ Single skill handles all 6 review types
2. ✅ Auto-detection works for implicit type specification
3. ✅ Explicit type override works
4. ✅ Uses gemini-3.1-pro-preview model
5. ✅ Output is structured and actionable
6. ✅ Easy to invoke (minimal friction)
7. ✅ Reviews are accurate and valuable
8. ✅ Migrates existing functionality
9. ✅ Tests pass

---

## Open Questions

1. Should `web-search` remain separate or integrate?
2. Should we add a "quick review" mode with faster model?
3. Should we support custom review criteria per project?

---

**End of Specification**
