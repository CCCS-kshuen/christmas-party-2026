#!/usr/bin/env python3
"""Checks every coding puzzle end to end:
  1. gen.py reproduces dist/input.txt byte for byte (deterministic seed),
  2. solution/solve.py's answers are accepted by the flags in challenge.yml / part2/challenge.yml,
     compared the same way CTFd does (regex: re.match + IGNORECASE + full match),
  3. wrong answers are rejected, and part 2 requires part 1.

Run: uv run --with pyyaml python puzzles/challenges/advent/test_answers.py
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parent


def accepts(flag: dict, provided: str) -> bool:
    provided = provided.strip()
    if flag["type"] == "regex":
        m = re.match(flag["content"], provided, re.IGNORECASE)
        return bool(m) and m.group() == provided
    if flag.get("data") == "case_insensitive":
        return flag["content"].lower() == provided.lower()
    return flag["content"] == provided


def check(cond: bool, msg: str, failures: list[str]) -> None:
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        failures.append(msg)


def main() -> int:
    failures: list[str] = []
    for puzzle in sorted(p for p in ROOT.iterdir() if (p / "gen.py").exists()):
        print(puzzle.name)
        inp = puzzle / "dist" / "input.txt"
        before = hashlib.sha256(inp.read_bytes()).hexdigest()
        subprocess.run([sys.executable, puzzle / "gen.py"], check=True, capture_output=True)
        check(hashlib.sha256(inp.read_bytes()).hexdigest() == before, "gen.py is deterministic", failures)

        out = subprocess.run(
            [sys.executable, puzzle / "solution" / "solve.py", inp], check=True, capture_output=True, text=True
        ).stdout.split()
        p1 = yaml.safe_load((puzzle / "challenge.yml").read_text())
        p2 = yaml.safe_load((puzzle / "part2" / "challenge.yml").read_text())
        for part, chal, answer in ((1, p1, out[0]), (2, p2, out[1])):
            flags = chal["flags"]
            variants = [answer, f"XMAS{{{answer}}}"] if not answer.startswith("XMAS{") else [answer, answer.lower()]
            for v in variants:
                check(any(accepts(f, v) for f in flags), f"part {part} accepts {v!r}", failures)
            for bad in ("", "XMAS{wrong}", answer + "0", answer[:-1]):
                check(not any(accepts(f, bad) for f in flags), f"part {part} rejects {bad!r}", failures)
            for f in chal.get("files", []):
                check((puzzle / f).exists() if part == 1 else False, f"part {part} file {f} exists", failures)
        check(p2.get("requirements") == [p1["name"]], "part 2 requires part 1", failures)
        check(p1["name"] != p2["name"], "names are unique", failures)

    print(f"\n{'FAILED: ' + str(len(failures)) if failures else 'all checks passed'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
