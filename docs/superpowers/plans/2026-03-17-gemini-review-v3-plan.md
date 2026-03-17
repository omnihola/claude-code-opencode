# Gemini Review Skill v3.0 Implementation Plan

> **For agentic workers:** REQUIRED: Use superpowers:subagent-driven-development (if subagents available) or superpowers:executing-plans to implement this plan. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a unified `gemini:review` skill that auto-detects content type and domain, replacing the existing 4 skills (diff-review, plan-review, web-search, codebase-analysis).

**Architecture:** Single skill entry point with detection engine (content type + domain), prompt template manager, and review executor. Uses map-reduce for large files, structured JSON output for format consistency.

**Tech Stack:** Python 3, Gemini CLI, JSON for structured output

---

## File Structure

### New Files to Create
```
skills/review/
├── SKILL.md              # Main skill documentation (replaces 4 existing SKILL.md)
├── detector.py           # Content type & domain detection logic
├── executor.py           # Gemini CLI invocation & output parsing
├── config.py             # Configuration (thresholds, limits, keywords)
└── templates/
    ├── code.md           # Code review prompt template
    ├── plan.md           # Plan review prompt template
    ├── academic.md       # Academic review prompt template
    ├── technical.md      # Technical review prompt template
    ├── research.md       # Research review prompt template
    ├── mathematics.md    # Mathematics review prompt template
    └── general.md        # General fallback template
```

### Files to Modify
- `.claude-plugin/plugin.json` — Update to register new `gemini:review` skill

### Files to Deprecate (not delete)
- `skills/diff-review/SKILL.md` — Mark as deprecated
- `skills/plan-review/SKILL.md` — Mark as deprecated
- `skills/web-search/SKILL.md` — Mark as deprecated
- `skills/codebase-analysis/SKILL.md` — Mark as deprecated

---

## Chunk 1: Core Infrastructure

### Task 1: Create config.py with Detection Constants

**Files:**
- Create: `skills/review/config.py`

- [ ] **Step 1: Create config.py with all detection constants**

```python
"""Configuration for Gemini Review Skill v3.0"""

# Content Type Detection
CONTENT_TYPE_EXTENSIONS = {
    'code': ['.py', '.js', '.ts', '.go', '.java', '.rs', '.cpp', '.c', '.h', '.rb', '.php', '.swift', '.kt'],
    'diff': ['.diff', '.patch'],
    'plan': ['.md'],  # Must check path for plans/
    'academic': ['.pdf', '.tex'],
    'technical': ['.md', '.txt'],
    'research': ['.md', '.txt'],
    'mathematics': ['.tex', '.math'],
}

CONTENT_TYPE_KEYWORDS = {
    'plan': ['implementation plan', 'implementation steps', 'todo', 'task list'],
    'academic': ['abstract', 'methodology', 'conclusion', 'references', 'introduction'],
    'technical': ['technical', 'architecture', 'system design', 'api', 'documentation'],
    'research': ['research', 'study', 'analysis', 'findings', 'hypothesis'],
    'mathematics': ['theorem', 'proof', 'equation', 'lemma', 'corollary'],
}

# Domain Detection Keywords
DOMAIN_KEYWORDS = {
    'chemistry': ['chemist', 'chemical', 'molecular', 'reaction', 'catalyst', 'synthesis'],
    'materials': ['materials', 'material science', 'composite', 'polymer', 'alloy', 'ceramic'],
    'physics': ['physics', 'quantum', 'thermodynamic', 'mechanics', 'electromagnetic'],
    'biology': ['biology', 'bio', 'protein', 'cellular', 'genetics', 'molecular biology'],
    'software_engineering': ['software', 'code', 'backend', 'frontend', 'architecture', 'api', 'database'],
    'mathematics': ['math', 'theorem', 'proof', 'equation', 'calculus', 'algebra'],
}

# Confidence Scores
CONFIDENCE_EXTENSIONS = 0.95
CONFIDENCE_PATH = 0.90
CONFIDENCE_KEYWORD_MIN = 0.70
CONFIDENCE_KEYWORD_MAX = 0.85
CONFIDENCE_DEFAULT = 0.50

# File Size Limits (bytes)
TEXT_FILE_MAX = 2 * 1024 * 1024  # 2MB
BINARY_FILE_MAX = 20 * 1024 * 1024  # 20MB
LARGE_DIFF_LINES = 1000

# Timeouts (seconds)
DEFAULT_TIMEOUT = 120
LARGE_FILE_TIMEOUT = 300

# Retry Configuration
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2  # Exponential backoff multiplier

# Model Configuration
DEFAULT_MODEL = 'gemini-3.1-pro-preview'
```

- [ ] **Step 2: Run test to verify syntax**

Run: `python3 -m py_compile skills/review/config.py`
Expected: No output (success)

- [ ] **Step 3: Commit**

```bash
mkdir -p skills/review/templates
git add skills/review/config.py
git commit -m "feat(review-v3): add config.py with detection constants"
```

---

### Task 2: Create detector.py for Content & Domain Detection

**Files:**
- Create: `skills/review/detector.py`

- [ ] **Step 1: Create detector.py with detection logic**

```python
"""Content type and domain detection for Gemini Review Skill v3.0"""

import re
from pathlib import Path
from typing import Optional

# Use absolute imports for script execution compatibility
try:
    from skills.review.config import (
        CONTENT_TYPE_EXTENSIONS,
        CONTENT_TYPE_KEYWORDS,
        DOMAIN_KEYWORDS,
        CONFIDENCE_EXTENSIONS,
        CONFIDENCE_PATH,
        CONFIDENCE_KEYWORD_MIN,
        CONFIDENCE_KEYWORD_MAX,
        CONFIDENCE_DEFAULT,
    )
except ImportError:
    # Fallback for when run as script
    from config import (
        CONTENT_TYPE_EXTENSIONS,
        CONTENT_TYPE_KEYWORDS,
        DOMAIN_KEYWORDS,
        CONFIDENCE_EXTENSIONS,
        CONFIDENCE_PATH,
        CONFIDENCE_KEYWORD_MIN,
        CONFIDENCE_KEYWORD_MAX,
        CONFIDENCE_DEFAULT,
    )


class DetectionResult:
    """Result of content type or domain detection"""
    def __init__(self, type_or_domain: str, confidence: float, details: str = ""):
        self.type_or_domain = type_or_domain
        self.confidence = confidence
        self.details = details

    def __repr__(self):
        return f"DetectionResult({self.type_or_domain}, confidence={self.confidence})"


def detect_content_type(file_path: str, user_prompt: str, is_diff: bool = False) -> DetectionResult:
    """
    Detect content type from file path, extension, and user prompt.

    Args:
        file_path: Path to the file being reviewed
        user_prompt: The user's request/question
        is_diff: Whether the content is a git diff

    Returns:
        DetectionResult with content type and confidence
    """
    path = Path(file_path)
    extension = path.suffix.lower()
    filename = path.name.lower()
    prompt_lower = user_prompt.lower()

    # Check for diff first
    if is_diff or extension in CONTENT_TYPE_EXTENSIONS.get('diff', []):
        return DetectionResult('diff', CONFIDENCE_EXTENSIONS, "Detected via extension")

    # Check extension-based detection (highest confidence)
    for content_type, extensions in CONTENT_TYPE_EXTENSIONS.items():
        if extension in extensions:
            return DetectionResult(content_type, CONFIDENCE_EXTENSIONS, f"Detected via {extension} extension")

    # Check path-based detection (for plans)
    if 'plans' in str(path).lower() or '.claude' in str(path).lower():
        return DetectionResult('plan', CONFIDENCE_PATH, "Detected via path")

    # Check keyword-based detection (in prompt only, not file content)
    for content_type, keywords in CONTENT_TYPE_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in prompt_lower:
                # Calculate confidence based on keyword specificity
                keyword_count = sum(1 for kw in keywords if kw.lower() in prompt_lower)
                confidence = min(CONFIDENCE_KEYWORD_MIN + (keyword_count * 0.05), CONFIDENCE_KEYWORD_MAX)
                return DetectionResult(content_type, confidence, f"Detected via keyword '{keyword}'")

    # Default to general
    return DetectionResult('general', CONFIDENCE_DEFAULT, "No specific type detected")


def detect_domain(user_prompt: str) -> DetectionResult:
    """
    Detect domain expertise from user prompt.

    Args:
        user_prompt: The user's request/question

    Returns:
        DetectionResult with domain and confidence
    """
    prompt_lower = user_prompt.lower()

    # Check for explicit override in prompt
    explicit_patterns = [
        r'as a (\w+)',
        r'from (\w+) perspective',
        r'from a (\w+) perspective',
        r'as (\w+) engineer',
    ]

    for pattern in explicit_patterns:
        match = re.search(pattern, prompt_lower)
        if match:
            domain = match.group(1).replace(' ', '_')
            # Check if it's a known domain
            for known_domain in DOMAIN_KEYWORDS:
                if domain in known_domain.replace('_', ' ') or known_domain.startswith(domain):
                    return DetectionResult(known_domain, 1.0, f"Explicit override: {domain}")

    # Check for domain keywords (first match wins per spec)
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in prompt_lower:
                # Calculate confidence based on keyword density
                keyword_count = sum(1 for kw in keywords if kw.lower() in prompt_lower)
                confidence = min(0.7 + (keyword_count * 0.05), 0.9)
                return DetectionResult(domain, confidence, f"Detected via keyword '{keyword}'")

    # Default domain
    return DetectionResult('default', CONFIDENCE_DEFAULT, "No domain detected")


def needs_confirmation(detection: DetectionResult, threshold: float = 0.7) -> bool:
    """Check if detection needs user confirmation due to low confidence"""
    return detection.confidence < threshold
```

- [ ] **Step 2: Create unit tests for detector.py**

```python
# skills/review/tests/test_detector.py
import pytest
import sys
sys.path.insert(0, 'skills/review')
from detector import detect_content_type, detect_domain, needs_confirmation, DetectionResult


class TestDetectContentType:
    def test_detect_code_from_extension(self):
        result = detect_content_type('src/main.py', 'review this code')
        assert result.type_or_domain == 'code'
        assert result.confidence == 0.95

    def test_detect_plan_from_path(self):
        result = detect_content_type('.claude/plans/feature.md', 'review this plan')
        assert result.type_or_domain == 'plan'

    def test_detect_academic_from_keywords(self):
        result = detect_content_type('document.md', 'review my paper with abstract and methodology')
        assert result.type_or_domain == 'academic'

    def test_detect_diff_from_extension(self):
        result = detect_content_type('changes.diff', 'review this')
        assert result.type_or_domain == 'diff'

    def test_default_to_general(self):
        result = detect_content_type('unknown.xyz', 'review this')
        assert result.type_or_domain == 'general'


class TestDetectDomain:
    def test_explicit_override_chemistry(self):
        result = detect_domain('review this as a chemist')
        assert result.type_or_domain == 'chemistry'
        assert result.confidence == 1.0

    def test_keyword_detection(self):
        result = detect_domain('review this molecular structure')
        assert result.type_or_domain == 'chemistry'

    def test_default_domain(self):
        result = detect_domain('review this code')
        assert result.type_or_domain == 'default'


class TestNeedsConfirmation:
    def test_low_confidence_needs_confirmation(self):
        result = DetectionResult('general', 0.5)
        assert needs_confirmation(result) is True

    def test_high_confidence_no_confirmation(self):
        result = DetectionResult('code', 0.95)
        assert needs_confirmation(result) is False
```

- [ ] **Step 3: Run tests to verify they fail (TDD)**

Run: `pytest skills/review/tests/test_detector.py -v`
Expected: Tests should fail (no tests exist yet or syntax issues)

- [ ] **Step 4: Run detector.py syntax check**

Run: `python3 -m py_compile skills/review/detector.py`
Expected: No output (success)

- [ ] **Step 5: Commit**

```bash
git add skills/review/detector.py
git commit -m "feat(review-v3): add detector.py for content type and domain detection"
```

---

### Task 3: Create Prompt Templates

**Files:**
- Create: `skills/review/templates/code.md`
- Create: `skills/review/templates/plan.md`
- Create: `skills/review/templates/academic.md`
- Create: `skills/review/templates/technical.md`
- Create: `skills/review/templates/research.md`
- Create: `skills/review/templates/mathematics.md`
- Create: `skills/review/templates/general.md`

- [ ] **Step 1: Create code.md template**

```markdown
# Code Review Prompt Template

You are a code reviewer. Review the following code and provide feedback in this exact format:

## Summary
[One paragraph overall assessment]

## Issues Found
### Critical
- [Line X]: [Issue description]

### Warnings
- [Line Y]: [Warning description]

### Suggestions
- [File]: [Improvement suggestion]

## Security Check
[Security findings - vulnerabilities, exposure, etc.]

## Performance
[Performance observations - complexity, efficiency, etc.]

---
Content Type: Code
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 2: Create plan.md template**

```markdown
# Plan Review Prompt Template

You are a plan reviewer. Review the following implementation plan and provide feedback in this exact format:

## Summary
[One paragraph overall assessment]

## Completeness
- [Missing steps or gaps]

## Risks Identified
- [Risk 1 with likelihood and impact]
- [Risk 2]

## Alternatives
- [Alternative approaches to consider]

## Recommendations
[Prioritized improvements]

---
Content Type: Plan
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 3: Create academic.md template**

```markdown
# Academic Review Prompt Template

You are an academic paper reviewer. Review the following paper and provide feedback in this exact format:

## Structure
[Paper organization assessment]

## Methodology
[Methodological soundness]

## Clarity
[Writing and presentation quality]

## Evidence
[Evidence and citation quality]

## Suggestions
[Specific improvements]

---
Content Type: Academic
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 4: Create technical.md template**

```markdown
# Technical Review Prompt Template

You are a technical documentation reviewer. Review the following and provide feedback in this exact format:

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

---
Content Type: Technical
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 5: Create research.md template**

```markdown
# Research Review Prompt Template

You are a research paper reviewer. Review the following and provide feedback in this exact format:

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

---
Content Type: Research
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 6: Create mathematics.md template**

```markdown
# Mathematics Review Prompt Template

You are a mathematics paper reviewer. Review the following and provide feedback in this exact format:

## Theoretical Soundness
[Theoretical correctness]

## Proof Quality
[Proof logic and rigor]

## Notation
[Mathematical notation clarity and consistency]

## Completeness
[Coverage of topic]

## Suggestions
[Specific improvements]

---
Content Type: Mathematics
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 7: Create general.md template**

```markdown
# General Review Prompt Template

You are a general content reviewer. Review the following and provide feedback:

## Summary
[Overall assessment]

## Strengths
[What works well]

## Areas for Improvement
[What could be improved]

## Suggestions
[Specific recommendations]

---
Content Type: General
Domain: {{domain}}
---
{{content}}
```

- [ ] **Step 8: Commit all templates**

```bash
git add skills/review/templates/
git commit -m "feat(review-v3): add prompt templates for all content types"
```

---

## Chunk 2: Executor and Integration

### Task 4: Create executor.py for Gemini Invocation

**Files:**
- Create: `skills/review/executor.py`

**Changes to make:**
1. Add CLI entry point with `if __name__ == '__main__':`
2. Handle PDF/binary files by passing path directly to Gemini (don't read as text)
3. Split map-reduce chunks on newline boundaries, not character count
4. Extract model name to config.py
5. Check for empty files

- [ ] **Step 1: Create executor.py**

```python
"""Review Executor - Gemini CLI invocation and output parsing"""

import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional, Tuple

# Use absolute imports for script execution compatibility
try:
    from skills.review.config import (
        TEXT_FILE_MAX,
        BINARY_FILE_MAX,
        DEFAULT_TIMEOUT,
        LARGE_FILE_TIMEOUT,
        MAX_RETRIES,
        RETRY_BACKOFF_BASE,
        DEFAULT_MODEL,
    )
except ImportError:
    # Fallback for when run as script
    from config import (
        TEXT_FILE_MAX,
        BINARY_FILE_MAX,
        DEFAULT_TIMEOUT,
        LARGE_FILE_TIMEOUT,
        MAX_RETRIES,
        RETRY_BACKOFF_BASE,
        DEFAULT_MODEL,
    )


class ReviewError(Exception):
    """Exception for review failures"""
    pass


def load_template(content_type: str) -> str:
    """Load prompt template for content type"""
    template_path = Path(__file__).parent / 'templates' / f'{content_type}.md'
    if not template_path.exists():
        template_path = Path(__file__).parent / 'templates' / 'general.md'
    return template_path.read_text()


def sanitize_path(file_path: str, workspace_root: str) -> str:
    """
    Sanitize and validate file path to prevent directory traversal.

    Args:
        file_path: The file path to sanitize
        workspace_root: The root directory of the workspace

    Returns:
        Sanitized absolute path

    Raises:
        ReviewError: If path is outside workspace or contains traversal
    """
    # Reject paths with traversal attempts
    if '..' in Path(file_path).parts:
        raise ReviewError("Directory traversal detected")

    # Resolve to absolute path
    abs_path = os.path.abspath(file_path)
    abs_workspace = os.path.abspath(workspace_root)

    # Verify path is within workspace
    if not abs_path.startswith(abs_workspace):
        raise ReviewError(f"Path {file_path} is outside workspace")

    return abs_path


def is_binary_file(file_path: str) -> bool:
    """Check if file is binary based on extension"""
    binary_extensions = {'.pdf', '.png', '.jpg', '.jpeg', '.gif', '.zip', '.exe', '.so', '.dll'}
    return Path(file_path).suffix.lower() in binary_extensions


def read_file_safely(file_path: str, workspace_root: str) -> Tuple[str, bool]:
    """
    Read file contents safely with size limits.

    Args:
        file_path: Path to file
        workspace_root: Workspace root for path validation

    Returns:
        Tuple of (file contents or path, is_binary)

    Raises:
        ReviewError: If file is too large or unreadable
    """
    sanitized = sanitize_path(file_path, workspace_root)

    # Check file size
    file_size = os.path.getsize(sanitized)

    # For binary files, just return the path - will pass to Gemini directly
    if is_binary_file(sanitized):
        if file_size > BINARY_FILE_MAX:
            raise ReviewError(f"Binary file too large: {file_size} bytes (max {BINARY_FILE_MAX})")
        return sanitized, True

    # For text files
    if file_size > TEXT_FILE_MAX:
        raise ReviewError(f"File too large: {file_size} bytes (max {TEXT_FILE_MAX})")

    if file_size == 0:
        raise ReviewError("Empty file - nothing to review")

    # Read and return contents
    try:
        with open(sanitized, 'r', encoding='utf-8') as f:
            return f.read(), False
    except UnicodeDecodeError:
        raise ReviewError("Cannot read binary file")
    except Exception as e:
        raise ReviewError(f"Error reading file: {str(e)}")


def build_prompt(content: str, content_type: str, domain: str) -> str:
    """Build the full prompt with template and content"""
    template = load_template(content_type)
    return template.replace('{{content}}', content).replace('{{domain}}', domain)


def execute_review(prompt: str, timeout: int = DEFAULT_TIMEOUT,
                   file_path: Optional[str] = None) -> str:
    """
    Execute review via Gemini CLI.

    Args:
        prompt: The full prompt to send to Gemini
        timeout: Timeout in seconds
        file_path: Optional file path for binary/PDF files

    Returns:
        Review output

    Raises:
        ReviewError: If review fails after retries
    """
    # Build gemini command - use stdin for prompt to avoid ARG_MAX limit
    cmd = [
        'gemini',
        '-m', DEFAULT_MODEL,  # Use model from config
    ]

    # Add file argument for binary files
    if file_path:
        cmd.extend(['--file', file_path])

    cmd.extend(['-o', 'text'])

    # Retry logic with exponential backoff
    last_error = None
    for attempt in range(MAX_RETRIES):
        try:
            # Pass prompt via stdin to avoid command-line length limits
            result = subprocess.run(
                cmd,
                input=prompt,  # Pass via stdin instead of CLI arg
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=os.getcwd()
            )

            if result.returncode == 0:
                return result.stdout
            else:
                last_error = result.stderr

        except subprocess.TimeoutExpired:
            last_error = f"Timeout after {timeout}s"
        except Exception as e:
            last_error = str(e)

        # Exponential backoff before retry
        if attempt < MAX_RETRIES - 1:
            wait_time = RETRY_BACKOFF_BASE ** attempt
            time.sleep(wait_time)

    raise ReviewError(f"Review failed after {MAX_RETRIES} attempts: {last_error}")


def split_on_newline_boundary(content: str, max_size: int = 100000) -> list:
    """
    Split content on newline boundaries to avoid splitting words/code.

    Args:
        content: Content to split
        max_size: Maximum size per chunk

    Returns:
        List of content chunks
    """
    lines = content.split('\n')
    chunks = []
    current_chunk = []

    for line in lines:
        chunk_text = '\n'.join(current_chunk)
        # If adding this line would exceed max_size, start new chunk
        if current_chunk and len(chunk_text) + len(line) + 1 > max_size:
            chunks.append(chunk_text)
            current_chunk = [line]
        else:
            current_chunk.append(line)

    # Add final chunk
    if current_chunk:
        chunks.append('\n'.join(current_chunk))

    return chunks


def execute_map_reduce_review(content: str, content_type: str, domain: str,
                              chunk_size: int = 100000) -> str:
    """
    Execute review with map-reduce for large content.

    Args:
        content: Full content to review
        content_type: Content type for template selection
        domain: Domain for context
        chunk_size: Size of each chunk in characters

    Returns:
        Synthesized review
    """
    # Split on newline boundaries, not character count
    chunks = split_on_newline_boundary(content, chunk_size)

    if len(chunks) == 1:
        prompt = build_prompt(content, content_type, domain)
        return execute_review(prompt)

    # Map phase: review each chunk
    chunk_reviews = []
    for i, chunk in enumerate(chunks):
        # Calculate actual line offset
        line_offset = sum(len(c.split('\n')) for c in chunks[:i])
        chunk_prompt = build_prompt(
            f"[Chunk {i+1}/{len(chunks)} - Lines {line_offset + 1}-{line_offset + len(chunk.split('\n'))}]\n{chunk}",
            content_type,
            domain
        )
        try:
            review = execute_review(chunk_prompt)
            chunk_reviews.append(f"## Chunk {i+1}\n{review}\n")
        except ReviewError as e:
            chunk_reviews.append(f"## Chunk {i+1}\nError: {str(e)}\n")

    # Reduce phase: synthesize final review
    synthesis_prompt = build_prompt(
        "Synthesize these chunk reviews into a coherent final review:\n\n" +
        "\n---\n".join(chunk_reviews),
        content_type,
        domain
    )

    return execute_review(synthesis_prompt, timeout=LARGE_FILE_TIMEOUT)


def review_file(file_path: str, user_prompt: str, workspace_root: str,
                is_diff: bool = False) -> str:
    """
    Main entry point: Review a file.

    Args:
        file_path: Path to file to review
        user_prompt: User's original request
        workspace_root: Root directory for path validation
        is_diff: Whether content is a diff

    Returns:
        Review output
    """
    # Import here to avoid circular dependency - use fallback for script execution
    try:
        from skills.review.detector import detect_content_type, detect_domain
    except ImportError:
        from detector import detect_content_type, detect_domain

    # Detect content type and domain
    content_type = detect_content_type(file_path, user_prompt, is_diff)
    domain = detect_domain(user_prompt)

    # Read file content
    file_data, is_binary = read_file_safely(file_path, workspace_root)

    # Use map-reduce for large text content
    if not is_binary and len(file_data) > 100000:  # ~25K tokens
        return execute_map_reduce_review(file_data, content_type.type_or_domain, domain.type_or_domain)

    # Build and execute prompt
    if is_binary:
        # For binary files, pass the file path to Gemini
        prompt = build_prompt(f"[Review the file: {os.path.basename(file_path)}]", content_type.type_or_domain, domain.type_or_domain)
        return execute_review(prompt, file_path=file_data)
    else:
        prompt = build_prompt(file_data, content_type.type_or_domain, domain.type_or_domain)
        return execute_review(prompt)


# CLI Entry Point
if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("Usage: python executor.py <file_path> <user_prompt> <workspace_root> [is_diff]")
        sys.exit(1)

    file_path = sys.argv[1]
    user_prompt = sys.argv[2]
    workspace_root = sys.argv[3]
    is_diff = sys.argv[4].lower() == 'true' if len(sys.argv) > 4 else False

    try:
        result = review_file(file_path, user_prompt, workspace_root, is_diff)
        print(result)
    except ReviewError as e:
        print(f"Error: {str(e)}", file=sys.stderr)
        sys.exit(1)
```

- [ ] **Step 2: Run syntax check**

Run: `python3 -m py_compile skills/review/executor.py`
Expected: No output (success)

- [ ] **Step 3: Commit**

```bash
git add skills/review/executor.py
git commit -m "feat(review-v3): add executor.py for Gemini CLI invocation"
```

---

### Task 5: Create SKILL.md Documentation

**Files:**
- Create: `skills/review/SKILL.md`

- [ ] **Step 1: Create comprehensive SKILL.md**

```markdown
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
```

- [ ] **Step 2: Commit**

```bash
git add skills/review/SKILL.md
git commit -m "feat(review-v3): add unified SKILL.md documentation"
```

---

### Task 6: Update plugin.json

**Files:**
- Modify: `.claude-plugin/plugin.json`

- [ ] **Step 1: Update plugin.json (keep old skills for deprecation period)**

```json
{
  "name": "gemini",
  "description": "Gemini CLI integration with unified review skill (gemini:review) that auto-detects content type and domain for code, plan, academic, technical, and research reviews. Also includes web search capability.",
  "version": "3.0.0",
  "author": {
    "name": "robbyt",
    "email": "robbyt@robbyt.net"
  },
  "license": "MIT",
  "keywords": [
    "gemini",
    "ai",
    "code-review",
    "plan-review",
    "academic-review",
    "technical-review",
    "web-search",
    "unified-review"
  ],
  "skills": [
    {
      "name": "review",
      "description": "Unified review skill with auto-detection (v3.0 - recommended)",
      "triggers": ["review with Gemini", "have Gemini review", "get second opinion", "critique this"]
    },
    {
      "name": "diff-review",
      "description": "DEPRECATED - Use gemini:review instead",
      "triggers": ["deprecated - use gemini:review"]
    },
    {
      "name": "plan-review",
      "description": "DEPRECATED - Use gemini:review instead",
      "triggers": ["deprecated - use gemini:review"]
    },
    {
      "name": "codebase-analysis",
      "description": "DEPRECATED - Use gemini:review instead",
      "triggers": ["deprecated - use gemini:review"]
    },
    {
      "name": "web-search",
      "description": "Web search capability",
      "triggers": ["search with Gemini", "find current info"]
    }
  ]
}
```

- [ ] **Step 2: Commit**

```bash
git add .claude-plugin/plugin.json
git commit -m "feat(review-v3): update plugin.json for v3.0 with unified review skill"
```

---

### Task 7: Mark Old Skills as Deprecated

**Files:**
- Modify: `skills/diff-review/SKILL.md`
- Modify: `skills/plan-review/SKILL.md`
- Modify: `skills/codebase-analysis/SKILL.md`

**Note:** `web-search` is NOT deprecated - it remains as a separate capability.

- [ ] **Step 1: Add deprecation notice to each old SKILL.md**

**IMPORTANT:** Place the deprecation notice AFTER the YAML frontmatter (after the closing `---`), NOT at the top of the file. Placing it before will break the frontmatter parser.

Add after the closing `---` of the frontmatter:
```markdown
> ⚠️ **DEPRECATED**: This skill is deprecated. Use `gemini:review` instead for unified review capabilities.
```

- [ ] **Step 2: Commit**

```bash
git add skills/diff-review/SKILL.md skills/plan-review/SKILL.md skills/codebase-analysis/SKILL.md
git commit -m "chore(review-v3): mark old skills as deprecated"
```

---

## Testing & Validation

### Task 8: Update Test Script for New Skill

**Files:**
- Modify: `tests/test.sh`

- [ ] **Step 1: Update SKILLS array to include new review skill**

Find the line:
```bash
SKILLS=("web-search" "plan-review" "diff-review" "codebase-analysis")
```

Change to:
```bash
SKILLS=("web-search" "plan-review" "diff-review" "codebase-analysis" "review")
```

- [ ] **Step 2: Commit**

```bash
git add tests/test.sh
git commit -m "test(review-v3): add review skill to test validation"
```

---

### Task 9: Run Integration Tests

- [ ] **Step 1: Run validation test**

Run: `./tests/test.sh`
Expected: All tests pass

- [ ] **Step 2: Test manual review (use files within workspace)**

```bash
# Test code review - create temp file in current directory
echo "def hello(): print('hello')" > test_temp.py
python skills/review/executor.py test_temp.py "review this" .
rm test_temp.py

# Test plan review - create temp file in current directory
echo "# Plan\n1. Do this\n2. Do that" > test_plan.md
python skills/review/executor.py test_plan.md "review this plan" .
rm test_plan.md
```

- [ ] **Step 3: Commit**

```bash
git commit -m "test(review-v3): add integration tests for unified review skill"
```

---

## Plan Complete

**Plan saved to:** `docs/superpowers/plans/2026-03-17-gemini-review-v3-plan.md`

Ready to execute?