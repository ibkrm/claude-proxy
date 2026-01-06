#!/bin/bash
#
# Post-agent script to ensure all code is properly linted
# This should be run after agents have made changes to the codebase
#
# Usage:
#   ./scripts/ensure_linted.sh           # Lint all
#   ./scripts/ensure_linted.sh modified  # Only lint modified files (git status)
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "🔍 Checking code quality..."

# Get the script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT"

if [ "$1" == "modified" ]; then
    echo "📝 Linting only modified files..."

    # Get list of modified Python files
    FILES=$(git diff --name-only --diff-filter=M | grep '\.py$' || true)

    if [ -z "$FILES" ]; then
        echo "✅ No modified Python files found"
        exit 0
    fi

    echo "Files to lint:"
    echo "$FILES"
    echo ""

    # Format each file
    for FILE in $FILES; do
        if [ -f "$FILE" ]; then
            echo "🔨 Formatting: $FILE"
            uv run ruff format "$FILE"
            uv run ruff check --fix "$FILE" || true
        fi
    done

    # Check if formatting changed anything
    if ! git diff --exit-code --quiet; then
        echo -e "${YELLOW}⚠️  Formatting changed files. Please review the changes:${NC}"
        git diff --stat
        echo -e "${YELLOW}💡 Stage the changes with: git add .${NC}"
    fi

else
    echo "🔨 Linting all Python files..."
    make format
fi

echo ""
echo "Running final checks..."
if make check > /dev/null 2>&1; then
    echo -e "${GREEN}✅ All checks passed!${NC}"
    exit 0
else
    echo -e "${RED}❌ Some checks failed. Running 'make check' for details...${NC}"
    make check
    exit 1
fi
