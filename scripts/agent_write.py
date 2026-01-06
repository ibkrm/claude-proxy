#!/usr/bin/env python3
"""
Agent-safe file writer that automatically runs linting after writes.

This script should be used by AI agents to write files, ensuring that
all code is automatically formatted and linted according to project standards.

Usage:
    python scripts/agent_write.py path/to/file.py content
    python scripts/agent_write.py --no-lint path/to/file.py content
"""

import sys
from pathlib import Path


def write_file(file_path: str, content: str, run_lint: bool = True) -> bool:
    """Write a file and optionally run linting.

    Args:
        file_path: Path to the file to write
        content: Content to write to the file
        run_lint: Whether to run linting after writing

    Returns:
        True if successful, False otherwise
    """
    path = Path(file_path)

    try:
        # Create parent directories if they don't exist
        path.parent.mkdir(parents=True, exist_ok=True)

        # Write the file
        path.write_text(content)

        print(f"✅ Written: {file_path}")

        # Run linting if requested
        if run_lint and file_path.endswith(".py"):
            import subprocess

            print(f"🔨 Linting: {file_path}")
            result = subprocess.run(
                ["uv", "run", "ruff", "format", file_path],
                capture_output=True,
                text=True,
            )

            result2 = subprocess.run(
                ["uv", "run", "ruff", "check", "--fix", file_path],
                capture_output=True,
                text=True,
            )

            if result.returncode == 0 and result2.returncode == 0:
                print(f"✅ Linted: {file_path}")
                return True
            else:
                print(f"⚠️  Linting had issues: {file_path}")
                if result2.stderr:
                    print(result2.stderr)
                return True  # Still return True, file was written

        return True

    except Exception as e:
        print(f"❌ Error writing {file_path}: {e}")
        return False


def main():
    """Main entry point."""
    if len(sys.argv) < 3:
        print("Usage: agent_write.py [--no-lint] <file_path> <content>")
        print("\nOr use stdin for content:")
        print("  cat file.py | agent_write.py path/to/file.py")
        sys.exit(1)

    run_lint = True
    if sys.argv[1] == "--no-lint":
        run_lint = False
        file_path = sys.argv[2]
        if len(sys.argv) > 3:
            content = sys.argv[3]
        else:
            content = sys.stdin.read()
    else:
        file_path = sys.argv[1]
        if len(sys.argv) > 2:
            content = sys.argv[2]
        else:
            content = sys.stdin.read()

    success = write_file(file_path, content, run_lint)
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
