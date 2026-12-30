"""Show why a run of the boundary tests stopped, in the annotations of GitHub Actions.

A job that its time limit stops leaves no FAIL or ERROR to name: with `-v`, the
case that began and did not end is the last line of the log. This script writes
the tail of tests.log and the tail of each launcher output left under the
temporary folders into annotations, which can be read without a login; the logs
of the job cannot. The tests with a real engine are dry runs: no model is
called, and the output of a launcher holds no login.
Usage: python .github/scripts/stopped_tests.py tests.log "$RUNNER_TEMP" /tmp
"""
import os
import sys

from annotations import LONGEST, MOST, escaped, joined

LAST_OF_LOG = 25  # With -v the case that began and did not end is the last line.
LAST_OF_LAUNCHER = 15
TAIL = 65536  # The most bytes that one read of a file may take, at its end.


def lines_of(path, count):
    """Return the last lines of the file at the path, or nothing when the file cannot be read.

    The read takes at most TAIL bytes, at the end of the file: a file of any size costs
    that. When the read did not start at the beginning of the file, its first line is
    dropped, so that no half line is reported.
    """
    try:
        with open(path, "rb") as source:
            source.seek(0, os.SEEK_END)
            end = source.tell()
            source.seek(max(0, end - TAIL))
            lines = source.read(TAIL).decode("utf-8", errors="replace").replace("\r\n", "\n").splitlines()
        if end > TAIL and lines:
            del lines[0]
        return lines[-count:]
    except OSError:
        return []


def collect(roots):
    """Return the paths of the launcher outputs under the roots, without doubles, sorted.

    Only regular files: a pipe or a device with this name would block the read for ever.
    """
    found = set()
    seen = set()
    for root in roots:
        root = os.path.normpath(root)
        if root in seen or not os.path.isdir(root):
            continue
        seen.add(root)
        for base, _, names in os.walk(root):
            for name in names:
                if name == "launcher.out" and os.path.isfile(os.path.join(base, name)):
                    found.add(os.path.join(base, name))
    return sorted(found)


def fitted(lines):
    """Keep the last lines that fit one annotation. A cut falls on the end of a line, never inside one."""
    kept = []
    size = 0
    for line in reversed(lines):
        line = escaped(line)
        if size + len(line) + 3 > LONGEST:  # Three for the %0A before the line.
            break
        kept.append(line)
        size += len(line) + 3
    kept.reverse()
    if not kept and lines:  # One line alone is longer than the annotation: its end is the only part that fits.
        return [escaped(lines[-1])[-LONGEST:]]
    return kept


def show(log, roots):
    """Print the annotations for a stopped run: the tail of the log, then the tail of each launcher output."""
    launchers = [(path, lines_of(path, LAST_OF_LAUNCHER)) for path in collect(roots)]
    shown = 0
    for title, lines in [("tests.log", lines_of(log, LAST_OF_LOG))] + launchers:
        if shown == MOST:
            break  # The rest is cut at the end: GitHub keeps ten annotations of one kind.
        if not lines:
            continue
        print(f"::error title={title}::{joined(fitted(lines))[:LONGEST]}")
        shown += 1


if __name__ == "__main__":
    show(sys.argv[1], sys.argv[2:])
