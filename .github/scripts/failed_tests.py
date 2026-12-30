"""Name the tests that failed in the annotations of GitHub Actions.

Usage: python .github/scripts/failed_tests.py tests.log
"""
import re
import sys

from annotations import LONGEST, MOST, escaped

BLOCK = re.compile(r"^(FAIL|ERROR): ([^\n]*)\n-{70}\n(.*?)(?=^[-=]{70}\n|\Z)", re.M | re.S)  # Kind, name, traceback.


def annotations(output):
    """Print one annotation for each failure and each error of the output of unittest."""
    for kind, name, traceback in BLOCK.findall(output.replace("\r\n", "\n"))[:MOST]:
        text = escaped(f"{kind}: {name}\n{traceback.strip()}")
        print(f"::error title=unittest::{text[:LONGEST]}")


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8", errors="replace") as log:
        annotations(log.read())
