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
                keyword_count = sum(1 for kw in keywords if kw.lower() in prompt_lower)
                confidence = min(CONFIDENCE_KEYWORD_MIN + (keyword_count * 0.05), CONFIDENCE_KEYWORD_MAX)
                return DetectionResult(content_type, confidence, f"Detected via keyword '{keyword}'")

    # Default to general
    return DetectionResult('general', CONFIDENCE_DEFAULT, "No specific type detected")


def detect_domain(user_prompt: str) -> DetectionResult:
    """
    Detect domain expertise from user prompt.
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
            for known_domain in DOMAIN_KEYWORDS:
                if domain in known_domain.replace('_', ' ') or known_domain.startswith(domain):
                    return DetectionResult(known_domain, 1.0, f"Explicit override: {domain}")

    # Check for domain keywords (first match wins)
    for domain, keywords in DOMAIN_KEYWORDS.items():
        for keyword in keywords:
            if keyword.lower() in prompt_lower:
                keyword_count = sum(1 for kw in keywords if kw.lower() in prompt_lower)
                confidence = min(0.7 + (keyword_count * 0.05), 0.9)
                return DetectionResult(domain, confidence, f"Detected via keyword '{keyword}'")

    # Default domain
    return DetectionResult('default', CONFIDENCE_DEFAULT, "No domain detected")


def needs_confirmation(detection: DetectionResult, threshold: float = 0.7) -> bool:
    """Check if detection needs user confirmation due to low confidence"""
    return detection.confidence < threshold
