"""The family of Docker: the programs that share its command line."""

import contextlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from engines import Engine, HERE, PLUGIN
from run_units import Stop

# Root needs these to close the network and to change to the user "agent", who has none of them.
CAPABILITIES = ("NET_ADMIN", "SETUID", "SETGID", "SETPCAP", "DAC_OVERRIDE", "KILL")


class DockerCommands(Engine):
    def build(self, base, version):
        """Build from a clean copy: a Windows checkout can have line endings that Linux refuses."""
        with tempfile.TemporaryDirectory() as context:
            for source in (HERE / "container/Dockerfile", HERE / "container/entrypoint.sh", HERE / "run_units.py"):
                (Path(context) / source.name).write_bytes(source.read_bytes().replace(b"\r\n", b"\n"))
            for part in (".claude-plugin", "hooks"):
                shutil.copytree(PLUGIN / part, Path(context) / "plugin" / part)
            built = self.call(
                "build", "-q", "-t", "plan-run-isolated",
                "--build-arg", f"BASE={base}", "--build-arg", f"CLAUDE_VERSION={version}", context,
                stdout=subprocess.PIPE,
            )
        if built.returncode or not built.stdout.strip():
            raise Stop(2, f"The image cannot be built. Is {self.program} running, and is the base Debian or Ubuntu?")
        return built.stdout.strip()

    def start(self, name, image, values, arguments, stream):
        """Run the boundary in the foreground, with the stream on its standard input."""
        command = ["run", "-i", "--name", name, "--cap-drop", "ALL"]
        for capability in CAPABILITIES:
            command += ["--cap-add", capability]
        command += ["--security-opt", "no-new-privileges", "--pids-limit", "4096", "--init"]
        # The login rests in a folder in memory, and no folder of the computer is mounted.
        command += ["--tmpfs", "/run/login:rw,noexec,nosuid,size=1m,mode=700"]
        for key, value in values.items():
            command += ["-e", f"{key}={value}"]
        child = subprocess.Popen([self.program_path(), *command, image, *arguments], stdin=subprocess.PIPE)
        try:
            for part in stream:
                try:
                    child.stdin.write(part)
                except OSError:
                    break  # The boundary ended before it read everything: its own code decides.
            with contextlib.suppress(OSError):
                child.stdin.close()
            code = child.wait()
        except BaseException:
            child.kill()  # An interrupt must leave no child of the run behind.
            child.wait()
            raise
        finally:
            if not child.stdin.closed:
                with contextlib.suppress(OSError):
                    child.stdin.close()
        return 2 if code in (125, 126, 127) else code  # These codes mean that the program failed, not the boundary.

    def running(self, name):
        result = self.call("inspect", "-f", "{{.State.Running}}", name, capture_output=True)
        if result.returncode:
            return None  # The engine does not know this name, or it does not answer.
        return {"true": True, "false": False}.get(result.stdout.strip())

    def stop(self, name):
        if self.running(name):
            self.call("stop", "-t", "30", name, capture_output=True)

    def take(self, name, folder):
        if self.call("cp", f"{name}:/out/.", str(folder), capture_output=True).returncode:
            raise Stop(2, f"The results cannot be copied. The boundary {name} is kept: use --collect again.")

    def remove(self, name):
        state = self.running(name)
        if state is None:
            return
        if state:
            raise Stop(2, f"The boundary {name} still runs.")
        if self.call("rm", name, capture_output=True).returncode:
            raise Stop(2, f"The boundary {name} could not be removed.")

    def log(self, name):
        if self.running(name) is None:
            return None
        return f"{self.program} logs {name}"
