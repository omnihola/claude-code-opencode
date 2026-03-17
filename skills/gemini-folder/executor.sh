#!/bin/bash
# Gemini Folder Review - Executor
# Usage: gemini-folder-exec <folder_path> [focus]

FOLDER=${1:-.}
FOCUS=${2:-"general review"}
MODEL=${MODEL:-gemini-3.1-pro-preview}

echo "=== Gemini Folder Review: $FOLDER ==="
echo "Focus: $FOCUS"
echo ""

# Get folder structure
echo "--- Scanning folder structure ---"
if git rev-parse --git-dir > /dev/null 2>&1; then
    FILES=$(git ls-files "$FOLDER" | head -50)
else
    FILES=$(find "$FOLDER" -type f -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.md" | head -50)
fi

echo "Found files:"
echo "$FILES" | head -20
echo "... (showing first 20)"
echo ""

# Get file count by type
echo "--- File summary ---"
echo "Python: $(echo "$FILES" | grep -c '\.py$' || echo 0)"
echo "JavaScript: $(echo "$FILES" | grep -c '\.js$' || echo 0)"
echo "TypeScript: $(echo "$FILES" | grep -c '\.ts$' || echo 0)"
echo "Markdown: $(echo "$FILES" | grep -c '\.md$' || echo 0)"
echo ""

# Send to Gemini for review
echo "--- Gemini Review ---"
echo "$FILES" | gemini -m "$MODEL" "Provide a $FOCUS of these files. List the key files that should be reviewed in detail and any immediate concerns about the project structure."
