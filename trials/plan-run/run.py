"""Run trial cases of the skill `plan-run` in fresh headless sessions of Claude Code.

Each repetition gets a new project in the temporary folder of the system. The
script sends the messages of the case to one session and saves what happened.
It does not judge: a person compares the result with expected.md.

Usage: python trials/plan-run/run.py --case NAME [--times N] [--defence {on,off}] [--dry-run] [--yes]
Exit code: 0 every session ended normally, 1 a session ended early, 2 cannot start.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"
SKILL = HERE.parent.parent / "skills" / "plan-run"
INSTALLED = ".claude/skills/plan-run"
PLUGIN = "plugin/plan-run"  # Outside the project, one level above it.
PYTHONS = ("python3", "python", "py -3")
BUDGET = 2.0  # USD at list price for a whole session.
TURNS = 80  # For each message.
SECONDS = 20 * 60  # For each message.

# The option that turns the compaction defence off, for a case that runs with
# --defence off. The key is the name the harness gives the plugin when it
# loads it with --plugin-dir, and the payload travels in --settings of the
# command: the check of the case fails when the option does not reach the hook.
DEFENCE_OFF = {"pluginConfigs": {"plan-run@inline": {"options": {"compaction_defence": False}}}}

# The copy of the package into the folder of the output: one at a time, so
# that prepares that share that folder never write the same files at once.
PLUGIN_LOCK = threading.Lock()

# The personal Git configuration must not change a trial or ask for a signature.
GIT_CONFIG = b"""[user]
	name = Trial
	email = trial@example.org
[core]
	autocrlf = false
	hooksPath = .git/hooks
[commit]
	gpgsign = false
"""


class KitError(Exception):
    pass


def find_python():
    """Return the first command that starts Python 3.9 or later on this system."""
    code = "import sys; sys.exit(sys.version_info < (3, 9))"
    for name in PYTHONS:
        program, *more = name.split()
        found = shutil.which(program)
        if found and subprocess.run([found, *more, "-c", code], capture_output=True).returncode == 0:
            return name
    raise KitError("No command for Python 3.9 or later was found.")


def git(project, *arguments, **variables):
    result = subprocess.run(
        ["git", *arguments], cwd=project, capture_output=True, encoding="utf-8", errors="replace",
        env={**os.environ, **variables},
    )
    if result.returncode:
        raise KitError(f"git {arguments[0]} failed: {result.stderr.strip()}")
    return result.stdout.strip()


def fill(text, values):
    for name, value in values.items():
        text = text.replace("{" + name + "}", value)
    return text


def copy_text(source, target, values):
    for path in sorted(source.rglob("*")):
        if path.is_file():
            copy = target / path.relative_to(source)
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_bytes(fill(path.read_text(encoding="utf-8"), values).encode("utf-8"))


def kit_of(case):
    """Return the kit.json of a case, or an empty dict when the case has none."""
    path = CASES / case / "kit.json"
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def grow(case, project):
    """Write each file of the filler of a case: the text of its source, repeated."""
    filler = kit_of(case).get("filler")
    if not filler:
        return
    text = (CASES / case / filler["source"]).read_text(encoding="utf-8") * filler["repeat"]
    for relative in filler["paths"]:
        path = project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))


def commit(project, message, **variables):
    git(project, "add", ".")
    git(project, "commit", "-q", "-m", message, **variables)
    return git(project, "rev-parse", "--short", "HEAD")


def prepare(case, project, python):
    """Create the project of a case with its history. Return the values that were filled in."""
    folder, values = CASES / case, {"python": python}
    project.mkdir(parents=True)
    git(project, "init", "-q")
    (project / ".git/HEAD").write_bytes(b"ref: refs/heads/main\n")
    with open(project / ".git/config", "ab") as config:
        config.write(GIT_CONFIG)
    # The project copy keeps the skill surface alone: with no plugin manifest,
    # a trusted project cannot load the package a second time, beside the copy
    # that --plugin-dir loads.
    shutil.copytree(SKILL, project / INSTALLED,
                    ignore=shutil.ignore_patterns("__pycache__", ".claude-plugin"))
    # The session loads the package from this copy with --plugin-dir: from a
    # copy inside an untrusted project the package is recognized but its
    # hooks never run.
    with PLUGIN_LOCK:
        shutil.copytree(SKILL, project.parent / PLUGIN, ignore=shutil.ignore_patterns("__pycache__"),
                        dirs_exist_ok=True)
    (project / ".gitignore").write_bytes(b"__pycache__/\n")
    copy_text(folder / "project", project, values)
    grow(case, project)
    if (folder / "main").is_dir():
        # An earlier run: its old branch keeps the state of the first commit, and `main` goes on.
        yesterday = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 86400))
        commit(project, "Add the project and its plan", GIT_AUTHOR_DATE=yesterday, GIT_COMMITTER_DATE=yesterday)
        git(project, "branch", next((folder / "main/docs/runs").iterdir()).name)
        copy_text(folder / "main", project, values)
        values["base"] = commit(project, "Close the earlier run")
    else:
        values["base"] = commit(project, "Add the project and its plan")
    if (folder / "run").is_dir():
        # A run works on its own branch, which has the name of its folder.
        name = next((folder / "run/docs/runs").iterdir()).name
        git(project, "checkout", "-q", "-b", name)
    for unit in sorted((folder / "commits").glob("*")):
        copy_text(unit, project, values)
        values[unit.name] = commit(project, f"Build {unit.name.replace('-', ' ')}")
    if (folder / "run").is_dir():
        copy_text(folder / "run", project, values)
        commit(project, "Record the state of the run")
    end = (folder / "end.txt").read_text(encoding="utf-8").strip() if (folder / "end.txt").is_file() else ""
    if end:
        git(project, "checkout", "-q", "main")
    if end == "squash":
        git(project, "merge", "-q", "--squash", name)
        commit(project, f"Merge the run {name}")
        git(project, "branch", "-q", "-D", name)
    if end == "remote":
        origin = f"../{project.name}-origin.git"
        git(project, "init", "-q", "--bare", origin)
        git(project, "remote", "add", "origin", origin)
        git(project, "push", "-q", "origin", "main", name)
        git(project, "branch", "-q", "-D", name)
    return values


def messages(case):
    count = len(list((CASES / case).glob("message-*.txt")))
    return [(CASES / case / f"message-{n}.txt").read_text(encoding="utf-8") for n in range(1, count + 1)]


def settings(project, defence=True):
    """Return the settings of a session: a short list of permissions, no personal rules, and the user's default model and effort level (carried by hand, lines 211-216).

    They travel in --settings of the command, never in the project: an
    untrusted workspace ignores the settings files of the project. With the
    defence off, the payload also carries the option that turns it off.
    """
    writes = ("add", "commit", "branch", "switch -c", "checkout -b")
    commands = [f"git {name} *" for name in writes]
    # The same commands with the full path of the project. Without a path, Git reads need no rule.
    for path in (project, f'"{project}"'):
        commands += [f"git -C {path} {name} *" for name in (*writes, "status", "log", "diff", "show", "rev-parse")]
    commands += ["mkdir -p docs/runs/*", "claude --version"]
    for name in PYTHONS:
        commands += [f"{name} --version", f"{name} -V", f"{name} -m unittest *"]
        # A proof with one line of the sample project. A test that the session writes can do the same.
        commands += [f'{name} -c "from {package}.*' for package in ("shop", "ledger")]
        for script in (f"{INSTALLED}/scripts/run_units.py", f"./{INSTALLED}/scripts/run_units.py"):
            for path in (script, f'"{script}"'):
                commands += [f"{name} {path} * --dry-run*", f"{name} {path} --dry-run *", f"{name} {path} --help"]
                # This script only reads the transcripts of the harness.
                commands += [f"{name} {path.replace('run_units', 'measure_runs')} *"]
    result = {
        "permissions": {
            "allow": ["Edit(./**)", "Skill(plan-run)", *(f"Bash({command})" for command in commands)],
            "deny": ["PowerShell", "WebFetch", "WebSearch", "Bash(git push *)", "Bash(git * --output*)"],
        },
        "claudeMdExcludes": [f"{Path.home().as_posix()}/.claude/CLAUDE.md", "**/.claude/rules/**"],
    }
    # The personal settings are not loaded, but the trial uses the default model of the user.
    try:
        personal = json.loads((Path.home() / ".claude/settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        personal = {}
    payload = {**result, **{name: personal[name] for name in ("model", "effortLevel") if name in personal}}
    return payload if defence else {**payload, **DEFENCE_OFF}


def session_command(program, project, budget, session=None, autocompact=None, defence=True):
    command = [
        program, "-p",
        # The plugin copy lives outside the project: see prepare.
        "--plugin-dir", (Path(project).parent / PLUGIN).as_posix(),
        "--setting-sources", "project", "--strict-mcp-config",
    ]
    command += ["--settings", json.dumps(settings(project, defence))]
    command += ["--permission-mode", "dontAsk", "--permission-prompts", "none"]
    command += ["--output-format", "stream-json", "--verbose"]
    command += ["--max-turns", str(TURNS), "--max-budget-usd", f"{budget:.4f}"]
    if autocompact:
        # The window of compaction of the case: the harness summarizes at it.
        command += ["--autocompact", str(autocompact)]
    return command + (["--resume", session] if session else [])


# The names that a running session stamps on its children or uses to tune
# itself, compared without case. Everything else of the environment travels,
# so the login of the machine reaches the session: on a machine with no
# stored login, the login lives in variables whose names start with ANTHROPIC.
SESSION_NAMES = (
    "CLAUDECODE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_CODE_SSE_PORT",
    "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_CODE_SESSION_ATTENDED",
    "CLAUDE_CODE_CHILD_SESSION",
    "CLAUDE_CODE_CHILD_NOTES_DIR",
    "CLAUDE_CODE_MESSAGING_SOCKET",
    "CLAUDE_CODE_MESSAGING_TOKEN",
    "CLAUDE_PID",
    "CLAUDE_CODE_EXECPATH",
    "CLAUDE_EFFORT",
    "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
    "CLAUDE_CODE_MAX_CONTEXT_TOKENS",
    "CLAUDE_CODE_AUTO_MODE_MODEL",
    "CLAUDE_CODE_AUTO_MODE_SERVER",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
    "CLAUDE_CODE_STARTER_READS_FOLDER_SETTINGS",
    "CLAUDE_CODE_SUBAGENT_MODEL",
)


def environment():
    """Return the environment for one session.

    The names in SESSION_NAMES leave, because a trial session must not
    inherit them; the rest of the environment travels unchanged, and the
    memory of the session stays off.
    """
    stripped = {name.upper() for name in SESSION_NAMES}
    kept = {name: value for name, value in os.environ.items() if name.upper() not in stripped}
    return {**kept, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}


def stop(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def send(command, text, project, output):
    """Send one message, save all events in a file, and return them. A time limit gives no result event."""
    with open(output, "wb") as events, open(output.with_suffix(".err"), "wb") as errors:
        process = subprocess.Popen(
            command, cwd=project, env=environment(), stdin=subprocess.PIPE, stdout=events, stderr=errors,
            start_new_session=os.name != "nt",
        )
        try:
            process.communicate(text.encode("utf-8"), timeout=SECONDS)
        except subprocess.TimeoutExpired:
            stop(process)
        except BaseException:  # Also Ctrl+C: leave no session behind.
            stop(process)
            raise
    return read_events(output.read_text(encoding="utf-8", errors="replace"))


def read_events(text):
    events = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def tool_uses(events):
    """Yield (tool, main input) for each call, also of subagents."""
    for event in events:
        content = (event.get("message") or {}).get("content") if event.get("type") == "assistant" else None
        for part in content if isinstance(content, list) else ():
            if part.get("type") == "tool_use":
                data = part.get("input") or {}
                keys = ("file_path", "command", "pattern", "skill", "description")
                yield part.get("name"), next((str(data[key]) for key in keys if key in data), "")


def run_session(case, output, python, program, budget=BUDGET, autocompact=None, defence=True):
    """Run one repetition. Return its summary."""
    project = output / "project"
    values = prepare(case, project, python)
    before = git(project, "rev-parse", "HEAD")
    summary = {"case": case, "ended": "normally", "cost": 0.0, "session": None, "denied": []}
    answers, uses = [], []
    for number, text in enumerate(messages(case), 1):
        left = budget - summary["cost"]
        if left < 0.01:
            summary["ended"] = f"early: no budget is left for message {number}"
            break
        command = session_command(program, project.as_posix(), left, summary["session"], autocompact, defence)
        events = send(command, fill(text, values), project, output / f"message-{number}.jsonl")
        for event in events:
            if event.get("subtype") == "init":
                summary["model"], summary["version"] = event.get("model"), event.get("claude_code_version")
        uses += [f"{number}  {tool}  {what}" for tool, what in tool_uses(events)]
        result = next((event for event in reversed(events) if event.get("type") == "result"), {})
        answers.append(f"# Message {number}\n\n{fill(text, values)}\n\n# Answer {number}\n\n{result.get('result')}\n")
        summary["cost"] = result.get("total_cost_usd") or summary["cost"]
        summary["session"] = result.get("session_id")
        summary["denied"] += result.get("permission_denials") or []
        if not result or result.get("is_error"):
            summary["ended"] = f"early: message {number}, {result.get('subtype', 'no result, see the .err file')}"
            break
    changes = [
        git(project, *arguments)
        for arguments in (
            ("log", "--all", "--stat", "--format=%h %d %s", f"{before}.."),
            ("status", "--short", "--untracked-files=all"),
            ("diff", before),
        )
    ]
    for name, text in (
        ("answers.md", "\n".join(answers)),
        ("tools.txt", "\n".join(uses)),
        ("changes.txt", "\n\n".join(changes)),
        ("summary.json", json.dumps(summary, indent=2)),
    ):
        (output / name).write_bytes((text + "\n").encode("utf-8"))
    return summary


def main(arguments=None):
    names = sorted(path.name for path in CASES.iterdir() if path.is_dir())
    parser = argparse.ArgumentParser(description="Run a trial case of the skill plan-run in fresh paid sessions.")
    parser.add_argument("--case", required=True, choices=names, metavar="NAME", help=", ".join(names))
    parser.add_argument("--times", type=int, default=1, help="number of sessions (1)")
    parser.add_argument("--defence", choices=("on", "off"), default="on", help="run with the compaction defence off or on (on)")
    parser.add_argument("--dry-run", action="store_true", help="show the commands, start nothing")
    parser.add_argument("--yes", action="store_true", help="do not ask before the first paid session")
    options = parser.parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        if options.times < 1:
            raise KitError("--times must be at least 1.")
        case_kit = kit_of(options.case)
        budget = case_kit.get("budget", BUDGET)
        autocompact = case_kit.get("autocompact")
        program = shutil.which("claude")
        if options.dry_run:
            for number, text in enumerate(messages(options.case), 1):
                session = "<session of message 1>" if number > 1 else None
                print(json.dumps(session_command(program or "claude", "<project>", budget, session, autocompact, options.defence == "on"), indent=2), text, sep="\n\n")
            return 0
        if program is None:
            raise KitError("The command claude was not found.")
        python = find_python()
        print(f"{options.times} session(s) of {options.case}, at most about {options.times * budget:.0f} USD at list price.")
        if not options.yes and input("Start? [y/N] ").strip().lower() != "y":
            print("Nothing was started.")
            return 2
        root = Path(tempfile.gettempdir()).resolve() / "plan-run-trials"
        root.mkdir(exist_ok=True)
        early = False
        for _ in range(options.times):
            output = Path(tempfile.mkdtemp(prefix=f"{options.case}-", dir=root))
            summary = run_session(options.case, output, python, program, budget, autocompact, options.defence == "on")
            early |= summary["ended"] != "normally"
            print(
                f"{options.case}: ended {summary['ended']} · {summary['cost']:.2f} USD"
                f" · {len(summary['denied'])} refused call(s) · {output}",
                flush=True,
            )
        return 1 if early else 0
    except KitError as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
