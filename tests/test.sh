#!/usr/bin/env bash
# Test script for omnihola opencode plugin
# Run from the plugin root directory

set -eo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLUGIN_DIR="$(dirname "$SCRIPT_DIR")"
PLUGIN_NAME=$(basename "$PLUGIN_DIR")
TEST_DIR="$PLUGIN_DIR/tests"

cleanup() {
    rm -f "$TEST_DIR/tmp/integration-test-"*.txt
    rm -f "$TEST_DIR/tmp/test."*
}
trap cleanup EXIT

# Resolve claude CLI path
if command -v claude >/dev/null 2>&1; then
    CLAUDE_CMD="claude"
elif [ -x "$HOME/.claude/local/claude" ]; then
    CLAUDE_CMD="$HOME/.claude/local/claude"
else
    CLAUDE_CMD=""
fi

# Check for opencode CLI
if command -v opencode >/dev/null 2>&1; then
    OPENCODE_CMD="opencode"
elif [ -x "$HOME/.opencode/bin/opencode" ]; then
    OPENCODE_CMD="$HOME/.opencode/bin/opencode"
else
    OPENCODE_CMD=""
fi

# Check for python3 (required for JSON validation tests)
if command -v python3 >/dev/null 2>&1; then
    PYTHON3_CMD="python3"
else
    echo "Warning: python3 not found — JSON validation tests will be skipped"
    PYTHON3_CMD=""
fi

INTEGRATION_TEST_TIMEOUT=300

run_with_timeout() {
    local timeout_secs="$1"
    local output_file="$2"
    shift 2
    ( "$@" 2>&1 | tee "$output_file" ) &
    local pid=$!
    (sleep "$timeout_secs" && kill -9 "$pid" 2>/dev/null) &
    local killer=$!
    wait "$pid" 2>/dev/null
    local result=$?
    kill "$killer" 2>/dev/null
    wait "$killer" 2>/dev/null
    return "$result"
}

TESTS_RUN=0
TESTS_PASSED=0
TESTS_SKIPPED=0

run_test() {
    local test_name="$1"
    TESTS_RUN=$((TESTS_RUN + 1))
    echo "  Running: $test_name"
}

pass_test() {
    echo -e "    ${GREEN}✓${NC} Passed"
    TESTS_PASSED=$((TESTS_PASSED + 1))
}

fail_test() {
    local reason="$1"
    echo -e "    ${RED}✗${NC} $reason"
}

skip_test() {
    local reason="$1"
    echo -e "    ${YELLOW}⊘${NC} Skipped: $reason"
    TESTS_SKIPPED=$((TESTS_SKIPPED + 1))
}

echo "Running validation tests for $PLUGIN_NAME..."
echo

# --- Structural validation ---

run_test "Validate plugin with claude CLI"
if [ -z "$CLAUDE_CMD" ]; then
    skip_test "claude CLI not found"
else
    if "$CLAUDE_CMD" plugin validate "$PLUGIN_DIR"; then
        pass_test
    else
        fail_test "Plugin validation failed"
        exit 1
    fi
fi

SHARED_REFS=("setup.md" "commands.md" "patterns.md")
for ref_file in "${SHARED_REFS[@]}"; do
    run_test "Verify shared reference $ref_file exists"
    if [ -f "$PLUGIN_DIR/references/$ref_file" ]; then
        pass_test
    else
        fail_test "$ref_file missing from references/"
        exit 1
    fi
done

run_test "Verify opencode skill exists with frontmatter"
SKILL_FILE="$PLUGIN_DIR/skills/opencode/SKILL.md"
if [ ! -f "$SKILL_FILE" ]; then
    fail_test "skills/opencode/SKILL.md not found"
    exit 1
fi
if ! head -20 "$SKILL_FILE" | grep -q "^name:"; then
    fail_test "skills/opencode/SKILL.md missing 'name' frontmatter"
    exit 1
fi
if ! head -20 "$SKILL_FILE" | grep -q "^description:"; then
    fail_test "skills/opencode/SKILL.md missing 'description' frontmatter"
    exit 1
fi
pass_test

run_test "Verify old gemini skills are removed"
if [ -d "$PLUGIN_DIR/skills/gemini" ] || [ -d "$PLUGIN_DIR/skills/gemini-folder" ]; then
    fail_test "Old gemini skills still present — delete skills/gemini/ and skills/gemini-folder/"
    exit 1
fi
pass_test

run_test "Verify .opencode-review.json config exists"
if [ ! -f "$PLUGIN_DIR/.opencode-review.json" ]; then
    fail_test ".opencode-review.json not found"
    exit 1
fi
if [ -z "$PYTHON3_CMD" ]; then
    skip_test "python3 not available — skipping JSON syntax check"
elif ! "$PYTHON3_CMD" -c "import json,sys; json.load(open('$PLUGIN_DIR/.opencode-review.json'))" 2>/dev/null; then
    fail_test ".opencode-review.json is not valid JSON"
    exit 1
else
    pass_test
fi

run_test "Verify .opencode-review.json has required fields"
if [ -z "$PYTHON3_CMD" ]; then
    skip_test "python3 not available — skipping field check"
else
    REQUIRED_FIELDS=("model" "max_files_per_batch" "max_concurrent_agents" "exclude_patterns")
    for field in "${REQUIRED_FIELDS[@]}"; do
        if ! "$PYTHON3_CMD" -c "import json,sys; d=json.load(open('$PLUGIN_DIR/.opencode-review.json')); sys.exit(0 if '$field' in d else 1)" 2>/dev/null; then
            fail_test ".opencode-review.json missing field: $field"
            exit 1
        fi
    done
    pass_test
fi

run_test "Verify old .gemini-config.json is removed"
if [ -f "$PLUGIN_DIR/.gemini-config.json" ]; then
    fail_test ".gemini-config.json still present — delete it"
    exit 1
fi
pass_test

run_test "Verify plugin.json references opencode skill"
if ! grep -q '"./skills/opencode"' "$PLUGIN_DIR/.claude-plugin/plugin.json"; then
    fail_test "plugin.json does not reference ./skills/opencode"
    exit 1
fi
if grep -q '"./skills/gemini"' "$PLUGIN_DIR/.claude-plugin/plugin.json"; then
    fail_test "plugin.json still references old ./skills/gemini"
    exit 1
fi
pass_test

# --- Integration test ---

run_test "End-to-end: opencode skill triggered by 'review with opencode'"
if [ -z "$CLAUDE_CMD" ]; then
    skip_test "claude CLI not found"
elif [ -z "$OPENCODE_CMD" ]; then
    skip_test "opencode CLI not found"
elif ! "$OPENCODE_CMD" run "respond with just the word HELLO" --format json -m anthropic/claude-haiku-4-5 >/dev/null 2>&1; then
    skip_test "opencode CLI not authenticated or not working"
else
    mkdir -p "$TEST_DIR/tmp"
    TEST_OUTPUT="$TEST_DIR/tmp/integration-test-$$.txt"
    TEST_FILE="$TEST_DIR/tmp/test.py"

    cat > "$TEST_FILE" << 'PYEOF'
def add(a, b):
    return a + b
PYEOF

    TEST_PROMPT="Use the omnihola/claude-code-opencode:opencode skill to review the file at tests/tmp/test.py. Report what OpenCode found."

    if run_with_timeout "$INTEGRATION_TEST_TIMEOUT" "$TEST_OUTPUT" \
        "$CLAUDE_CMD" --plugin-dir "$PLUGIN_DIR" \
        --permission-mode bypassPermissions \
        --tools "Bash,Agent" \
        --print "$TEST_PROMPT"; then
        if grep -qi "opencode\|review" "$TEST_OUTPUT" && [ -s "$TEST_OUTPUT" ]; then
            pass_test
        else
            fail_test "Output doesn't contain expected OpenCode response"
            rm -f "$TEST_OUTPUT" "$TEST_FILE"
            exit 1
        fi
    else
        fail_test "claude CLI execution failed or timed out"
        rm -f "$TEST_OUTPUT" "$TEST_FILE"
        exit 1
    fi

    rm -f "$TEST_OUTPUT" "$TEST_FILE"
fi

echo
if [ "$((TESTS_PASSED + TESTS_SKIPPED))" -eq "$TESTS_RUN" ]; then
    if [ "$TESTS_SKIPPED" -gt 0 ]; then
        echo -e "${GREEN}All tests passed!${NC} ($TESTS_PASSED/$TESTS_RUN, $TESTS_SKIPPED skipped)"
    else
        echo -e "${GREEN}All tests passed!${NC} ($TESTS_PASSED/$TESTS_RUN)"
    fi
    exit 0
else
    echo -e "${RED}Some tests failed.${NC} ($TESTS_PASSED/$TESTS_RUN passed, $TESTS_SKIPPED skipped)"
    exit 1
fi
