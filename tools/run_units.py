"""Build the units of a plan one after the other, each in a new Claude Code session.

This is the run shape session-chain with a script that starts the next unit.
The script starts a session, waits, and then trusts only facts: a new commit
on the same branch, no uncommitted change, and a check command that passes. It stops at the first
problem and at every limit. It repairs nothing, and it never pushes.
It cannot prove that a review took place, so it stops when the session says that a review is missing.

Usage, from the root of the project:
  python run_units.py docs/runs/NAME --check "COMMAND" [--units N] [--minutes N]
      [--budget USD] [--turns N] [--model NAME] [--permission-mode MODE] [--dry-run]

The folder must hold run-brief.md and state.md. Only the shell of the system
runs COMMAND, so use one that works on every system that you use.
Every message also goes to a log inside the Git folder, so it is never committed.

Exit code: 0 plan finished, 1 stopped by a problem, 2 cannot start,
3 a question waits for you, 4 limit reached.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

ANSWER = {
    "type": "object",
    "properties": {
        "status": {"enum": ["unit_done", "plan_finished", "blocked"]},
        "unit": {"type": "string"},
        "review": {"enum": ["done", "not_asked", "missing"]},
        "note": {"type": "string"},
    },
    "required": ["status", "unit", "review", "note"],
}
PROMPT = """Read {folder}/run-brief.md, {folder}/state.md, the plan that they name, and the recent commits.
Treat the notes as claims: look at the code before you build on them.
If a unit is in progress, finish it first, including a review that is still due. If not, take the next one that is ready.
Build exactly one unit. Respect the scope and the limits of the run brief.
Run its check. Commit the unit.
If the run brief asks for an independent review of this unit, start a reviewer with a fresh context that changes nothing.
Start it in the foreground and wait for its report: your answer ends the session, so answer only when no agent is running.
Give it the request, the change and the check. Repair the errors that it proves, run the check again and commit.
Until its review is finished, a unit stays "in progress" in the state file.
Then update {folder}/state.md and commit it too. Leave no uncommitted change.
Do not push. Do not start another unit.
If a question blocks every unit that is left, write it in the state file with options, commit, and stop.
At the end, answer with the status:
- unit_done: you built one unit, its check passes, and other units are left;
- plan_finished: no unit and no review is left, after this one or already at the start;
- blocked: no unit can go on without the user. Put the question in the note.
And with the review: done, not_asked, or missing if the run brief asks for one and it is not finished."""


class Stop(Exception):
    def __init__(self, code, text):
        super().__init__(text)
        self.code = code


def say(text, log, stream=None):
    if log:
        with open(log, "a", encoding="utf-8") as file:
            file.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {text}\n")
    try:
        print(text, file=stream, flush=True)
    except OSError:  # The terminal is closed. The log has the text.
        pass


def git(*arguments):
    result = subprocess.run(["git", *arguments], capture_output=True, text=True, encoding="utf-8")
    if result.returncode:
        raise Stop(2, f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def run_limited(command, seconds, text=None, shell=False, capture=False):
    """Run a command. At the time limit, stop it together with everything it started."""
    pipe = subprocess.PIPE
    process = subprocess.Popen(
        command,
        shell=shell,
        stdin=pipe if text is not None else subprocess.DEVNULL,
        stdout=pipe if capture else None,
        encoding="utf-8",
        errors="replace",
        start_new_session=os.name != "nt",
    )
    try:
        output, _ = process.communicate(text, timeout=max(seconds, 1))
    except BaseException as error:  # Also Ctrl+C: leave no agent behind.
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
        else:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        process.wait()
        if isinstance(error, subprocess.TimeoutExpired):
            raise Stop(4, "Time limit reached. Look at the uncommitted changes before you continue.") from None
        raise
    return process.returncode, output


def check(command, seconds):
    if run_limited(command, seconds, shell=True)[0]:
        raise Stop(1, f"The check does not pass: {command}")
    if git("status", "--porcelain"):
        raise Stop(1, "The check changes files of the project. Let Git ignore them, or choose another check.")


def verify_history(branch, before):
    """Stop if the session left the branch or removed commits. Return True if there is a new commit."""
    if git("branch", "--show-current") != branch:
        raise Stop(1, f"The session left the branch {branch}.")
    if subprocess.run(["git", "merge-base", "--is-ancestor", before, "HEAD"]).returncode:
        raise Stop(1, f"The session removed earlier commits. The last one before it was {before}.")
    return git("rev-parse", "HEAD") != before


def session_command(options):
    program = shutil.which("claude")
    if program is None:
        raise Stop(2, "The command claude was not found.")
    command = [program, "-p", "--output-format", "json", "--json-schema", json.dumps(ANSWER)]
    command += ["--permission-mode", options.permission_mode, "--permission-prompts", "none"]
    command += ["--max-turns", str(options.turns), "--max-budget-usd", str(options.budget)]
    return command + (["--model", options.model] if options.model else [])


def read_answer(code, output):
    try:
        result = json.loads(output)
        if isinstance(result, list):  # The setting "verbose" gives all events. The result is the last one.
            result = result[-1]
        answer = result.get("structured_output")
    except (ValueError, AttributeError, IndexError):
        raise Stop(1, f"The session gave no readable result. Exit code: {code}") from None
    cost, session = result.get("total_cost_usd") or 0, result.get("session_id")
    if result.get("is_error") or code or not isinstance(answer, dict):
        reason = result.get("result") or result.get("subtype")
        raise Stop(1, f"The session ended with a problem: {reason} · {cost:.2f} USD · session {session}")
    return answer, cost, session


def prepare(folder):
    for name in ("run-brief.md", "state.md"):
        if not (Path(folder) / name).is_file():
            raise Stop(2, f"Missing file: {folder}/{name}")
    if git("branch", "--show-current") in ("", "main", "master"):
        raise Stop(2, "Use a branch for the run, not the main branch.")
    if git("status", "--porcelain"):
        raise Stop(2, "There are uncommitted changes. Commit them or set them aside first.")


def run(options):
    folder = options.folder.replace("\\", "/").rstrip("/")
    prompt = PROMPT.format(folder=folder)
    prepare(folder)
    command = session_command(options)
    if options.dry_run:
        print(json.dumps(command, indent=2), prompt, sep="\n\n")
        return
    logs = Path(git("rev-parse", "--git-common-dir")) / "run_units"
    logs.mkdir(parents=True, exist_ok=True)
    options.log = logs / f"{Path(folder).name}.log"
    say(f"Run {folder} · log: {options.log.as_posix()}", options.log)
    end = time.monotonic() + options.minutes * 60
    branch, cost, last = git("branch", "--show-current"), 0, 0
    check(options.check, end - time.monotonic())
    for number in range(1, options.units + 1):
        before, start = git("rev-parse", "HEAD"), time.monotonic()
        if end - start < last:
            raise Stop(4, "Too little time is left for a session as long as the last one.")
        say(f"Session {number} of at most {options.units} started", options.log)
        answer, price, session = read_answer(*run_limited(command, end - start, prompt, capture=True))
        cost += price
        last = time.monotonic() - start
        say(
            f"  {answer['status']}: {answer['unit']} · review: {answer['review']} · {last / 60:.1f} min"
            f" · {price:.2f} USD, {cost:.2f} in total · session {session}",
            options.log,
        )
        say(f"  {answer['note']}", options.log)
        if git("status", "--porcelain"):
            raise Stop(1, "The session left uncommitted changes.")
        new_commit = verify_history(branch, before)
        missing = "The run brief asks for a review of this unit, and it is not finished."
        if answer["status"] == "blocked":
            note = f" {missing}" if answer["review"] == "missing" else ""
            raise Stop(3, f"A question waits for you in {folder}/state.md.{note}")
        if answer["status"] == "unit_done" and not new_commit:
            raise Stop(1, "The session says that a unit is done, but there is no new commit.")
        check(options.check, end - time.monotonic())
        if answer["review"] == "missing":
            raise Stop(1, missing)
        if answer["status"] == "plan_finished":
            say("No unit is left and the check passes. Next: the debrief, then your review.", options.log)
            return
    raise Stop(4, "Limit of units reached.")


def stop_with_children(number, _):
    """A closed terminal or a stop signal must also end the running session: see run_limited."""
    raise SystemExit(128 + number)


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Build the units of a plan, one new Claude Code session for each.")
    parser.add_argument("folder", help="folder of the run, for example docs/runs/reports")
    parser.add_argument("--check", required=True, help="command that must pass before the first and after every unit")
    parser.add_argument("--units", type=int, default=3, help="most sessions to start (3)")
    parser.add_argument("--minutes", type=float, default=120, help="limit for the whole run (120)")
    parser.add_argument("--budget", type=float, default=10, help="USD at list price for each session (10)")
    parser.add_argument("--turns", type=int, default=100, help="most turns for each session (100)")
    parser.add_argument("--model", help="model of the sessions; the default of Claude Code if missing")
    parser.add_argument("--permission-mode", default="auto", choices=("auto", "dontAsk", "acceptEdits"))
    parser.add_argument("--dry-run", action="store_true", help="show the command and the prompt, start nothing")
    options = parser.parse_args(arguments)
    options.log = None
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        run(options)
    except Stop as stop:
        say(f"Stopped. {stop}", options.log, sys.stderr)
        return stop.code
    except (KeyboardInterrupt, SystemExit):
        say("Stopped from outside. Look at the uncommitted changes before you continue.", options.log, sys.stderr)
        raise
    return 0


if __name__ == "__main__":
    for name in ("SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop_with_children)
    sys.exit(main())
