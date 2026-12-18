#!/usr/bin/env python3
"""Game master tool: checks a player's puzzle-pack report and prints the verified score.

Usage: uv run --with pyyaml python puzzles/tools/verify_report.py report.txt [report2.txt ...]
       (or pipe one report on stdin)
A solve code only matches if the player really entered the right answer under the name on the report.
Hint costs are subtracted. Solves of puzzles whose route chapter wasn't unlocked yet are flagged
(points still count). Only the first name line counts: lines after a second name are ignored.
Unreadable lines are listed as problems, and so is a claimed score that is missing or differs from the verified score.
Files may be UTF-8 (with or without BOM), UTF-16 with a BOM, or cp1252. Several reports are printed as a ranked scoreboard.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import catalog  # noqa: E402

HEADER = "XMAS PUZZLE REPORT v1"


def verify(text: str, puzzles: dict[str, catalog.Puzzle], route: catalog.Route | None = None) -> tuple[str, int, list[str]]:
    if route is None:
        route = catalog.load_route(list(puzzles.values()))
    if text.startswith("\ufeff"):
        text = text[1:]
    name, score, problems, solved, order = None, 0, [], set(), []
    hints: set[tuple[str, int]] = set()
    claims: list[str] = []
    first = True
    for n, line in enumerate(text.splitlines(), 1):
        parts = line.split()
        if not parts:
            continue
        key = parts[0].lower()
        is_header = " ".join(parts[:3]).upper() == "XMAS PUZZLE REPORT"
        if (first and not is_header) or (is_header and " ".join(parts).upper() != HEADER.upper()):
            if "not a v1 report" not in problems:
                problems.append("not a v1 report")
        first = False
        if is_header:
            continue
        if key.startswith("team:"):
            if name is not None:
                problems.append("several names in one report")
                break
            name = line.split(":", 1)[1].strip()
        elif key.startswith("claimed-score:"):
            claims.append(line.split(":", 1)[1].strip())
        elif key == "solved" and len(parts) == 3:
            if name is None:
                if "solved before name line" not in problems:
                    problems.append("solved before name line")
                continue
            pid, code = parts[1], parts[2].lower()
            p = puzzles.get(pid)
            if p is None:
                problems.append(f"unknown puzzle {pid[:40]}")
            elif any(catalog.solve_code(pid, a, name) == code for a in p.answers):
                if pid not in solved:
                    solved.add(pid)
                    order.append(pid)
                    score += int(p.spec["value"])
            else:
                problems.append(f"BAD CODE for {p.name} ({code[:40]})")
        elif key == "hint" and len(parts) == 3 and re.fullmatch(r"-?[0-9]{1,6}", parts[2]):
            p = puzzles.get(parts[1])
            hint_list = (p.spec.get("hints") or []) if p else []
            idx = int(parts[2])
            if p and 0 <= idx < len(hint_list) and (parts[1], idx) not in hints:
                hints.add((parts[1], idx))
                h = hint_list[idx]
                score -= 0 if isinstance(h, str) else int(h.get("cost", 0))
        else:
            problems.append(f"unreadable line {n}: {line.strip()[:40]}")
    for pid in order:
        for req in catalog.requirement_ids(puzzles[pid], list(puzzles.values())):
            if req not in solved:
                problems.append(f"{puzzles[pid].name} solved without its prerequisite")
    chapter_of = {i: c.id for t in route.tracks for c in t.chapters for i in c.puzzle_ids}
    prereqs = catalog.chapter_prereqs(route)
    for pid in order:
        if any(req not in solved for req in prereqs[chapter_of.get(pid, route.bonus.id)]):
            problems.append(f"{puzzles[pid].name} solved before its chapter was unlocked")
    for c in claims or [""]:
        if not re.fullmatch(r"-?[0-9]{1,9}", c):
            problem = "missing claimed score"
        elif int(c) != score:
            problem = f"claimed score {int(c)} but verified {score}"
        else:
            continue
        if problem not in problems:
            problems.append(problem)
    return name or "?", score, problems


def decode(data: bytes) -> str:
    """Decodes a report file: UTF-16 with a BOM, else UTF-8 (BOM optional), else cp1252 (old Notepad / PowerShell)."""
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = data.decode("utf-16", "replace")
    else:
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1252", "replace")
    return text.removeprefix("\ufeff")


def main() -> None:
    puzzles = {p.id: p for p in catalog.load()}
    route = catalog.load_route(list(puzzles.values()))
    texts = [decode(Path(f).read_bytes()) for f in sys.argv[1:]] or [decode(sys.stdin.buffer.read())]
    results = [verify(t, puzzles, route) for t in texts]
    for rank, (name, score, problems) in enumerate(sorted(results, key=lambda r: -r[1]), 1):
        print(f"{rank}. {name}: {score} pts" + ("" if not problems else "  ⚠ " + "; ".join(problems)))


if __name__ == "__main__":
    main()
