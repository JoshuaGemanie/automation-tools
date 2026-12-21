"""DIADesigner compile errors we have already solved, and how to fix them.

Entries live in data/known_errors.json; remember_error() appends new ones so
the next time the same error shows up the fix is already known.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

DATA = Path(__file__).parent / "data" / "known_errors.json"


def load(path: Path = DATA) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def match(message: str, path: Path = DATA) -> list[dict]:
    hits = []
    for e in load(path):
        if re.search(e["pattern"], message, re.I):
            hits.append(e)
    # specific codes first
    hits.sort(key=lambda e: 0 if e.get("code") else 1)
    return hits


def remember(code: str, pattern: str, title: str, cause: str, fix: str, path: Path = DATA) -> dict:
    re.compile(pattern)            # fail early on a bad pattern
    entries = load(path)
    entry = {"code": code, "pattern": pattern, "title": title, "cause": cause, "fix": fix, "source": "learned"}
    for i, e in enumerate(entries):
        if code and e.get("code") == code:
            entries[i] = entry
            break
    else:
        entries.append(entry)
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    return entry


def context(st_file: str | Path, line: int, around: int = 5) -> str:
    lines = Path(st_file).read_text(encoding="ascii", errors="replace").splitlines()
    a, b = max(1, line - around), min(len(lines), line + around)
    return "\n".join(f"{'>>' if n == line else '  '}{n:5d}  {lines[n - 1]}" for n in range(a, b + 1))
