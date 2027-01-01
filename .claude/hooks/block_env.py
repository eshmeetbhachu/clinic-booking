"""PreToolUse hook: block any tool call that touches a .env file (except .env.example).

Claude Code sends the tool call as JSON on stdin. Exit code 2 blocks the call
and shows the message on stderr to Claude. Exit code 0 lets it run.
"""
import json
import re
import sys

# Matches .env, .env.local, .env.production, backend/.env, etc. as a file name,
# but not process.env or import.meta.env (those have a letter before ".env").
ENV_FILE = re.compile(r"""(^|[\s/\\'"=:<>|&;(])\.env(\.[\w-]+)?(?=$|[\s'";|&<>)])""")


def touches_env_file(text: str) -> bool:
    for match in ENV_FILE.finditer(text):
        if match.group(2) != ".example":
            return True
    return False


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0  # not our business; never break Claude Code on bad input

    tool_input = data.get("tool_input") or {}
    # Only check the fields that name files or commands, not file contents,
    # so code such as import.meta.env can still be written.
    fields = ("command", "file_path", "path", "pattern", "notebook_path")
    text = " ".join(str(tool_input[f]) for f in fields if tool_input.get(f))

    if touches_env_file(text):
        print(
            "Blocked by project hook: .env files hold secrets and must not be "
            "read, edited or used in commands. Use .env.example for variable names.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())