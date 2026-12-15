"""Block commits that contain names from a private denylist.

One denylist, shared by every project created from ProgettiGit, holds names that must
never appear in a public repository (employers, clients, companies). It cannot live in a
repository, since it would publish exactly those names, so it stays on the developer's
machine:

    PROGETTIGIT_DENYLIST=<path>          if set
    ~/.config/progettigit/denylist.txt   otherwise (~ is %USERPROFILE% on Windows)

One name per line, matched case-insensitively as a whole word; lines starting with # are
comments. Without a denylist the check prints a warning and lets the commit through.

Enable the hooks once per clone:  git config core.hooksPath .githooks

Usage (called by the hooks):
    python scripts/check_denylist.py staged            added lines and paths of the staged diff
    python scripts/check_denylist.py message <file>    a commit message
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def denylist_path() -> Path:
    env = os.environ.get("PROGETTIGIT_DENYLIST")
    return Path(env) if env else Path.home() / ".config" / "progettigit" / "denylist.txt"


def load_denylist(path: Path) -> list[str]:
    if not path.is_file():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [s for s in (line.strip() for line in lines) if s and not s.startswith("#")]


def staged_text() -> str:
    diff = subprocess.run(
        ["git", "diff", "--cached", "--no-color", "--unified=0"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
    ).stdout
    added = [line[1:] for line in diff.splitlines()
             if line.startswith("+") and not line.startswith("+++")]
    names = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
    ).stdout
    return "\n".join(added) + "\n" + names


def find_hits(text: str, names: list[str]) -> list[str]:
    return sorted(
        {n for n in names
         if re.search(r"(?<![A-Za-z0-9])" + re.escape(n) + r"(?![A-Za-z0-9])", text, re.I)},
        key=str.lower,
    )


def main(argv: list[str]) -> int:
    if not argv or argv[0] not in ("staged", "message") or (argv[0] == "message" and len(argv) < 2):
        print(__doc__, file=sys.stderr)
        return 1
    path = denylist_path()
    names = load_denylist(path)
    if not names:
        print(f"[denylist] no denylist at {path}: check skipped", file=sys.stderr)
        return 0
    if argv[0] == "staged":
        text, where = staged_text(), "staged changes"
    else:
        text, where = Path(argv[1]).read_text(encoding="utf-8"), "commit message"
    hits = find_hits(text, names)
    if hits:
        # print only how many: the names themselves may end up in a shared terminal log
        print(f"[denylist] {len(hits)} denylisted name(s) found in the {where}. "
              f"Search your changes for the entries of {path}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
