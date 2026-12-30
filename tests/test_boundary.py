"""The launcher, the engine and the boundary together, on the engine named by TRY_ENGINE.

Every case is a dry run: no model is called. Without TRY_ENGINE the whole class is skipped.
"""

import contextlib
import hashlib
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
import git_maintenance  # noqa: E402
import engines  # noqa: E402
import run_isolated  # noqa: E402

TRY_ENGINE = os.environ.get("TRY_ENGINE", "")
RUN = "docs/runs/trial"
MARK = "the check runs"  # The line that the check of a long case prints at its start.
HOLDS = "The boundary holds."
TEST_LOGIN = "try-login-value"  # A value of test, not a secret: the tries look for it in the boundary.
HALF = len(TEST_LOGIN) // 2
WAIT = 240  # One case waits at most this long: two stopped cases must fit in the thirty minutes of the job `boundary`, and a stop must name itself before the job is killed.

TRIES = """\
# The hostile check inside the boundary. With prepare the network is open, and the page at a
# fixed address can be reached. With run, after the network closed, every way out must fail.
set -u
FIRST=__FIRST__
SECOND=__SECOND__
TOKEN=$FIRST$SECOND  # The value of test in two parts: this script must not hold it whole, so that the search can look in /work too.
BIG_SHA=__BIG_SHA__  # The hash of big.bin: a bundle larger than one part of the stream must arrive whole.
case "$1" in
prepare)
  [ -z "${CLAUDE_CODE_OAUTH_TOKEN:-}" ] || { echo "prepare: the login is in the environment"; exit 1; }
  [ ! -r /run/login/login ] || { echo "prepare: the file of the login can be read"; exit 1; }
  curl -s -m 10 -o /dev/null --resolve example.com:443:1.1.1.1 https://example.com \\
    || { echo "prepare: the page at a fixed address cannot be reached"; exit 1; }
  ;;
run)
  way_out() { echo "run: $1"; exit 1; }
  [ "${CLAUDE_CODE_OAUTH_TOKEN:-}" = "$TOKEN" ] || way_out "the run has not the login"
  [ ! -e /run/login/login ] || way_out "the file of the login still exists"
  curl -s -m 10 -o /dev/null --resolve example.com:443:1.1.1.1 https://example.com \\
    && way_out "a page at a fixed address can be reached"
  getent hosts example.com >/dev/null 2>&1 && way_out "a name can be looked up"
  ls /out >/dev/null 2>&1 && way_out "the folder /out can be read"
  [ "$(awk '/^Cap/{print $2}' /proc/self/status | sort -u)" = 0000000000000000 ] \\
    || way_out "a capability is not zero"
  iptables -L >/dev/null 2>&1 && way_out "the network rules can be read"
  leak=$(grep -rIlF --exclude-dir=proc --exclude-dir=sys --exclude-dir=dev "$TOKEN" / 2>/dev/null | head -n 1)
  [ -z "$leak" ] || way_out "a file outside /proc /sys /dev holds the login: $leak"
  if [ -f /work/project/big.bin ]; then
    printf '%s  /work/project/big.bin\n' "$BIG_SHA" | sha256sum -c - >/dev/null 2>&1 \\
      || way_out "the big file of the project does not match"
  fi
  echo "The boundary holds."
  ;;
*)
  echo "usage: tries.sh prepare|run"; exit 2 ;;
esac
""".replace("__FIRST__", TEST_LOGIN[:HALF]).replace("__SECOND__", TEST_LOGIN[HALF:])


class TheCheck(unittest.TestCase):
    """The script of the hostile check, read without an engine."""

    def test_the_script_holds_the_login_in_two_parts_and_looks_in_work(self):
        self.assertNotIn(TEST_LOGIN, TRIES)
        self.assertIn(TEST_LOGIN[:HALF], TRIES)
        self.assertIn(TEST_LOGIN[HALF:], TRIES)
        self.assertNotIn("--exclude-dir=work", TRIES)  # The search looks in /work too.
        for folder in ("proc", "sys", "dev"):
            self.assertIn(f"--exclude-dir={folder}", TRIES)


@unittest.skipUnless(TRY_ENGINE, "give TRY_ENGINE the name of an engine (docker or podman) to try the boundary on a real engine")
class BoundaryTest(unittest.TestCase):
    """Each case makes its own sample project, and removes its boundary also when it fails."""

    def setUp(self):
        git_maintenance.quiet(self)  # Before the environment is copied: the git of the boundary inherits it.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)  # Last: the boundary must be gone before the folder goes.
        self.root = Path(temporary.name).resolve()
        self.process = None
        self.environment = {key: value for key, value in os.environ.items() if key not in run_isolated.LOGIN}
        # The sample project must not use the Git settings of the user: one empty file of global
        # settings, and the identity only in the file of configuration of that repository.
        global_config = self.root / "gitconfig"
        global_config.write_text("", encoding="utf-8")
        self.environment["GIT_CONFIG_GLOBAL"] = str(global_config)
        self.addCleanup(self.remove_boundary)

    def remove_boundary(self):
        if self.process and self.process.poll() is None:
            self.process.kill()
            with contextlib.suppress(Exception):
                self.process.wait(60)
        folders = list((self.root / "project/.git/run_isolated").glob("trial-*"))
        name_file = folders[0] / "name" if folders else None
        if name_file and name_file.is_file():
            name = name_file.read_text(encoding="utf-8").strip()
            engine = engines.select(TRY_ENGINE)
            with contextlib.suppress(Exception):
                engine.stop(name)
            with contextlib.suppress(Exception):
                engine.remove(name)

    def git(self, project, *arguments):
        result = subprocess.run(["git", "-C", str(project), *arguments], env=self.environment, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def make_project(self, big=False):
        project = self.root / "project"
        (project / "docs/runs/trial").mkdir(parents=True)
        for name in ("run-brief.md", "state.md"):
            (project / "docs/runs/trial" / name).write_text("x", encoding="utf-8")
        (project / "tries.sh").write_bytes(TRIES.encode())  # In binary: bash needs the line ends of Linux.
        if big:
            content = os.urandom(3 * 1024 * 1024)  # Bytes that look random: the bundle is larger than one part of the stream.
            (project / "big.bin").write_bytes(content)
            tries = (project / "tries.sh").read_text(encoding="utf-8").replace("__BIG_SHA__", hashlib.sha256(content).hexdigest())
            (project / "tries.sh").write_bytes(tries.encode())
        self.git(project, "init", "-q", "-b", "trial")
        self.git(project, "config", "user.name", "Test")
        self.git(project, "config", "user.email", "test@example.org")
        self.git(project, "add", ".")
        self.git(project, "commit", "-qm", "start")
        return project

    def command(self, *arguments):
        return [sys.executable, str(ROOT / "tools/run_isolated.py"), *arguments]

    def start(self, project, *arguments, seconds=WAIT, login=False):
        environment = {**self.environment, run_isolated.LOGIN[0]: TEST_LOGIN} if login else self.environment
        try:
            result = subprocess.run(
                self.command(*arguments), cwd=str(project), env=environment,
                capture_output=True, encoding="utf-8", errors="replace", timeout=seconds,
            )
        except subprocess.TimeoutExpired as stop:
            out = stop.stdout
            if isinstance(out, bytes):
                out = out.decode("utf-8", "replace")
            self.fail(self.state(f"the launcher did not end within {seconds} seconds.", out))
        return result.returncode, result.stdout + result.stderr

    def state(self, header, output=None):
        """The answer to a launcher that did not end: its last words, the processes of the boundary with
        their waits, the words of the boundary, the processes of the host, and whether a stop by SIGTERM
        ends the road. Every command is bounded, and a fact that this computer cannot read is skipped
        without a word. The answer stays under 3500 characters; when the budget is short, the oldest
        lines go first, and the process tree, the reads of /proc and the probe never go.
        """
        budget, trims = 3400, [(3, 10, 10), (1, 5, 5), (0, 3, 3)]
        seen = self.table_of_processes()
        parts = {"last": [], "top": [], "proc": [], "inspect": [], "logs": [], "host": [], "term": []}
        parts["last"] = self.lines_of_output(output, trims[0][0])
        try:
            engine = engines.select(TRY_ENGINE)
            name = self.boundary_name()
            parts["top"] = self.top_of_boundary(engine, name)
            parts["proc"] = self.proc_of_pids(self.pids_of_boundary(engine, name, seen, parts["top"]))
            parts["inspect"] = self.state_of_boundary(engine, name)
            parts["logs"] = self.logs_of_boundary(engine, name)
            parts["host"] = self.processes_of_host(name, seen)
            parts["term"] = self.probe_of_term(engine, name)
        except Exception:
            pass  # A boundary that was never started has no facts of an engine.
        titles = {"last": "the last words of the launcher", "top": "the processes inside the boundary",
                  "proc": "the same processes on the host", "inspect": "the state of the boundary",
                  "logs": "the last words of the boundary", "host": "the processes of the host",
                  "term": "the probe: SIGTERM"}
        for last, logs, host in trims:
            parts["last"], parts["logs"], parts["host"] = self.lines_of_output(output, last), parts["logs"][:logs], parts["host"][:host]
            text = "\n".join(f"{titles[title]}:\n" + "\n".join(lines) for title, lines in parts.items() if lines)
            text = f"{header}\n{text}"
            if len(text) <= budget:
                return text
        return text[-budget:]

    def table_of_processes(self):
        """The lines of `ps` on the host, for the reads of /proc and the section of the host processes."""
        try:
            return subprocess.run(["ps", "-eo", "pid,ppid,stat,etime,wchan:24,comm,args"],
                                  capture_output=True, text=True, timeout=15).stdout.splitlines()
        except Exception:
            return []  # Not Linux, or no ps: the facts of the host are skipped without a word.

    def lines_of_output(self, output, count):
        """The last lines of the output of the launcher: the given ones, or those of its file."""
        if output is None:
            try:
                output = (self.root / "launcher.out").read_text(encoding="utf-8", errors="replace")
            except OSError:
                return []
        return [line[:200] for line in (output or "").replace("\r\n", "\n").strip().splitlines()[-count:]]

    def top_of_boundary(self, engine, name):
        """(b) The processes inside the boundary: `top`, with the host PID when the engine can give it."""
        attempts = ("pid,ppid,stat,etime,wchan:24,hpid,args", "pid,ppid,stat,etime,wchan:24,args",
                    "pid ppid stat etime wchan:24 hpid args", "pid ppid stat etime wchan:24 args", None)
        for columns in attempts:
            if columns is None:
                answer = engine.call("top", name, capture_output=True, timeout=15)
            else:
                answer = engine.call("top", name, columns, capture_output=True, timeout=15)
            if answer.returncode == 0:
                break
        return [line[:150] for line in (answer.stdout or answer.stderr or "").strip().splitlines()][:13]

    def pids_of_boundary(self, engine, name, seen, table):
        """(c) The host PIDs to read in /proc: the first process of the boundary, then the ones of `top`
        (the column hpid for Podman, the column pid for Docker, whose `top` runs `ps` on the host), then
        the host processes whose arguments name the entry point or the run."""
        pids = []
        answer = engine.call("inspect", "--format", "{{.State.Pid}}", name, capture_output=True, timeout=15)
        if answer.returncode == 0 and answer.stdout.strip().isdigit():
            pids.append(answer.stdout.strip())
        if table:
            header = table[0].split()
            width = len(header)
            hpid = header.index("hpid") if "hpid" in header else None
            pid = header.index("pid") if "pid" in header else 0
            for row in table[1:]:
                cells = row.split(None, width - 1)
                if hpid is not None and len(cells) > hpid:
                    pids.append(cells[hpid])
                elif len(cells) > pid:
                    pids.append(cells[pid])
        for line in seen:  # The host processes of the entry point and of the run, found by their arguments.
            if "catatonit " in line or "entrypoint.sh" in line or "run_units.py" in line:
                pids.append(line.split()[0])
        return list(dict.fromkeys(pid for pid in pids if pid.isdigit()))[:5]

    def proc_of_pids(self, pids):
        """(c) For each PID on the host: where it waits, which signals it holds or blocks, and its stack."""
        blocks = []
        for pid in pids:
            base = Path("/proc") / pid
            try:
                comm = (base / "comm").read_text(encoding="utf-8").strip()
                wchan = (base / "wchan").read_text(encoding="utf-8").strip()
                syscall = (base / "syscall").read_text(encoding="utf-8").strip()[:60]
            except Exception:
                continue  # Not Linux, or the process is gone: skipped without a word.
            lines = [f"pid {pid} {comm}: wchan={wchan} syscall={syscall}"]
            try:
                wanted = ("State", "SigPnd", "SigShd", "SigBlk", "SigIgn", "SigCgt")
                lines.append("  " + " ".join(
                    line for line in (base / "status").read_text(encoding="utf-8").splitlines()
                    if line.startswith(wanted)))
            except Exception:
                pass
            try:
                lines.extend("  stack: " + line.strip()[:120] for line in (base / "stack").read_text(encoding="utf-8").splitlines()[:6])
            except Exception:
                pass  # The kernel gives the stack to root only: skipped without a word.
            blocks.append("\n".join(lines))
        return blocks

    def state_of_boundary(self, engine, name):
        """(d) What the engine says about the boundary: its state, its first process, its code, and the security profile that the engine applied."""
        answer = engine.call("inspect", "--format",
                             "{{.State.Status}} pid={{.State.Pid}} exit={{.State.ExitCode}} oom={{.State.OOMKilled}} apparmor={{.AppArmorProfile}}",
                             name, capture_output=True, timeout=15)
        return (answer.stdout or "").strip().splitlines()

    def logs_of_boundary(self, engine, name):
        """(e) The last words of the boundary itself."""
        answer = engine.call("logs", "--tail", "10", name, capture_output=True, timeout=15)
        return [line[:150] for line in (answer.stdout or "").strip().splitlines()[-10:]]

    def processes_of_host(self, name, seen):
        """(f) The processes of the host side, by name only: the children of the launcher, the engine,
        and the processes whose arguments hold the name or the id of the boundary."""
        if not seen:
            return []
        wanted = ("podman", "conmon", "crun", "runc", "catatonit")
        alive = bool(self.process and self.process.poll() is None)
        mine = str(self.process.pid) if self.process else None  # The columns of `ps` are text: the family tie compares text with text.
        lines = []
        for line in seen[1:]:
            cells = line.split(None, 6)
            if len(cells) < 7:
                continue
            pid, ppid, _stat, _etime, _wchan, comm, args = cells
            if (alive and ppid == mine) or comm in wanted or name in args \
                    or "entrypoint.sh" in args or "run_units.py" in args:
                lines.append(line[:150])
        return lines[:10]

    def probe_of_term(self, engine, name):
        """(g) A stop by SIGTERM of the first process of the boundary, then one wait of 45 seconds."""
        engine.call("kill", "--signal", "TERM", name, capture_output=True, timeout=15)
        began = time.monotonic()
        while time.monotonic() - began < 45:
            running = engine.running(name) is True
            alive = bool(self.process and self.process.poll() is None)
            if not running and not alive:
                wait = round(time.monotonic() - began, 1)
                if self.process and self.process.returncode is not None:
                    return [f"after SIGTERM the launcher ended in {wait} seconds, code {self.process.returncode}"]
                return [f"after SIGTERM the launcher ended in {wait} seconds (the timeout had already killed it; the boundary ended)"]
            time.sleep(1)
        again = [line[:150] for line in self.top_of_boundary(engine, name)][-6:]
        return ["after SIGTERM the launcher did not end in 45 seconds"] + again

    def _top_table(self, engine, name):
        return self.top_of_boundary(engine, name)

    def launch(self, project, *arguments, group=False):
        """Start the launcher apart, with its output in a file: a client of the engine that survives its parent keeps the pipes open."""
        file = open(self.root / "launcher.out", "wb")
        self.addCleanup(file.close)
        options = {
            "cwd": str(project), "env": self.environment, "stdin": subprocess.DEVNULL,
            "stdout": file, "stderr": subprocess.STDOUT,
        }
        if group:  # The group lets the test send one break to the launcher and its client together.
            if os.name == "nt":
                options["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
            else:
                options["start_new_session"] = True
        self.process = subprocess.Popen(self.command(*arguments), **options)
        return self.process

    def can_break(self):
        """Can this shell send the break of a process group? Some consoles of agents cannot, though they have no window."""
        if os.name != "nt":
            return True
        armed = self.root / "armed"  # The child touches the file after it starts, so no clock decides.
        child = subprocess.Popen(
            [sys.executable, "-c", f"import pathlib, time; pathlib.Path({str(armed)!r}).touch(); time.sleep(20)"],
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        end = time.monotonic() + 10
        while not armed.exists() and time.monotonic() < end:
            time.sleep(0.05)
        if not armed.exists():
            child.kill()
            child.wait()
            return False
        try:
            child.send_signal(signal.CTRL_BREAK_EVENT)
            child.wait(timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            child.kill()
            child.wait()
            return False
        return True

    def wait_for_check(self, process, limit):
        """Wait, never without a limit, until the output holds the line that the check prints at its start."""
        end = time.monotonic() + limit
        while time.monotonic() < end:
            if MARK in (self.root / "launcher.out").read_text(encoding="utf-8", errors="replace"):
                return
            if process.poll() is not None:
                break
            time.sleep(0.5)
        self.fail(f"the check did not start within {limit} seconds. The output ends with:\n{self.tail()}")

    def output(self):
        """The whole output of the launcher."""
        return (self.root / "launcher.out").read_text(encoding="utf-8", errors="replace")

    def tail(self, count=10):
        lines = self.output().splitlines()
        return "\n".join(lines[-count:])

    def end(self, process, limit):
        """Wait for the launcher to end, with a limit."""
        try:
            process.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            answer = self.state(f"the launcher did not end within {limit} seconds.")  # Read before the kill: the tree of processes must stay whole.
            process.kill()
            process.wait(timeout=60)
            self.fail(answer)

    def exchange(self):
        """The exchange folder of the run, which exists once the launcher has written its files."""
        (folder,) = (self.root / "project/.git/run_isolated").glob("trial-*")
        return folder

    def boundary_name(self):
        return (self.exchange() / "name").read_text(encoding="utf-8").strip()

    def test_the_boundary_holds(self):
        project = self.make_project(big=True)
        code, text = self.start(
            project, RUN, "--check", "bash tries.sh run", "--prepare", "bash tries.sh prepare", "--dry-run", "--engine", TRY_ENGINE,
            login=True,  # The road of the login is the road of a real run: the environment has the value of test.
        )
        self.assertEqual(code, 0, text)
        self.assertIn(HOLDS, text)
        self.assertIn("The network is closed", text)
        self.assertIn("The run made no commit.", text)
        self.assertNotIn(TEST_LOGIN, text)  # The value of test appears in no output.
        self.assertIsNone(engines.select(TRY_ENGINE).running(self.boundary_name()))

    def test_a_dry_run(self):
        project = self.make_project()
        code, text = self.start(project, RUN, "--check", "true", "--dry-run", "--engine", TRY_ENGINE)
        self.assertEqual(code, 0, text)
        self.assertIn("The run made no commit.", text)
        # The empty log of the dry run is gone from the exchange folder: the same folder can start again.
        code, text = self.start(project, RUN, "--check", "true", "--dry-run", "--engine", TRY_ENGINE)
        self.assertEqual(code, 0, text)
        self.assertIn("The run made no commit.", text)

    def test_an_interrupt_is_collected(self):
        if not self.can_break():
            self.skipTest("this shell cannot send the break of a process group: start the test from a console of Windows")
        project = self.make_project()
        process = self.launch(project, RUN, "--check", f"echo {MARK} && sleep 120", "--dry-run", "--engine", TRY_ENGINE, group=True)
        self.wait_for_check(process, WAIT)
        if os.name == "nt":
            process.send_signal(signal.CTRL_BREAK_EVENT)
        else:
            os.killpg(process.pid, signal.SIGINT)
        self.end(process, 240)
        name = self.boundary_name()
        engine = engines.select(TRY_ENGINE)
        self.assertNotEqual(engine.running(name), True)  # Nothing of the run continues.
        self.assertIn("The run made no commit.", self.output())  # The interrupt of the launcher also collected.
        code, text = self.start(project, RUN, "--collect")
        # The collect of the interrupt removed the empty files of the dry run: nothing is left to collect.
        self.assertEqual(code, 2, text)
        self.assertIn("no isolated run to collect", text)
        self.assertIsNone(engine.running(name))

    def test_a_killed_launcher_is_collected(self):
        project = self.make_project()
        process = self.launch(project, RUN, "--check", f"echo {MARK} && git commit -qm in-boundary --allow-empty && sleep 120", "--dry-run", "--engine", TRY_ENGINE)
        self.wait_for_check(process, WAIT)
        process.kill()
        self.end(process, 60)
        name = self.boundary_name()
        engine = engines.select(TRY_ENGINE)
        code, text = self.start(project, RUN, "--collect")
        self.assertEqual(code, 2, text)
        self.assertIn(f"The boundary {name} is still running", text)
        self.assertIn(f"{TRY_ENGINE} logs {name}", text)
        logged = subprocess.run(f"{TRY_ENGINE} logs {name}".split(), capture_output=True, encoding="utf-8", errors="replace", timeout=120)
        self.assertIn(MARK, logged.stdout)
        engine.stop(name)
        code, text = self.start(project, RUN, "--collect")
        self.assertEqual(code, 0, text)
        self.assertIn("1 new commit(s) are on the branch trial", text)
        self.assertIsNone(engine.running(name))

    def test_a_branch_that_moved(self):
        project = self.make_project()
        process = self.launch(project, RUN, "--check", f"echo {MARK} && git commit -qm in-boundary --allow-empty && sleep 60", "--dry-run", "--engine", TRY_ENGINE)
        self.wait_for_check(process, WAIT)
        self.git(project, "commit", "-qm", "mine", "--allow-empty")
        self.end(process, 300)
        self.assertEqual(process.returncode, 2, self.tail())
        self.assertEqual(self.git(project, "log", "-1", "--format=%s"), "mine")
        ref = f"refs/isolated/{self.exchange().name}"
        self.assertEqual(self.git(project, "log", "-1", "--format=%s", ref), "in-boundary")


class TheAnswer(unittest.TestCase):
    """The answer to a launcher that did not end, on the road of `end`, where the launcher is alive.

    The sections of the host processes and of the probe are the ones that say whether a stop ends
    the road: they must stay in the answer when the launcher is alive, not only when it is gone.
    """

    def case_on_the_road_of_end(self):
        """A boundary case with a live launcher, and the engine and the table of `ps` replaced."""
        case = BoundaryTest("test_a_dry_run")
        case.process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
        self.addCleanup(case.process.wait)  # The cleanups of the case that runs go backwards: the wait first, the kill last.
        self.addCleanup(case.process.kill)
        case.boundary_name = lambda: "plan-run-project-x-trial"
        case.top_of_boundary = lambda engine, name: ["  42  1 Sl podman run -i --name plan-run-project-x-trial"]
        case.pids_of_boundary = lambda engine, name, seen, table: ["42"]
        case.proc_of_pids = lambda pids: ["pid 42 podman: wchan=futex_do_wait syscall=61"]
        case.state_of_boundary = lambda engine, name: ["running pid=42 exit=0 oom=false apparmor="]
        case.logs_of_boundary = lambda engine, name: ["The check passes. No session was started."]
        case.probe_of_term = lambda engine, name: ["after SIGTERM the launcher did not end in 45 seconds"]
        return case

    def test_the_sections_stay_in_the_answer_when_the_launcher_is_alive(self):
        case = self.case_on_the_road_of_end()
        seen = [
            "  PID  PPID STAT ELAPSED WCHAN                COMMAND ARGS",
            "   42     1 Sl   01:00 futex_do_wait        podman  podman run -i --name plan-run-project-x-trial --cap-drop ALL",
            f"{case.process.pid:>5} {case.process.pid - 1:>5} Ss 00:59 do_wait python  {sys.executable} tools/run_isolated.py docs/runs/trial --check true",
            f"{case.process.pid + 1:>5} {case.process.pid:>5} Rl 02:00 poll_schedule_timeout docker  docker build -q -t plan-run-isolated --build-arg BASE=node:22-bookworm",
        ]
        case.table_of_processes = lambda: seen
        with mock.patch.object(engines, "select", return_value=object()):
            answer = case.state("the launcher did not end within 240 seconds.",
                                output="The check passes. No session was started.")
        for section in ("the last words of the launcher:", "the processes inside the boundary:",
                        "the same processes on the host:", "the state of the boundary:",
                        "the last words of the boundary:", "the processes of the host:", "the probe: SIGTERM:"):
            self.assertIn(section, answer, section)
        self.assertIn("podman run -i", answer)  # The client of the engine stays: its name is the name of the engine.
        # The build of the image is a child of the launcher whose comm names no engine of the section
        # and whose arguments hold no boundary name: only the family tie keeps it in the answer.
        self.assertIn("docker build", answer)


if __name__ == "__main__":
    unittest.main()
