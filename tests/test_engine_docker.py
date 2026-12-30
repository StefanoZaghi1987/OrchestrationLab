import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import engines  # noqa: E402
import engine_docker  # noqa: E402
from run_units import Stop  # noqa: E402

VALUES = {"BRANCH": "run/a", "ALLOW": "api.anthropic.com platform.claude.com", "GIT_AUTHOR_NAME": "Test"}
ARGUMENTS = ("docs/runs/a", "--check", "true")
STREAM = (b"CLAUDE_CODE_OAUTH_TOKEN=secret\n", b"\n", b"bundle")
INSPECT = ("inspect", "-f", "{{.State.Running}}", "name")


class Recorder:
    """Replaces DockerCommands.call: it records every call and answers what the test gives."""

    def __init__(self, answer):
        self.calls, self.answer = [], answer

    def __call__(self, *arguments, **options):
        self.calls.append((arguments, options))
        code, output = self.answer[arguments[0]]
        return subprocess.CompletedProcess(arguments, code, output, "")


class Process:
    """Replaces subprocess.Popen: it records what start writes to the standard input."""

    def __init__(self, code=0, broken=False):
        self.written, self.code, self.broken, self.killed, self.closed, self.waited = b"", code, broken, False, False, 0

    @property
    def stdin(self):
        return self

    def write(self, part):
        if self.broken:
            raise OSError("the boundary ended before it read everything")
        self.written += part

    def close(self):
        self.closed = True

    def wait(self):
        self.waited += 1
        return self.code

    def kill(self):
        self.killed = True


class DockerCommandsTest(unittest.TestCase):
    def replaces(self, answer):
        recorder = Recorder(answer)
        return recorder, mock.patch.object(engine_docker.DockerCommands, "call", recorder)

    def engine(self):
        return engine_docker.DockerCommands("docker")

    def start(self, process, stream=STREAM):
        """Run start with a replaced Popen and a replaced look-up of the program. Return the code and what Popen got."""
        seen = {}

        def popen(arguments, **options):
            seen["arguments"], seen["options"] = arguments, options
            return process

        with mock.patch.object(engines.shutil, "which", lambda program: "program"):
            with mock.patch.object(engine_docker.subprocess, "Popen", popen):
                code = self.engine().start("plan-run-p-1234-a", "image", VALUES, ARGUMENTS, stream)
        return code, seen

    def test_a_missing_program_stops_the_start(self):
        with mock.patch.object(engines.shutil, "which", lambda program: None), self.assertRaises(Stop) as raised:
            self.engine().start("name", "image", VALUES, ARGUMENTS, STREAM)
        expected = f"The command docker was not found. The engines are: {', '.join(engines.ENGINES)}."
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, expected))

    def test_stop_ignores_a_command_that_fails(self):
        recorder, patching = self.replaces({"inspect": (0, "true\n"), "stop": (1, "")})
        with patching:
            self.assertIsNone(self.engine().stop("name"))
        self.assertEqual([arguments[0] for arguments, _ in recorder.calls], ["inspect", "stop"])

    def test_build_makes_the_context_and_returns_the_image(self):
        seen = {}

        def build(_engine, *arguments, **options):
            context = Path(arguments[-1])
            seen["arguments"], seen["options"] = arguments, options
            seen.update({path.relative_to(context).as_posix(): path.read_bytes() for path in context.rglob("*") if path.is_file()})
            return subprocess.CompletedProcess(arguments, 0, "sha256:image", "")

        with mock.patch.object(engine_docker.DockerCommands, "call", build):
            image = self.engine().build("node:22-bookworm", "1.2.3")
        self.assertEqual(image, "sha256:image")
        self.assertEqual(seen["options"], {"stdout": subprocess.PIPE})
        self.assertEqual(
            seen["arguments"][:-1],
            ("build", "-q", "-t", "plan-run-isolated", "--build-arg", "BASE=node:22-bookworm", "--build-arg", "CLAUDE_VERSION=1.2.3"),
        )
        for name in ("Dockerfile", "entrypoint.sh", "run_units.py"):
            self.assertIn(name, seen)
            self.assertNotIn(b"\r", seen[name])
        self.assertTrue([name for name in seen if name.startswith("plugin/.claude-plugin/")])
        self.assertTrue([name for name in seen if name.startswith("plugin/hooks/")])

    def test_build_that_fails_stops(self):
        message = "The image cannot be built. Is docker running, and is the base Debian or Ubuntu?"
        for code, output in ((1, "sha256:image"), (0, ""), (0, "\n")):
            _, patching = self.replaces({"build": (code, output)})
            with patching, self.assertRaises(Stop) as raised:
                self.engine().build("node:22-bookworm", "1.2.3")
            self.assertEqual((raised.exception.code, str(raised.exception)), (2, message), (code, output))

    def test_start_runs_the_boundary_with_the_command_of_the_family(self):
        code, seen = self.start(Process())
        self.assertEqual(code, 0)
        self.assertEqual(seen["options"], {"stdin": subprocess.PIPE})
        self.assertEqual(
            seen["arguments"],
            [
                "program", "run", "-i", "--name", "plan-run-p-1234-a", "--cap-drop", "ALL",
                "--cap-add", "NET_ADMIN", "--cap-add", "SETUID", "--cap-add", "SETGID",
                "--cap-add", "SETPCAP", "--cap-add", "DAC_OVERRIDE", "--cap-add", "KILL",
                "--security-opt", "no-new-privileges", "--pids-limit", "4096", "--init",
                "--tmpfs", "/run/login:rw,noexec,nosuid,size=1m,mode=700",
                "-e", "BRANCH=run/a",
                "-e", "ALLOW=api.anthropic.com platform.claude.com",
                "-e", "GIT_AUTHOR_NAME=Test",
                "image", *ARGUMENTS,
            ],
        )

    def test_start_sends_the_stream_in_order_and_closes_the_input(self):
        process = Process()
        code, _ = self.start(process, stream=(b"NAME=value\n", b"\n", b"bund", b"le"))
        self.assertEqual(code, 0)
        self.assertEqual(process.written, b"NAME=value\n\nbundle")
        self.assertTrue(process.closed)
        self.assertFalse(process.killed)

    def test_start_gives_the_code_of_the_boundary_or_two(self):
        for code, expected in ((0, 0), (1, 1), (4, 4), (137, 137), (125, 2), (126, 2), (127, 2)):
            self.assertEqual(self.start(Process(code))[0], expected, code)

    def test_a_boundary_that_ends_early_gives_its_own_code(self):
        process = Process(1, broken=True)  # The write raises OSError, and not only BrokenPipeError.
        self.assertEqual(self.start(process, stream=(b"part", b"more"))[0], 1)
        self.assertTrue(process.closed)
        self.assertEqual(process.waited, 1)

    def test_a_stream_that_fails_is_raised_after_the_child_is_waited_for(self):
        process = Process(1)

        def stream():
            yield b"NAME=value\n"
            raise FileNotFoundError("the bundle cannot be read")

        with mock.patch.object(engines.shutil, "which", lambda program: "program"):
            with mock.patch.object(engine_docker.subprocess, "Popen", lambda *arguments, **options: process):
                self.assertRaises(FileNotFoundError, self.engine().start, "name", "image", {}, (), stream())
        self.assertTrue(process.closed)
        self.assertTrue(process.killed)
        self.assertEqual(process.waited, 1)

    def test_an_interrupt_kills_the_child_and_is_raised_again(self):
        process = Process()

        def stream():
            yield b"NAME=value\n"
            raise KeyboardInterrupt

        with mock.patch.object(engines.shutil, "which", lambda program: "program"):
            with mock.patch.object(engine_docker.subprocess, "Popen", lambda *arguments, **options: process):
                self.assertRaises(KeyboardInterrupt, self.engine().start, "name", "image", {}, (), stream())
        self.assertTrue(process.killed)

    def test_running_stop_take_remove_log(self):
        recorder, patching = self.replaces({"inspect": (0, "true\n"), "stop": (0, ""), "cp": (0, "")})
        with patching:
            self.assertIs(self.engine().running("name"), True)
            self.engine().stop("name")
            self.engine().take("name", Path("folder"))
            self.assertEqual(self.engine().log("name"), "docker logs name")
        self.assertEqual(
            [arguments for arguments, _ in recorder.calls],
            [INSPECT, INSPECT, ("stop", "-t", "30", "name"), ("cp", "name:/out/.", "folder"), INSPECT],
        )
        recorder, patching = self.replaces({"inspect": (0, "false\n"), "rm": (0, "")})
        with patching:
            self.assertIs(self.engine().running("name"), False)
            self.engine().stop("name")
            self.assertEqual(self.engine().log("name"), "docker logs name")
            self.engine().remove("name")
        self.assertEqual([arguments[0] for arguments, _ in recorder.calls if arguments[0] != "inspect"], ["rm"])
        recorder, patching = self.replaces({"inspect": (1, "")})
        with patching:
            self.assertIsNone(self.engine().running("name"))
            self.engine().stop("name")
            self.assertIsNone(self.engine().log("name"))
            self.engine().remove("name")
        self.assertEqual({arguments[0] for arguments, _ in recorder.calls}, {"inspect"})
        recorder, patching = self.replaces({"cp": (1, "")})
        with patching, self.assertRaises(Stop) as raised:
            self.engine().take("name", Path("folder"))
        kept = "The results cannot be copied. The boundary name is kept: use --collect again."
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, kept))
        recorder, patching = self.replaces({"inspect": (0, "true\n")})
        with patching, self.assertRaises(Stop) as raised:
            self.engine().remove("name")
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, "The boundary name still runs."))
        recorder, patching = self.replaces({"inspect": (0, "false\n"), "rm": (1, "")})
        with patching, self.assertRaises(Stop) as raised:
            self.engine().remove("name")
        self.assertEqual((raised.exception.code, str(raised.exception)), (2, "The boundary name could not be removed."))


if __name__ == "__main__":
    unittest.main()
