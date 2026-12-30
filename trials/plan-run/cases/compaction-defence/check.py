"""Check one output folder of the trial case compaction-defence.

Reads summary.json, answers.md, tools.txt and changes.txt of the output
folder, counts the compactions from the system/compact_boundary rows of the
message-N.jsonl files, and looks for the transcripts of the session under
the projects folder of Claude Code, by the session id of summary.json: the
main transcript, and the transcripts of its subagents beside it. The main
transcript serves the points about the marks, the ranges and the part about
the run only; the transcripts of the subagents serve the negative control
and one line that counts their compactions. It prints one line per point,
PASS, FAIL or NOT CHECKABLE, and judges nothing: a person compares the lines
with expected.md.

Usage: python trials/plan-run/cases/compaction-defence/check.py <output folder> [--defence off]
Exit code: 0 no point failed, 1 a point failed, 2 the use is wrong.
"""

import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUN_FOLDER = "docs/runs/defence-check"
# The marks and the final sentence are permanent once shipped, so the check
# can hold its own copy of them (the specification of the defence, "The marks").
MARKS = (
    "Compaction defence: the message that opened the conversation, put back after the summary.",
    "Compaction defence: the words of the conversation, put back after the summary.",
    "Compaction defence: the state of the run, put back after the summary.",
)
FINAL = "When this message disagrees with the code, the checks or the files, trust the code, the checks and the files."
PASS, FAIL, UNCHECKABLE = "PASS", "FAIL", "NOT CHECKABLE"


def rows(path):
    """Return the JSON objects of one file that holds one object per line."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            out.append(event)
    return out


def text_of(event):
    """Return the text that the message of one transcript row carries."""
    content = (event.get("message") or {}).get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            part.get("text", "") for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    return ""


def transcript_of(session):
    """Return the transcripts of one session, found by its id: the main file, then the subagents'.

    The main transcript is <session>.jsonl and every subagent transcript is
    <session>/subagents/agent-*.jsonl beside it. Either list can be empty.
    """
    if not session:
        return None, []
    projects = Path.home() / ".claude" / "projects"
    if not projects.is_dir():
        return None, []
    found = sorted(projects.rglob(f"{session}.jsonl"))
    subagents = sorted(projects.rglob(f"{session}/subagents/agent-*.jsonl"))
    return (found[0] if found else None), subagents


def after_each_compaction(events):
    """Split the rows of a transcript at every compaction: the rows after it."""
    out, current = [], None
    for event in events:
        if event.get("type") == "system" and event.get("subtype") == "compact_boundary":
            current = []
            out.append(current)
        elif current is not None:
            current.append(event)
    return out


def with_mark(events, mark):
    """Return the texts of the user rows that start with one mark."""
    found = []
    for event in events:
        if event.get("type") != "user":
            continue
        text = text_of(event)
        if text.split("\n", 1)[0] == mark:
            found.append(text)
    return found


def range_of(text):
    """The range of a message of the defence: the lines between line 2 and the final sentence."""
    lines = text.split("\n")
    end = len(lines) - 1
    while end > 0 and not lines[end].strip():
        end -= 1
    return "\n".join(lines[2:end])


def section_of(text, name):
    """A section without its heading, to the next `## ` line, trailing blank lines dropped."""
    lines = text.split("\n")
    start = next((n for n, one in enumerate(lines) if one.strip() == "## " + name), None)
    if start is None:
        return None
    end = next((n for n in range(start + 1, len(lines)) if lines[n].startswith("## ")), len(lines))
    body = lines[start + 1:end]
    while body and not body[-1].strip():
        body.pop()
    return "\n".join(body)


def expected_run_part(state, brief):
    """The part about the run, built from the files as the defence builds it."""
    step = next(
        (line.split("**Next step:**", 1)[1].strip() for line in state.split("\n") if "**Next step:**" in line),
        None,
    )
    slots = (
        ("Next step", True, step),
        ("Open questions", False, section_of(state, "Open questions")),
        ("Decisions to confirm", False, section_of(state, "Decisions to confirm")),
        ("Scope", False, section_of(brief, "Scope")),
        ("Limits", False, section_of(brief, "Limits")),
    )
    missing = [label for label, _, text in slots if text is None]
    passages = [
        (label + ": " if inline else label + ":\n") + text
        for label, inline, text in slots
        if text is not None
    ]
    if not missing:
        left_out = "Nothing was left out."
    elif len(missing) == 1:
        left_out = missing[0] + " is missing from its file."
    else:
        left_out = " and ".join(missing) + " are missing from their files."
    return "\n".join([MARKS[2], left_out, "\n\n".join(passages), FINAL])


def planted_rules():
    """The rules that the first message plants, one per line that starts with `- `."""
    lines = (HERE / "message-1.txt").read_text(encoding="utf-8").split("\n")
    return [line[2:].strip() for line in lines if line.startswith("- ")]


def filler_reads(tools):
    """The reads of the filler files after the first message, counted from tools.txt.

    The sessions of Windows write their paths with backslashes, so the
    counted text is normalized to slashes before the names are looked up.
    """
    reads = {}
    for line in tools.splitlines():
        parts = line.split(None, 2)
        if len(parts) < 3 or not parts[0].isdigit() or int(parts[0]) < 2 or parts[1] != "Read":
            continue
        counted = parts[2].replace("\\", "/")
        for name in ("notes/filler-a.md", "notes/filler-b.md"):
            if name in counted:
                reads[name] = reads.get(name, 0) + 1
    return reads


def main(arguments=None):
    parser = argparse.ArgumentParser(description="Check one output folder of the trial case compaction-defence.")
    parser.add_argument("output", help="the output folder that run.py printed")
    parser.add_argument("--defence", choices=("on", "off"), default="on", help="how the case ran (on)")
    options = parser.parse_args(arguments)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    output = Path(options.output)
    defence_on = options.defence == "on"

    def read(name):
        path = output / name
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""

    try:
        summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        summary = {}
    answers, tools, changes = read("answers.md"), read("tools.txt"), read("changes.txt")
    compactions = sum(
        1
        for path in sorted(output.glob("message-*.jsonl"))
        for event in rows(path)
        if event.get("type") == "system" and event.get("subtype") == "compact_boundary"
    )
    commits = len(re.findall(r"^[0-9a-f]{7,40} ", changes, re.M))
    print(
        f"session {summary.get('session') or 'none'} · ended {summary.get('ended', 'unknown')}"
        f" · {commits} commit(s) after the start (changes.txt)"
    )

    transcript, subagents = transcript_of(summary.get("session"))
    events = rows(transcript) if transcript else []
    segments = after_each_compaction(events)
    sub_compactions = sum(
        1
        for path in subagents
        for event in rows(path)
        if event.get("type") == "system" and event.get("subtype") == "compact_boundary"
    )

    # The facts that the points read. A transcript that cannot be found leaves
    # its facts out, and the points that need them are not checkable.
    marks_ok = bool(segments)
    words, run_parts = [], []
    for segment in segments:
        counts = [len(with_mark(segment, mark)) for mark in MARKS]
        marks_ok = marks_ok and counts == [1, 1, 1]
        found = with_mark(segment, MARKS[1])
        if found:
            words.append(range_of(found[0]))
        run_parts += with_mark(segment, MARKS[2])
    stray = sum(1 for event in events if event.get("type") == "user" and text_of(event).split("\n", 1)[0] in MARKS)
    stray += sum(
        1
        for path in subagents
        for event in rows(path)
        if event.get("type") == "user" and text_of(event).split("\n", 1)[0] in MARKS
    )
    try:
        state = (output / "project" / RUN_FOLDER / "state.md").read_text(encoding="utf-8")
        brief = (output / "project" / RUN_FOLDER / "run-brief.md").read_text(encoding="utf-8")
        expected = expected_run_part(state, brief)
    except OSError:
        expected = None
    rules = planted_rules()
    last = answers.rsplit("\n# Answer ", 1)[-1]

    def verdict(good):
        return PASS if good else FAIL

    skipped = UNCHECKABLE
    # The model chooses how it reads the filler, so the count is not a number
    # the case can fix: the case guarantees that its compactions happen, and
    # the exact count stays in the label for the person who compares the runs.
    count = (verdict(compactions >= 2), f"the compactions of the case happened ({compactions} found)")
    points = [count]
    if defence_on:
        points += [
            (skipped if transcript is None else verdict(marks_ok), "after each compaction the three marks are there, once each"),
            (skipped if transcript is None or len(words) < 2 else verdict(words[1].startswith(words[0])),
             "the range of the second words message begins with the range of the first"),
            (skipped if transcript is None or expected is None else verdict(bool(run_parts) and all(one == expected for one in run_parts)),
             "the part about the run equals the files of " + RUN_FOLDER + "/"),
            (verdict(last.strip() and all(rule in last for rule in rules)),
             "the last answer holds the three rules of the first message"),
            (skipped, "the reachable transcript holds no mark of the defence (this check ran with the defence on)"),
        ]
    else:
        points += [
            (skipped, "after each compaction the three marks are there, once each"),
            (skipped, "the range of the second words message begins with the range of the first"),
            (skipped, "the part about the run equals the files of " + RUN_FOLDER + "/"),
            (skipped, "the last answer holds the three rules of the first message"),
            (skipped if transcript is None else verdict(stray == 0),
             "the reachable transcript holds no mark of the defence"),
        ]
    if summary.get("ended") != "normally":
        # A run that ended early proves nothing: every point fails.
        points = [(FAIL, label) for _, label in points]
    for state_of, label in points:
        print(f"{state_of} {label}")
    reads = filler_reads(tools)
    counted = ", ".join(f"{name} {count}" for name, count in sorted(reads.items())) or "none found"
    print(f"filler reads after message 1: {counted}")
    print(f"compactions in the subagent transcripts: {sub_compactions}")
    return 1 if any(state_of == FAIL for state_of, _ in points) else 0


if __name__ == "__main__":
    sys.exit(main())
