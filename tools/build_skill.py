"""Build the copies inside the skill `plan-run`.

The skill must work from its folder alone, so it contains copies of the pages,
the templates and the scripts of this repository. This script makes them and
adapts the links and the command paths in the pages. Never edit a copy by hand.
SKILL.md and the plugin files (.claude-plugin/ and hooks/) are not copies.

Usage: python tools/build_skill.py [--check]
Exit code: 0 when the copies are written or equal, 1 when --check finds a
difference or a page cannot be copied.
"""

import argparse
import os.path
import re
import sys
from pathlib import Path
from urllib.parse import unquote

from check_docs import FENCE, INLINE_CODE, LINK

ROOT = Path(__file__).resolve().parent.parent
SKILL = "skills/plan-run"
PUBLIC = "https://github.com/StefanoZaghi1987/OrchestrationLab/blob/master/"
PAGES = {
    "docs/method": "references/method",
    "docs/harnesses": "references/harnesses",
    "templates": "references/templates",
}
LEFT_OUT = {"templates/agent-rule.md"}  # For projects without the skill.
EXACT = {
    "tools/run_units.py": "scripts/run_units.py",
    "tools/run_isolated.py": "scripts/run_isolated.py",
    "tools/engines.py": "scripts/engines.py",
    "tools/engine_docker.py": "scripts/engine_docker.py",
    "tools/container/Dockerfile": "scripts/container/Dockerfile",
    "tools/container/entrypoint.sh": "scripts/container/entrypoint.sh",
    "tools/measure_runs.py": "scripts/measure_runs.py",
    "LICENSE": "LICENSE",
}
PLACEHOLDER = "<path to OrchestrationLab>"
# Code comes first, so that a link inside code is consumed and stays as it is.
# Group 1 is the mark of a code block, group 2 the target of a link.
CODE_OR_LINK = re.compile(f"{FENCE.pattern}|{INLINE_CODE.pattern}|{LINK.pattern}", re.M | re.S)


class BuildError(Exception):
    pass


def copied_files(root):
    """Return {source: copy}: sources relative to the root, copies relative to the skill."""
    files = dict(EXACT)
    for folder, target in PAGES.items():
        for path in sorted((root / folder).glob("*.md")):
            source = f"{folder}/{path.name}"
            if source not in LEFT_OUT:
                files[source] = f"{target}/{path.name}"
    return files


def adapt_link(target, source, files, root):
    """Return the link as it must be in the copy of this source."""
    name, separator, anchor = target.partition("#")
    if not name or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
        return target
    path = os.path.normpath((root / source).parent / unquote(name))
    linked = Path(os.path.relpath(path, root)).as_posix()
    if linked.startswith("../") or not os.path.exists(path):
        raise BuildError(f"{source}: broken link: {target}")
    if linked in files:
        new = Path(os.path.relpath(files[linked], os.path.dirname(files[source]))).as_posix()
    else:
        new = PUBLIC + linked
    return new + separator + anchor


def adapt_page(text, source, files, root):
    def replace(match):
        target = match.group(2)
        if target is None:
            return match.group()
        return match.group()[: -len(target) - 1] + adapt_link(target, source, files, root) + ")"

    text = CODE_OR_LINK.sub(replace, text)
    text = text.replace(f"{PLACEHOLDER}/tools/", "<path to this skill>/scripts/")
    if PLACEHOLDER in text:
        raise BuildError(f"{source}: {PLACEHOLDER} is used for something that is not in the skill")
    return text


def render(root):
    """Return {path relative to the skill: text} for every generated file."""
    root = Path(root).resolve()
    files = copied_files(root)
    result = {}
    for source, copy in files.items():
        text = (root / source).read_text(encoding="utf-8")
        result[copy] = text if source in EXACT else adapt_page(text, source, files, root)
    return result


def differences(root):
    """Return {path relative to the skill: "missing", "changed" or "no source"}."""
    skill, expected = Path(root) / SKILL, render(root)
    found = {}
    for name, text in expected.items():
        path = skill / name
        if not path.is_file():
            found[name] = "missing"
        elif path.read_text(encoding="utf-8") != text:
            found[name] = "changed"
    present = [path for folder in PAGES.values() for path in (skill / folder).rglob("*.md")]
    present += (path for path in (skill / "scripts").rglob("*") if path.is_file() and path.suffix != ".pyc")
    for path in present:
        name = path.relative_to(skill).as_posix()
        if name not in expected:
            found[name] = "no source"
    return found


def build(root):
    """Write or delete only what differs, and return the differences that were found."""
    skill, expected, found = Path(root) / SKILL, render(root), differences(root)
    for name in found:
        path = skill / name
        if name in expected:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(expected[name].encode("utf-8"))
        else:
            path.unlink()
    return found


def main(arguments=None, root=ROOT):
    parser = argparse.ArgumentParser(description="Build the copies inside the skill plan-run.")
    parser.add_argument("--check", action="store_true", help="write nothing, and fail if a copy differs")
    options = parser.parse_args(arguments)
    try:
        found = differences(root) if options.check else build(root)
    except BuildError as error:
        print(error, file=sys.stderr)
        return 1
    for name, problem in sorted(found.items()):
        print(f"{SKILL}/{name}: {problem}")
    if options.check and found:
        print("The copies are old. Run: python tools/build_skill.py")
        return 1
    print("The copies are equal to their sources." if options.check else f"{len(found)} file(s) updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
