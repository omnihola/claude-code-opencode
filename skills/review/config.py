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
