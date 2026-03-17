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
