"""Start run_units.py inside a boundary, so that a run can work while nobody watches.

The boundary is a container that an engine starts: docker or podman, chosen with --engine.
It gets a copy of the branch as a Git bundle, never the folder of the project, your home
folder or your Git login. Its network reaches only the model and the names that you allow.
At the end, the new commits come back to the branch, if it did not move.

Usage, from the root of the project:
  python run_isolated.py docs/runs/NAME --check "COMMAND" [options of run_units.py]
      [--engine NAME] [--base IMAGE] [--prepare "COMMAND"] [--allow-host NAME]...
  python run_isolated.py docs/runs/NAME --collect

It needs the command line of the engine (docker or podman), and a login in the variable
CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`) or ANTHROPIC_API_KEY. COMMAND runs in
Linux. Begin with --dry-run: it needs no login.

Exit code: that of run_units.py, or 2 if the boundary cannot start.
"""

import argparse
import contextlib
import ctypes
import hashlib
import os
import platform
import re
import shutil
import signal
import socket
import subprocess
import sys
from pathlib import Path

from engines import ENGINES, select
from run_units import Stop, git, prepare, stop_with_children

LOGIN = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
HOSTS = ("api.anthropic.com", "platform.claude.com")
LIMIT = 63  # The longest name of a boundary, like an instance name of LXD.
CHUNK = 1024 * 1024  # The bundle goes to the boundary in parts of this size, never as a whole.
PLAIN = re.compile(r"[^A-Za-z0-9-]")


def machine():
    """The name of this computer: two computers must not give the same name to a boundary."""
    return platform.node() or socket.gethostname() or "localhost"


def names(folder):
    """Return the exchange folder and the name of the boundary of this run."""
    root = Path(git("rev-parse", "--show-toplevel"))
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    work = Path(git("rev-parse", "--path-format=absolute", "--git-dir"))
    folder = Path(folder)
    # The identity of a run is the path of its folder from the root of the project, so two
    # folders with the same name have two places. The written form of the path does not matter.
    try:
        place = os.path.normcase(os.path.relpath(str(folder), str(root))).replace("\\", "/")
    except ValueError:  # On Windows, a folder on another drive than the project has no relative path.
        raise Stop(2, "The folder of the run is on another drive than the project. Put it inside the project.") from None
    # Two worktrees of one repository share the common Git folder: the place of their Git folder
    # in it, "." for the main one, keeps their boundaries and their refs apart.
    work = os.path.normcase(os.path.relpath(str(work), str(common))).replace("\\", "/")
    sign = hashlib.sha256("\n".join((os.path.normcase(str(common)), machine(), place, work)).encode()).hexdigest()[:8]
    project = PLAIN.sub("-", common.parent.name)[:20].rstrip("-") or "project"
    prefix = f"plan-run-{project}-{sign}-"
    run = PLAIN.sub("-", os.path.normcase(folder.name))[: LIMIT - len(prefix)].rstrip("-") or "run"
    return common / "run_isolated" / f"{run}-{sign}", (prefix + run).rstrip("-")


def values(options, branch):
    """The environment of the boundary: the settings of the run, never a login."""
    settings = {
        "BRANCH": branch,
        "ALLOW": " ".join((*HOSTS, *options.allow_host)),
        "PREPARE": options.prepare,
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_TELEMETRY": "1",
        "DISABLE_ERROR_REPORTING": "1",
    }
    for part in ("name", "email"):
        for role in ("AUTHOR", "COMMITTER"):
            settings[f"GIT_{role}_{part.upper()}"] = git("config", f"user.{part}")
    return settings


def clean(login):
    """Refuse a value that one line of the stream could not carry whole."""
    for key, value in login.items():
        if any(mark in value for mark in ("\n", "\r", "\0")):
            raise Stop(2, f"The variable {key} has a line break or a NUL character.")


def stream(bundle, login):
    """The parts of the standard input of the boundary: the login, one empty line, then the bundle."""
    for key, value in login.items():
        yield f"{key}={value}".encode() + b"\n"
    yield b"\n"
    with open(bundle, "rb") as source:
        for part in iter(lambda: source.read(CHUNK), b""):
            yield part


def harness_version():
    program = shutil.which("claude")
    found = program and re.search(r"\d+\.\d+\.\d+", subprocess.run([program, "--version"], capture_output=True, text=True).stdout)
    return found.group() if found else "latest"


@contextlib.contextmanager
def awake():
    """Keep the computer from sleeping during the run. The screen can still turn off."""
    helper = None
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # Continuous, system required.
    elif sys.platform == "darwin":
        helper = subprocess.Popen(["caffeinate", "-i"])
    try:
        yield
    finally:
        if os.name == "nt":
            ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        if helper:
            helper.terminate()


def collect(folder, exchange, name, engine):
    """Bring the commits back, and remove the boundary if it has ended."""
    state = engine.running(name)
    if state:
        raise Stop(2, f"The boundary {name} is still running. Its log: {engine.log(name)}")
    out = exchange / "out"
    if state is not None:  # Also if the computer stopped: the files of an ended boundary stay readable.
        engine.take(name, out)
        try:
            engine.remove(name)
        except Stop as stop:
            print(stop)  # The result is safe on the branch: the removal can be tried again with --collect.
    elif not (out.is_dir() and any(out.iterdir())):
        raise Stop(2, "There is no isolated run to collect, or the engine does not run.")
    log = out / "run.log"
    if log.is_file() and log.stat().st_size:
        logs = exchange.parent.parent / "run_units"
        logs.mkdir(exist_ok=True)
        with open(logs / f"{Path(folder).name}.log", "ab") as target:
            target.write(log.read_bytes())
        log.unlink()
    elif log.is_file():
        log.unlink()
    patch = out / "uncommitted.patch"
    if patch.is_file() and patch.stat().st_size:
        print(f"The run left uncommitted changes. They are only in {patch.as_posix()}")
    elif patch.is_file():
        patch.unlink()
    bundle = out / "result.bundle"
    if bundle.is_file():
        file = exchange / "branch"
        if not file.is_file():
            raise Stop(2, f"The exchange folder {exchange.as_posix()} has no file branch: the commits cannot come back.")
        branch = file.read_text(encoding="utf-8")
        result = f"refs/isolated/{exchange.name}"
        heads = {ref: commit for commit, ref in (line.split() for line in git("bundle", "list-heads", str(bundle)).splitlines())}
        own = heads.get(f"refs/heads/{branch}")
        if heads.get("HEAD", own) != own:
            git("fetch", "-q", str(bundle), f"+HEAD:{result}-other")
            print(f"A session left the branch {branch}. Its commits are in {result}-other.")
        if own is None:
            bundle.unlink()
        else:
            git("fetch", "-q", str(bundle), f"+refs/heads/{branch}:{result}")
            count = git("rev-list", "--count", f"refs/heads/{branch}..{result}")
            try:
                if git("branch", "--show-current") == branch:
                    # Without hooks: a hook inside the project can come from the boundary.
                    git("-c", "core.hooksPath=/dev/null", "-c", "advice.diverging=false", "merge", "-q", "--ff-only", result)
                else:
                    git("fetch", "-q", ".", f"{result}:refs/heads/{branch}")
                print(f"{count} new commit(s) are on the branch {branch}.")
                bundle.unlink()
            except Stop as stop:
                advice = f"The new commits are in {result}. Merge them, then use --collect again."
                raise Stop(2, f"The branch {branch} moved, or it has local changes. {advice} {stop}") from None
    else:
        print("The run made no commit.")
    # A save or a copy that was interrupted leaves the rest: it must not block the next start.
    for rest in out.iterdir():
        if rest.name == patch.name:
            continue
        if rest.is_dir():
            shutil.rmtree(rest, ignore_errors=True)
        else:
            rest.unlink()


def run(options, arguments):
    folder = options.folder.replace("\\", "/").rstrip("/")
    exchange, name = names(folder)
    if options.collect:
        file = exchange / "engine"
        engine = select(file.read_text(encoding="utf-8").strip() if file.is_file() else "docker")
        if not (exchange / "name").is_file():
            raise Stop(2, "The run was started by an earlier version of this script. Collect it with that version.")
        collect(folder, exchange, (exchange / "name").read_text(encoding="utf-8").strip(), engine)
        return 0
    if options.version and not re.fullmatch(r"[A-Za-z0-9._+-]+", options.version):
        raise Stop(2, f"The version {options.version} can hold only letters, digits, dots, dashes, underscores and plus signs.")
    engine = select(options.engine)
    prepare(folder)
    branch = git("branch", "--show-current")
    if "--dry-run" not in arguments and not any(os.environ.get(key) for key in LOGIN):
        raise Stop(2, f"No login. Run `claude setup-token` and put the result in the variable {LOGIN[0]}.")
    login = {key: os.environ[key] for key in LOGIN if os.environ.get(key)}
    clean(login)
    not_collected = "An earlier isolated run of this folder is not collected yet. Use --collect first."
    if engine.running(name) is not None or (exchange / "out/result.bundle").exists():
        raise Stop(2, not_collected)
    out = exchange / "out"
    patch = out / "uncommitted.patch"
    if patch.exists():
        raise Stop(2, f"An earlier run left uncommitted changes in {patch.as_posix()}. Move or delete this file first.")
    if out.is_dir() and any(out.iterdir()):  # A collect interrupted after the copy: its log must not be lost.
        raise Stop(2, not_collected)
    shutil.rmtree(exchange, ignore_errors=True)
    for part in ("in", "out"):
        (exchange / part).mkdir(parents=True)
    (exchange / "branch").write_text(branch, encoding="utf-8")
    (exchange / "engine").write_text(options.engine, encoding="utf-8")
    (exchange / "name").write_text(name, encoding="utf-8")
    git("bundle", "create", "-q", str(exchange / "in/project.bundle"), branch)
    print("Building the image. The first time takes some minutes.", flush=True)
    image = engine.build(options.base or engine.DEFAULT_BASE, options.version or harness_version())
    if "--dry-run" not in arguments:
        arguments = [*arguments, "--wait-at-limit"]
    with awake():
        try:
            code = engine.start(name, image, values(options, branch), [folder, *arguments], stream(exchange / "in/project.bundle", login))
        except BaseException as interrupt:  # Also Ctrl+C: the boundary is stopped and the commits so far are collected.
            for step in (lambda: engine.stop(name), lambda: collect(folder, exchange, name, engine)):
                try:
                    step()
                except Stop as stop:
                    print(f"Stopped. {stop}", file=sys.stderr)
            raise interrupt
        collect(folder, exchange, name, engine)
    return code


def main(arguments=None):
    parser = argparse.ArgumentParser(
        description="Start run_units.py inside a boundary. Unknown options go to run_units.py.", allow_abbrev=False
    )
    parser.add_argument("folder", help="folder of the run, for example docs/runs/reports")
    parser.add_argument("--engine", default="docker", help=f"engine that starts the boundary: {', '.join(ENGINES)}")
    parser.add_argument("--base", help="Debian or Ubuntu image with the tools of the project; the default is the one of the engine")
    parser.add_argument("--prepare", default="", help="command that installs dependencies, before the network closes")
    parser.add_argument("--allow-host", action="append", default=[], help="one more name that the run may reach, port 443")
    parser.add_argument("--version", help="version of Claude Code in the boundary; that of this computer if missing")
    parser.add_argument("--collect", action="store_true", help="bring back the commits of a run whose window was closed")
    options, rest = parser.parse_known_args(arguments)
    if not options.collect and not any(part.split("=")[0] == "--check" for part in rest):
        parser.error("--check is missing")
    try:
        return run(options, rest)
    except Stop as stop:
        print(f"Stopped. {stop}", file=sys.stderr)
        return stop.code


def on_signals():
    """A closed terminal, Ctrl+C or Ctrl+Break must reach the handler, so that the boundary is stopped and the commits are collected."""
    for name in ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop_with_children)


if __name__ == "__main__":
    on_signals()
    sys.exit(main())
