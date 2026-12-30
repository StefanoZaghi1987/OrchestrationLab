"""The contract between the launcher and an engine: one interface for every engine.

An engine starts and controls one kind of boundary. The launcher speaks to it only through
the seven operations of docs/specs/isolated-run.md ("The engine"), so a new engine changes
nothing in the launcher.
"""

import importlib
import shutil
import subprocess
from pathlib import Path

from run_units import Stop

HERE = Path(__file__).resolve().parent
# In the skill, the scripts are inside the plugin. In the repository, they are beside it.
PLUGIN = next((path for path in (HERE.parent, HERE.parent / "skills/plan-run") if (path / "hooks").is_dir()), HERE.parent)

# The module is imported only in select, so that a family never imports this file back.
ENGINES = {"docker": ("engine_docker", "DockerCommands"), "podman": ("engine_docker", "DockerCommands")}


class Engine:
    """A family adds the operations for the command line that it shares."""

    DEFAULT_BASE = "node:22-bookworm"

    def __init__(self, program):
        self.program = program

    def program_path(self):
        """The path of the program of the engine, or a stop that names the engines."""
        program = shutil.which(self.program)
        if program is None:
            raise Stop(2, f"The command {self.program} was not found. The engines are: {', '.join(ENGINES)}.")
        return program

    def call(self, *arguments, **options):
        return subprocess.run([self.program_path(), *arguments], encoding="utf-8", errors="replace", **options)


def select(name):
    try:
        module, kind = ENGINES[name]
    except KeyError:
        raise Stop(2, f"Unknown engine {name}. The engines are: {', '.join(ENGINES)}.") from None
    return getattr(importlib.import_module(module), kind)(name)
