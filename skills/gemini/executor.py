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
    Returns: Tuple of (file contents or path, is_binary)
    """
    sanitized = sanitize_path(file_path, workspace_root)

    # Check file size
    file_size = os.path.getsize(sanitized)

    # For binary files, just return the path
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
    """
    # Build gemini command - use stdin for prompt to avoid ARG_MAX limit
    cmd = [
        'gemini',
        '-m', DEFAULT_MODEL,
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
                input=prompt,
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
