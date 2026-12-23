"""Start run_units.py inside a container, so that a run can work while nobody watches.

The container gets a copy of the branch as a Git bundle, never the folder of the project,
your home folder or your Git login. Its network reaches only the model and the names that you
allow. At the end, the new commits come back to the branch, if it did not move.

Usage, from the root of the project:
  python run_isolated.py docs/runs/NAME --check "COMMAND" [options of run_units.py]
      [--base IMAGE] [--prepare "COMMAND"] [--allow-host NAME]...
  python run_isolated.py docs/runs/NAME --collect

It needs Docker, and a login in the variable CLAUDE_CODE_OAUTH_TOKEN (from `claude setup-token`)
or ANTHROPIC_API_KEY. COMMAND runs in Linux. Begin with --dry-run: it needs no login.

Exit code: that of run_units.py, or 2 if the container cannot start.
"""

import argparse
import contextlib
import ctypes
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from run_units import Stop, git, prepare

HERE = Path(__file__).resolve().parent
# In the skill, the scripts are inside the plugin. In the repository, they are beside it.
PLUGIN = next((path for path in (HERE.parent, HERE.parent / "skills/plan-run") if (path / "hooks").is_dir()), HERE.parent)
LOGIN = ("CLAUDE_CODE_OAUTH_TOKEN", "ANTHROPIC_API_KEY")
HOSTS = ("api.anthropic.com", "platform.claude.com")
# Root needs these to close the network and to change to the user "agent", who has none of them.
CAPABILITIES = ("NET_ADMIN", "SETUID", "SETGID", "SETPCAP", "DAC_OVERRIDE", "KILL")


def docker(*arguments, **options):
    program = shutil.which("docker")
    if program is None:
        raise Stop(2, "The command docker was not found.")
    return subprocess.run([program, *arguments], encoding="utf-8", errors="replace", **options)


def names(folder):
    """Return the exchange folder and the name of the container of this run."""
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    run = re.sub(r"[^\w.-]", "-", Path(folder).name)
    project = re.sub(r"[^\w.-]", "-", common.parent.name)
    place = hashlib.sha256(os.path.normcase(common).encode()).hexdigest()[:8]  # Two clones can have the same name.
    return common / "run_isolated" / run, f"plan-run-{project}-{place}-{run}"


def harness_version():
    program = shutil.which("claude")
    found = program and re.search(r"\d+\.\d+\.\d+", subprocess.run([program, "--version"], capture_output=True, text=True).stdout)
    return found.group() if found else "latest"


def build_image(base, version):
    """Build from a clean copy: a Windows checkout can have line endings that Linux refuses."""
    with tempfile.TemporaryDirectory() as context:
        for source in (HERE / "container/Dockerfile", HERE / "container/entrypoint.sh", HERE / "run_units.py"):
            (Path(context) / source.name).write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
        for part in (".claude-plugin", "hooks"):
            shutil.copytree(PLUGIN / part, Path(context) / "plugin" / part)
        arguments = ["--build-arg", f"BASE={base}", "--build-arg", f"CLAUDE_VERSION={version}"]
        built = docker("build", "-q", "-t", "plan-run-isolated", *arguments, context, stdout=subprocess.PIPE)
    if built.returncode:
        raise Stop(2, "The image cannot be built. Is Docker running, and is the base Debian or Ubuntu?")
    return built.stdout.strip()


def container_command(name, exchange, image, branch, options, arguments):
    command = ["run", "--name", name, "--cap-drop", "ALL"]
    for capability in CAPABILITIES:
        command += ["--cap-add", capability]
    command += ["--security-opt", "no-new-privileges", "--pids-limit", "4096", "--init"]
    command += ["-v", f"{exchange / 'in'}:/in:ro"]
    values = {
        "BRANCH": branch,
        "ALLOW": " ".join((*HOSTS, *options.allow_host)),
        "PREPARE": options.prepare,
        "DISABLE_AUTOUPDATER": "1",
        "DISABLE_TELEMETRY": "1",
        "DISABLE_ERROR_REPORTING": "1",
    }
    for part in ("name", "email"):
        for role in ("AUTHOR", "COMMITTER"):
            values[f"GIT_{role}_{part.upper()}"] = git("config", f"user.{part}")
    for key, value in values.items():
        command += ["-e", f"{key}={value}"]
    for key in LOGIN:  # Only the name: the value must not appear in a list of processes.
        if os.environ.get(key):
            command += ["-e", key]
    return [*command, image, *arguments]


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


def collect(folder, exchange, name):
    """Bring the commits back, and remove the container if it has ended."""
    state = docker("inspect", "-f", "{{.State.Running}}", name, capture_output=True).stdout.strip()
    if state == "true":
        raise Stop(2, f"The container {name} is still running. Its log: docker logs {name}")
    out = exchange / "out"
    if state:  # Also if the computer stopped: the files of an ended container stay readable.
        if docker("cp", f"{name}:/out/.", str(out), capture_output=True).returncode:
            raise Stop(2, f"The results cannot be copied. The container {name} is kept: use --collect again.")
        docker("rm", name, capture_output=True)
    elif not any(out.glob("*")):
        raise Stop(2, "There is no isolated run to collect, or Docker is not running.")
    log = out / "run.log"
    if log.is_file() and log.stat().st_size:
        logs = exchange.parent.parent / "run_units"
        logs.mkdir(exist_ok=True)
        with open(logs / f"{Path(folder).name}.log", "ab") as target:
            target.write(log.read_bytes())
        log.unlink()
    patch = out / "uncommitted.patch"
    if patch.is_file() and patch.stat().st_size:
        print(f"The run left uncommitted changes. They are only in {patch.as_posix()}")
    elif patch.is_file():
        patch.unlink()
    bundle = out / "result.bundle"
    if bundle.is_file():
        branch = (exchange / "branch").read_text(encoding="utf-8")
        result = f"refs/isolated/{exchange.name}"
        heads = {ref: commit for commit, ref in (line.split() for line in git("bundle", "list-heads", str(bundle)).splitlines())}
        own = heads.get(f"refs/heads/{branch}")
        if heads.get("HEAD", own) != own:
            git("fetch", "-q", str(bundle), f"+HEAD:{result}-other")
            print(f"A session left the branch {branch}. Its commits are in {result}-other.")
        if own is None:
            bundle.unlink()
            return
        git("fetch", "-q", str(bundle), f"+refs/heads/{branch}:{result}")
        count = git("rev-list", "--count", f"refs/heads/{branch}..{result}")
        try:
            if git("branch", "--show-current") == branch:
                # Without hooks: a hook inside the project can come from the container.
                git("-c", "core.hooksPath=/dev/null", "-c", "advice.diverging=false", "merge", "-q", "--ff-only", result)
            else:
                git("fetch", "-q", ".", f"{result}:refs/heads/{branch}")
            print(f"{count} new commit(s) are on the branch {branch}.")
            bundle.unlink()
        except Stop:
            advice = f"The new commits are in {result}. Merge them, then use --collect again."
            raise Stop(2, f"The branch {branch} moved, or it has local changes. {advice}") from None
    else:
        print("The run made no commit.")


def run(options, arguments):
    folder = options.folder.replace("\\", "/").rstrip("/")
    exchange, name = names(folder)
    if options.collect:
        collect(folder, exchange, name)
        return 0
    prepare(folder)
    branch = git("branch", "--show-current")
    if "--dry-run" not in arguments and not any(os.environ.get(key) for key in LOGIN):
        raise Stop(2, f"No login. Run `claude setup-token` and put the result in the variable {LOGIN[0]}.")
    if docker("inspect", name, capture_output=True).returncode == 0 or (exchange / "out/result.bundle").exists():
        raise Stop(2, "An earlier isolated run of this folder is not collected yet. Use --collect first.")
    patch = exchange / "out/uncommitted.patch"
    if patch.exists():
        raise Stop(2, f"An earlier run left uncommitted changes in {patch.as_posix()}. Move or delete this file first.")
    shutil.rmtree(exchange, ignore_errors=True)
    for part in ("in", "out"):
        (exchange / part).mkdir(parents=True)
    (exchange / "branch").write_text(branch, encoding="utf-8")
    git("bundle", "create", "-q", str(exchange / "in/project.bundle"), branch)
    print("Building the image. The first time takes some minutes.", flush=True)
    image = build_image(options.base, options.version or harness_version())
    if "--dry-run" not in arguments:
        arguments = [*arguments, "--wait-at-limit"]
    command = container_command(name, exchange, image, branch, options, [folder, *arguments])
    with awake():
        try:
            code = docker(*command, stdin=subprocess.DEVNULL).returncode
        except BaseException:  # Ctrl+C: the commits so far are saved in the exchange folder.
            docker("stop", "-t", "30", name, capture_output=True)
            collect(folder, exchange, name)
            raise
    collect(folder, exchange, name)
    return 2 if code >= 125 else code


def main(arguments=None):
    parser = argparse.ArgumentParser(
        description="Start run_units.py inside a container. Unknown options go to run_units.py.", allow_abbrev=False
    )
    parser.add_argument("folder", help="folder of the run, for example docs/runs/reports")
    parser.add_argument("--base", default="node:22-bookworm", help="Debian or Ubuntu image with the tools of the project")
    parser.add_argument("--prepare", default="", help="command that installs dependencies, before the network closes")
    parser.add_argument("--allow-host", action="append", default=[], help="one more name that the run may reach, port 443")
    parser.add_argument("--version", help="version of Claude Code in the container; that of this computer if missing")
    parser.add_argument("--collect", action="store_true", help="bring back the commits of a run whose window was closed")
    options, rest = parser.parse_known_args(arguments)
    if not options.collect and not any(part.split("=")[0] == "--check" for part in rest):
        parser.error("--check is missing")
    try:
        return run(options, rest)
    except Stop as stop:
        print(f"Stopped. {stop}", file=sys.stderr)
        return stop.code


if __name__ == "__main__":
    sys.exit(main())
