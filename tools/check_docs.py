"""Check the Markdown files of this repository.

Finds broken relative links and anchors, citations without a source (and the
reverse) in research notes, pages missing from the index of their folder, and
local user paths. Uses only the standard library.

Usage: python tools/check_docs.py [root]
Exit code: 0 when no problem is found, 1 otherwise.
"""

import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*$", re.M)
FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.M | re.S)
INLINE_CODE = re.compile(r"`[^`\n]*`")
CITATION = re.compile(r"\bS\d+\b")
SOURCE_ROW = re.compile(r"^\|\s*(S\d+)\s*\|", re.M)
INDEXED = {"docs/research": "research", "docs/method": "method"}
LOCAL_PATH = re.compile(r"[A-Za-z]:\\Users\\\w|/(?:c/Users|Users|home)/\w", re.I)


def strip_code(text):
    return INLINE_CODE.sub("", FENCE.sub("", text))


def slug(heading):
    """Return the anchor that GitHub makes from a heading."""
    heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return heading.replace(" ", "-")


def anchors(text):
    seen, result = {}, set()
    for heading in HEADING.findall(FENCE.sub("", text)):
        base = slug(heading)
        count = seen.get(base, 0)
        seen[base] = count + 1
        result.add(f"{base}-{count}" if count else base)
    return result


def markdown_files(root):
    """Return tracked and new files; files that git ignores are left out."""
    command = ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard", "*.md"]
    try:
        output = subprocess.run(command, capture_output=True, check=True).stdout.decode("utf-8")
        files = {root / name for name in output.split("\0") if name}
    except (OSError, subprocess.CalledProcessError):
        files = set(root.rglob("*.md"))
    return sorted(path for path in files if path.is_file())


def check_links(path, text, root):
    for target in LINK.findall(strip_code(text)):
        if re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
            continue
        name, _, anchor = target.partition("#")
        other = (path.parent / unquote(name)).resolve() if name else path
        if not other.exists():
            yield f"broken link: {target}"
        elif root.resolve() not in other.resolve().parents and other.resolve() != root.resolve():
            yield f"link leaves the repository: {target}"
        elif anchor and other.suffix == ".md":
            if anchor not in anchors(other.read_text(encoding="utf-8")):
                yield f"missing anchor: {target}"


def check_citations(text):
    body, separator, sources = text.partition("\n## Sources")
    if not separator:
        yield "research note without a Sources section"
        return
    cited, listed = set(CITATION.findall(body)), set(SOURCE_ROW.findall(sources))
    for mark in sorted(cited - listed):
        yield f"citation without a source: {mark}"
    for mark in sorted(listed - cited):
        yield f"source never cited: {mark}"


def missing_from_index(path, root):
    """Return the name of the index that should list this page but does not."""
    name = INDEXED.get(path.parent.relative_to(root).as_posix())
    index = path.parent / "README.md"
    if name is None or path == index:
        return None
    text = strip_code(index.read_text(encoding="utf-8")) if index.exists() else ""
    linked = {(path.parent / unquote(target.partition("#")[0])).resolve() for target in LINK.findall(text)}
    return None if path.resolve() in linked else name


def check(root):
    """Return a list of (file, problem) pairs."""
    root = Path(root)
    research = root / "docs" / "research"
    problems = []
    for path in markdown_files(root):
        text = path.read_text(encoding="utf-8")
        found = list(check_links(path, text, root))
        if LOCAL_PATH.search(text):
            found.append("local user path")
        if path.parent == research and path.name != "README.md":
            found.extend(check_citations(text))
        index = missing_from_index(path, root)
        if index:
            found.append(f"page missing from the {index} index")
        problems.extend((path.relative_to(root).as_posix(), item) for item in found)
    return problems


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    problems = check(root)
    for name, problem in problems:
        print(f"{name}: {problem}")
    print(f"{len(problems)} problem(s) in {len(markdown_files(root))} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
