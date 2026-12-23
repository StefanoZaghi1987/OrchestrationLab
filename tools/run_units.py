"""Build the units of a plan one after the other, each in a new Claude Code session.

This is the run shape session-chain with a script that starts the next unit.
The script starts a session, waits, and then trusts only facts: a new commit
on the same branch, no uncommitted change, and a check command that passes. It stops at the first
problem and at every limit. It repairs nothing, and it never pushes.
With --by-group, each session is a short coordinator: it gives the units of one group
to fresh workers, one at a time, and ends with its group.
It cannot prove that a review took place, so it stops when the session says that a review is missing.

Usage, from the root of the project:
  python run_units.py docs/runs/NAME --check "COMMAND" [--units N] [--minutes N]
      [--budget USD] [--turns N] [--model NAME] [--permission-mode MODE]
      [--by-group] [--wait-at-limit] [--dry-run]
      [--backlog FOLDER [--milestone NAME] [--group-size N]]

With --backlog, the script itself chooses the next task from the files of Backlog.md: a task is
ready when everything it depends on is done. A task that waits for an answer is left out, and the
others go on. Without it, the session chooses the next unit from the state file.

The folder must hold run-brief.md and state.md. Only the shell of the system
runs COMMAND, so use one that works on every system that you use.
Every message also goes to a log inside the Git folder, so it is never committed.

Exit code: 0 plan finished, 1 stopped by a problem, 2 cannot start,
3 a question waits for you, 4 limit reached.
"""

import argparse
import json
import os
import re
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
        "units_done": {"type": "integer"},
        "review": {"enum": ["done", "not_asked", "missing"]},
        "waiting": {"type": "array", "items": {"type": "string"}},
        "note": {"type": "string"},
    },
    "required": ["status", "unit", "units_done", "waiting", "review", "note"],
}
START = """Read {folder}/run-brief.md, {folder}/state.md, the plan that they name, and the recent commits.
Treat the notes as claims: look at the code before you build on them.
The state file is {folder}/state.md.
"""
NEXT_UNIT = """The state of each unit is in the state file.
If a unit is in progress, finish it first, including a review that is still due. If not, take the next one that is ready.
"""
NEXT_GROUP = """The run brief lists the groups of units, and the state file holds the state of each unit.
Take the first group with a unit that is in progress or ready.
"""
FROM_BACKLOG = """The script chose the work from the task tracker. Each task is one unit. Work only on:
{tasks}
The state of each unit is in the file of its task: set its status to "In Progress" before the work, and to "{done}" after its check and its review, and commit the file. Change no other task.
A task that failed or waits for an answer stays "In Progress".
In the state file, write only what the tracker cannot hold: the check result, the reason of a failure and the open questions.
"""
ONE_UNIT = """Build exactly one unit. Respect the scope and the limits of the run brief.
Run its check. Commit the unit.
If the run brief asks for an independent review of this unit, start a reviewer with a fresh context that changes nothing.
Start it in the foreground and wait for its report: your answer ends the session, so answer only when no agent is running.
Give it the request, the change and the check. Repair the errors that it proves, run the check again and commit.
Until its review is finished, a unit stays "in progress".
Then update the state file and commit it too. Leave no uncommitted change.
Do not push. Do not start another unit.
"""
ONE_GROUP = """You are the coordinator of this group. You write no code. Decide only what the run brief lets you decide, and record it in the state file at once.
For each unit of the group that is ready, one at a time, in the order of the dependencies:
1. Mark it "in progress". If it was in progress already, look at the files and commits first.
2. Start one fresh worker in the foreground and wait for it. Give it a complete brief: the request, the files, the scope, the check, the decisions that it needs. Write and commit this brief as a file, as the run brief says. It builds the unit, runs the check, commits, writes its report file, and does not push.
3. Look at the commit and run the check yourself. The word of the worker is not proof.
4. If the run brief asks for an independent review of this unit, start a fresh reviewer that changes nothing. Give the errors that it proves to a fresh worker, and run the check again.
5. Mark the unit "done", record the check result and the commit, and commit the state file together with the report.
After two failed repairs of one problem, mark the unit "failed" and leave the units that depend on it.
Never have two workers at the same time. Your answer ends the session, so answer only when no agent is running.
Stop when the group is finished, or earlier at a verified unit if a context alarm tells you so.
Leave no uncommitted change. Do not push. Do not start another group.
"""
END = """If a question blocks every unit that is left, write it in the state file with options, commit, and stop.
At the end, answer with the status:
- unit_done: at least one unit was built, its check passes, and other units are left;
- plan_finished: no unit and no review of a unit is left, after this session or already at the start;
- blocked: no unit can go on without the user. Put the question in the note.
Give in units_done the number of units that this session finished, each with its own commit.
Give in waiting the ID of each unit that you could not finish because of a question or a failure: only the ID, as it is written in the plan or the tracker.
And give the review: done, not_asked, or missing if the run brief asks for a review of a unit and it is not finished.
A final review of the whole change does not count here: the debrief starts it."""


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


def run_limited(command, seconds, text=None, shell=False, capture=False, environment=None):
    """Run a command. At the time limit, stop it together with everything it started."""
    pipe = subprocess.PIPE
    process = subprocess.Popen(
        command,
        shell=shell,
        stdin=pipe if text is not None else subprocess.DEVNULL,
        stdout=pipe if capture else None,
        encoding="utf-8",
        errors="replace",
        env=environment,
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


def fields_of(text, path):
    """Read the simple YAML of Backlog.md: values, lists and folded text."""
    header = re.match(r"---\n(.*?)\n---", text, re.S)
    if header is None:
        raise Stop(2, f"No header in the task file {path}")
    fields, key = {}, None
    for line in header.group(1).splitlines():
        start = re.match(r"([\w-]+):\s*(.*)$", line)
        if start:
            key, value = start.groups()
            inline = re.fullmatch(r"\[(.*)\]", value)
            if inline:
                fields[key] = [item.strip(" '\"") for item in inline.group(1).split(",") if item.strip()]
            else:
                fields[key] = "" if re.fullmatch(r"[>|][+-]?", value) else value.strip("'\"")
        elif key and re.match(r"\s*- ", line):
            fields[key] = [*(fields[key] or []), line.split("- ", 1)[1].strip(" '\"")]
        elif key and line.strip() and isinstance(fields[key], str):
            fields[key] = f"{fields[key]} {line.strip()}".strip()
    return fields


class Backlog:
    """The tasks of Backlog.md, read from their files. Its command line is not needed."""

    def __init__(self, folder, milestone=None):
        self.folder, self.tasks = Path(folder), {}
        if not git("ls-files", "--", folder):
            raise Stop(2, f"Git holds no file in {folder}. The script needs a backlog that is committed.")
        config = self.folder / "config.yml"
        if not config.is_file():
            raise Stop(2, f"Missing file: {config.as_posix()}")
        states = re.search(r"^statuses:\s*\[(.*)\]", config.read_text(encoding="utf-8"), re.M)
        self.done = states.group(1).split(",")[-1].strip(" '\"") if states else "Done"
        for part in ("completed", "tasks"):
            for path in sorted((self.folder / part).glob("*.md")):
                task = fields_of(path.read_text(encoding="utf-8"), path)
                if not task.get("id"):
                    raise Stop(2, f"No id in the task file {path}")
                task["path"] = path.as_posix()
                task["finished"] = part == "completed" or task.get("status", "").lower() == self.done.lower()
                self.tasks[task["id"].upper()] = task
        self.children = {}
        for name, task in self.tasks.items():
            if task.get("parent_task_id"):
                self.children.setdefault(task["parent_task_id"].upper(), []).append(name)
        self.scope = self.members(milestone)

    def members(self, milestone):
        """A task with subtasks is only their frame: the subtasks are the units."""
        units = [name for name in self.tasks if name not in self.children]
        if milestone is None:
            return units
        wanted = {milestone.lower()}
        for path in (self.folder / "milestones").glob("*.md"):
            about = fields_of(path.read_text(encoding="utf-8"), path)
            if milestone.lower() in (about.get("id", "").lower(), about.get("title", "").lower()):
                wanted |= {about.get("id", "").lower(), about.get("title", "").lower()}
        found = [name for name in units if self.milestone(name).lower() in wanted]
        if not found:
            raise Stop(2, f"No task has the milestone {milestone}.")
        return found

    def milestone(self, name):
        task = self.tasks.get(name, {})
        return task.get("milestone") or (self.milestone(task["parent_task_id"].upper()) if task.get("parent_task_id") else "")

    def is_done(self, name):
        children = self.children.get(name)
        return self.tasks[name]["finished"] or bool(children) and all(map(self.is_done, children))

    def needs(self, name):
        """What must be done first, also for the task that contains this one."""
        task = self.tasks[name]
        needs = {item.upper() for item in task.get("dependencies") or []}
        parent = (task.get("parent_task_id") or "").upper()
        if parent in self.tasks:
            needs |= self.needs(parent) - {name}
        unknown = needs - set(self.tasks)
        if unknown:
            raise Stop(2, f"{name} depends on a task that does not exist: {', '.join(sorted(unknown))}")
        return needs

    def left(self):
        return [name for name in self.scope if not self.is_done(name)]

    def order(self, without=()):
        """Return the tasks that can be built one after the other: started ones first, then by rank."""

        def rank(name):
            task = self.tasks[name]
            started = task.get("status", "").lower() == "in progress"
            return not started, float(task.get("ordinal") or "inf"), [int(part) for part in re.findall(r"\d+", name)]

        left, result = [name for name in self.left() if name not in without], []
        while True:
            ready = [name for name in left if all(self.is_done(need) or need in result for need in self.needs(name))]
            if not ready:
                return result
            result.append(min(ready, key=rank))
            left.remove(result[-1])

    def describe(self, names):
        return "\n".join(f"- {name}: {self.tasks[name].get('title', '')} ({self.tasks[name]['path']})" for name in names)


def check(command, seconds):
    if run_limited(command, seconds, shell=True)[0]:
        raise Stop(1, f"The check does not pass: {command}")
    if git("status", "--porcelain"):
        raise Stop(1, "The check changes files of the project. Let Git ignore them, or choose another check.")


def verify_history(branch, before):
    """Stop if the session left the branch or removed commits. Return the number of new commits."""
    if git("branch", "--show-current") != branch:
        raise Stop(1, f"The session left the branch {branch}.")
    if subprocess.run(["git", "merge-base", "--is-ancestor", before, "HEAD"]).returncode:
        raise Stop(1, f"The session removed earlier commits. The last one before it was {before}.")
    return int(git("rev-list", "--count", f"{before}..HEAD"))


def session_command(options):
    program = shutil.which("claude")
    if program is None:
        raise Stop(2, "The command claude was not found.")
    command = [program, "-p", "--output-format", "json", "--json-schema", json.dumps(ANSWER)]
    command += ["--permission-mode", options.permission_mode, "--permission-prompts", "none"]
    command += ["--max-turns", str(options.turns), "--max-budget-usd", str(options.budget)]
    command += ["--disallowedTools", "Bash(git push *)", "PowerShell(git push *)"]  # Help against a mistake, not a boundary.
    return command + (["--model", options.model] if options.model else [])


def session_environment(options, seconds):
    """A worker must start clean, and a session must wait for its agents: this script has its own time limit."""
    environment = dict(os.environ, CLAUDE_CODE_FORK_SUBAGENT="0", CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS="0")
    if options.wait_at_limit:
        environment["CLAUDE_CODE_RETRY_WATCHDOG"] = "1"
        # A limit that ends after the run is an error at once, not a wait until the session is killed.
        for name in ("MAX_WAIT_MS", "MAX_USAGE_LIMIT_WAIT_MS"):
            environment[f"CLAUDE_CODE_RETRY_WATCHDOG_{name}"] = str(int(max(seconds, 1) * 1000))
    return environment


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
    return answer, cost, session, [call.get("tool_name", "?") for call in result.get("permission_denials") or []]


def prepare(folder):
    for name in ("run-brief.md", "state.md"):
        if not (Path(folder) / name).is_file():
            raise Stop(2, f"Missing file: {folder}/{name}")
    if git("branch", "--show-current") in ("", "main", "master"):
        raise Stop(2, "Use a branch for the run, not the main branch.")
    if git("status", "--porcelain"):
        raise Stop(2, "There are uncommitted changes. Commit them or set them aside first.")


def make_prompt(options, folder, backlog=None, names=()):
    if backlog:
        choice = FROM_BACKLOG.format(folder=folder, tasks=backlog.describe(names), done=backlog.done)
    else:
        choice = NEXT_GROUP if options.by_group else NEXT_UNIT
    fixed = (ONE_GROUP if options.by_group else ONE_UNIT) + END
    return START.format(folder=folder) + choice + fixed.format(folder=folder)


def choose(options, waiting):
    """Return the backlog and the next tasks. An empty list means that nothing is left."""
    backlog = Backlog(options.backlog, options.milestone)
    if not backlog.left():
        return backlog, []
    names = backlog.order(waiting)[: options.group_size if options.by_group else 1]
    if not names:
        raise Stop(3, f"Every task that is left waits for you or for another task: {', '.join(backlog.left())}")
    return backlog, names


def named(name, texts):
    """Say if a text names this task: "TASK-2: title" does, "TASK-2.1" and "TASK-21" do not."""
    return any(re.search(rf"(?<![\w.-]){re.escape(name)}(?!\w|[.-]\w)", text.upper()) for text in texts)


def compare(options, before, names, answer):
    """Compare the word of the session with the files of the backlog. Return the tasks that wait."""
    after = Backlog(options.backlog, options.milestone)
    closed = {name for name in after.tasks if after.tasks[name]["finished"]}
    closed -= {name for name in before.tasks if before.tasks[name]["finished"]}
    frames = {name for name in after.children if after.is_done(name)}
    if closed - set(names) - frames:
        raise Stop(1, f"The session closed other tasks: {', '.join(sorted(closed - set(names) - frames))}")
    finished = closed & set(names)
    if len(finished) < answer.get("units_done", 0) or (answer["status"] == "unit_done" and not finished):
        raise Stop(1, f"The session says that it finished its work, but not every task is \"{after.done}\" in the backlog.")
    left = set(names) - finished
    stated = {name for name in left if named(name, answer.get("waiting", []))}
    return left if answer["status"] == "blocked" or not finished else stated


def run(options):
    folder = options.folder.replace("\\", "/").rstrip("/")
    prepare(folder)
    command = session_command(options)
    waiting, backlog, names = set(), None, []
    if options.backlog:
        backlog, names = choose(options, waiting)
    if options.dry_run:
        if backlog:
            print("Order of the tasks:", backlog.describe(backlog.order()), sep="\n", end="\n\n")
        print(json.dumps(command, indent=2), make_prompt(options, folder, backlog, names), sep="\n\n", flush=True)
        check(options.check, options.minutes * 60)
        print("\nThe check passes. No session was started.")
        return
    logs = Path(git("rev-parse", "--git-common-dir")) / "run_units"
    logs.mkdir(parents=True, exist_ok=True)
    options.log = logs / f"{Path(folder).name}.log"
    say(f"Run {folder} · log: {options.log.as_posix()}", options.log)
    end = time.monotonic() + options.minutes * 60
    branch, cost, last = git("branch", "--show-current"), 0, 0
    check(options.check, end - time.monotonic())
    for number in range(1, options.units + 1):
        if options.backlog:
            backlog, names = choose(options, waiting)
            if not names:
                break
        before, start = git("rev-parse", "HEAD"), time.monotonic()
        if end - start < last:
            raise Stop(4, "Too little time is left for a session as long as the last one.")
        chosen = f": {', '.join(names)}" if names else ""
        say(f"Session {number} of at most {options.units} started{chosen}", options.log)
        environment = session_environment(options, end - start)
        prompt = make_prompt(options, folder, backlog, names)
        output = run_limited(command, end - start, prompt, capture=True, environment=environment)
        answer, price, session, refused = read_answer(*output)
        cost += price
        last = time.monotonic() - start
        say(
            f"  {answer['status']}: {answer['unit']} · review: {answer['review']} · {last / 60:.1f} min"
            f" · {price:.2f} USD, {cost:.2f} in total · session {session}",
            options.log,
        )
        say(f"  {answer['note']}", options.log)
        if refused:
            say(f"  Refused calls: {len(refused)} ({', '.join(sorted(set(refused)))})", options.log)
        if git("status", "--porcelain"):
            raise Stop(1, "The session left uncommitted changes.")
        commits = verify_history(branch, before)
        missing = "The run brief asks for a review of this unit, and it is not finished."
        if answer["status"] == "blocked" and not backlog:
            note = f" {missing}" if answer["review"] == "missing" else ""
            raise Stop(3, f"A question waits for you in {folder}/state.md.{note}")
        claimed = answer.get("units_done", 0)
        if answer["status"] == "unit_done" and not commits:
            raise Stop(1, "The session says that a unit is done, but there is no new commit.")
        if commits < claimed:
            raise Stop(1, f"The session says that {claimed} unit(s) are done, but there are {commits} new commit(s).")
        check(options.check, end - time.monotonic())
        if answer["review"] == "missing":
            raise Stop(1, missing)
        if backlog:
            new = compare(options, backlog, names, answer)
            waiting |= new
            if new:
                say(f"  Left out until you answer: {', '.join(sorted(new))}", options.log)
        elif answer["status"] == "plan_finished":
            break
    else:
        if not options.backlog or choose(options, waiting)[1]:
            raise Stop(4, "Limit of sessions reached.")
    say("No unit is left and the check passes. Next: the debrief, then your review.", options.log)


def stop_with_children(number, _):
    """A closed terminal or a stop signal must also end the running session: see run_limited."""
    raise SystemExit(128 + number)


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Build the units of a plan, one new Claude Code session for each.")
    parser.add_argument("folder", help="folder of the run, for example docs/runs/reports")
    parser.add_argument("--check", required=True, help="command that must pass before the first and after every unit")
    parser.add_argument("--units", type=int, default=3, help="most sessions to start (3); with --by-group, each one is a group")
    parser.add_argument("--minutes", type=float, default=120, help="limit for the whole run (120)")
    parser.add_argument("--budget", type=float, default=10, help="USD at list price for each session (10)")
    parser.add_argument("--turns", type=int, default=100, help="most turns for each session (100)")
    parser.add_argument("--model", help="model of the sessions; the default of Claude Code if missing")
    parser.add_argument("--permission-mode", default="auto", choices=("auto", "dontAsk", "acceptEdits"))
    parser.add_argument("--by-group", action="store_true", help="one coordinator session for each group of the run brief")
    parser.add_argument("--backlog", metavar="FOLDER", help="choose the next task from this folder of Backlog.md, for example backlog")
    parser.add_argument("--milestone", help="with --backlog: only the tasks of this milestone")
    parser.add_argument("--group-size", type=int, default=4, help="with --backlog and --by-group: most tasks in a group (4)")
    parser.add_argument("--wait-at-limit", action="store_true", help="wait at a usage limit, inside --minutes, instead of stopping")
    parser.add_argument("--dry-run", action="store_true", help="show the command and the prompt, run the check, start no session")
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
