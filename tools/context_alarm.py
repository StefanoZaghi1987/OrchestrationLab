"""Warn an agent in Claude Code when its context passes a limit.

Hooks do not receive the current size of the context, but the status line does.
So this script has two parts, and a small file in ~/.cache connects them:

  status  runs as the status line: saves the size and shows it
  hook    runs as a hook: when the size passes the limit, tells the agent once
          to finish its unit, save the state and start nothing new

It never clears or compacts a conversation. It stores only a number for each session.

Usage: python tools/context_alarm.py status [-- OTHER STATUS LINE COMMAND]
       python tools/context_alarm.py hook [--limit TOKENS]

Setup: docs/harnesses/claude-code.md
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

FOLDER = Path.home() / ".cache" / "orchestrationlab-context"
LIMIT = 200_000  # An alarm, not a proven limit: see docs/method/context.md
MESSAGE = (
    "Context alarm: this conversation holds about {used:,} tokens, and the limit is {limit:,}. "
    "Finish the current unit only: run its check, commit, and update the state file with the exact next step. "
    "Start no new unit. Then tell the user that a new session can continue from the files. "
    "If the unit cannot be finished soon, write decisions and failed attempts in the state file now."
)


def session_file(data):
    """Return the file of this session, or None if the ID is missing or not safe as a file name."""
    name = data.get("session_id")
    return FOLDER / name if isinstance(name, str) and re.fullmatch(r"[\w-]+", name) else None


def status(data):
    """Save the size of the context and return the text to show."""
    used = (data.get("context_window") or {}).get("total_input_tokens") or 0
    path = session_file(data)
    if path:
        try:
            FOLDER.mkdir(parents=True, exist_ok=True)
            path.write_text(str(used), encoding="utf-8")
        except OSError:
            return "context size not saved"
    return f"context {used // 1000}k"


def hook(data, limit):
    """Return the answer for the harness, or None when there is nothing to say."""
    path = session_file(data)
    # A subagent runs the same hooks with the ID of the main session. Its own size is unknown.
    if path is None or data.get("agent_id"):
        return None
    warned = path.with_name(path.name + ".warned")
    try:
        used = int(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if used < limit:
        warned.unlink(missing_ok=True)
        return None
    if warned.exists():
        return None
    warned.touch()
    text = MESSAGE.format(used=used, limit=limit)
    return {
        "systemMessage": f"Context alarm: about {used:,} tokens",
        "hookSpecificOutput": {"hookEventName": data["hook_event_name"], "additionalContext": text},
    }


def main(arguments=None):
    arguments = list(sys.argv[1:] if arguments is None else arguments)
    other = []
    if "--" in arguments:
        cut = arguments.index("--")
        arguments, other = arguments[:cut], arguments[cut + 1 :]
    parser = argparse.ArgumentParser(description="Warn an agent when its context passes a limit.")
    parser.add_argument("part", choices=("status", "hook"))
    parser.add_argument("--limit", type=int, default=LIMIT, help=f"tokens, {LIMIT} by default")
    options = parser.parse_args(arguments)

    raw = sys.stdin.buffer.read()
    data = json.loads(raw.decode("utf-8"))
    if options.part == "hook":
        answer = hook(data, options.limit)
        if answer:
            print(json.dumps(answer))
        return 0
    text = status(data)
    if other:  # Keep the status line that the user already has.
        # On Windows, "bash" alone would start the one of WSL. Search the PATH, as the shell does.
        other[0] = shutil.which(other[0]) or other[0]
        return subprocess.run(other, input=raw).returncode
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
