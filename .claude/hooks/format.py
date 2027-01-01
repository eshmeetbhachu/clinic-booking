"""PostToolUse hook: format Python files with ruff after Claude edits them.

Does nothing if the edited file isn't Python or if ruff isn't installed yet.
Never blocks: always exits 0.
"""
import json
import shutil
import subprocess
import sys


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    file_path = (data.get("tool_input") or {}).get("file_path", "")
    if not file_path.endswith(".py") or shutil.which("ruff") is None:
        return 0

    subprocess.run(["ruff", "format", file_path], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())