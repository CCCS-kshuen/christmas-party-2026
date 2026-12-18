#!/usr/bin/env python3
"""Tests for route.yml and catalog.load_route.

1. The real route loads, has the expected tracks and chapters, and every puzzle appears exactly once.
2. load_route rejects unknown paths, duplicate puzzles, duplicate chapter ids and a part 2 placed before its part 1,
   plus each other check on its own: cross-track requirements, duplicate track ids, reserved/invalid ids, empty text,
   empty chapters or tracks, unknown keys and YAML syntax errors.
3. chapter_prereqs gives the puzzles that must be solved before each chapter opens.
4. Every chapter and the bonus have a title and story.

Run: uv run --with pyyaml,markdown python puzzles/tools/test_route.py
"""
from __future__ import annotations

import copy
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import catalog  # noqa: E402

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print("  FAIL " + msg)


def rejects(puzzles, data, msg: str) -> None:
    try:
        catalog.load_route(puzzles, data=data)
    except ValueError as e:
        print(f"  ok   {msg}: {e}")
        return
    check(False, f"{msg}: expected ValueError")


def main() -> int:
    puzzles = catalog.load()
    by_id = {p.id: p for p in puzzles}
    route = catalog.load_route(puzzles)

    print("real route")
    check([t.id for t in route.tracks] == ["puzzles", "coding"], f"track ids: {[t.id for t in route.tracks]}")
    chapters = {t.id: [c.id for c in t.chapters] for t in route.tracks}
    check(chapters == {"puzzles": ["a1", "a2", "a3"], "coding": ["b1", "b2"]}, f"chapter ids: {chapters}")
    expected = {
        "a1": ["puzzled-pint--grinch-2020--a-lusterless-light"],
        "a2": [f"puzzled-pint--grinch-2020--{s}" for s in ("who-got-what", "a-dolorous-din", "evermean", "least-of-a-feast")],
        "a3": ["puzzled-pint--grinch-2020--grinch-in-a-pinch"],
        "b1": ["advent--01-badge-trouble", "advent--01-badge-trouble--part2"],
        "b2": ["advent--02-snowflake-cipher", "advent--02-snowflake-cipher--part2"],
    }
    for t in route.tracks:
        for c in t.chapters:
            check(c.puzzle_ids == expected.get(c.id), f"{c.id} puzzles: {c.puzzle_ids}")
    track_ids = [i for t in route.tracks for c in t.chapters for i in c.puzzle_ids]
    check(len(track_ids) == 10, f"track puzzles: {len(track_ids)}")
    check(sum(by_id[i].spec["value"] for i in track_ids) == 1150, "track points != 1150")
    check(route.bonus.id == "bonus", f"bonus id: {route.bonus.id}")
    check(len(route.bonus.puzzle_ids) == 22, f"bonus puzzles: {len(route.bonus.puzzle_ids)}")
    check(sum(by_id[i].spec["value"] for i in route.bonus.puzzle_ids) == 2800, "bonus points != 2800")
    check(route.bonus.puzzle_ids == [p.id for p in puzzles if p.id not in track_ids], "bonus not in catalog order")
    everything = track_ids + route.bonus.puzzle_ids
    check(sorted(everything) == sorted(by_id) and len(everything) == len(set(everything)),
          "every catalog puzzle must appear exactly once")

    print("validation")
    data = catalog.yaml.safe_load(catalog.ROUTE_FILE.read_text())
    catalog.load_route(puzzles, data=copy.deepcopy(data))

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][0]["puzzles"].append("puzzled-pint/grinch-2020/no-such-puzzle")
    rejects(puzzles, bad, "unknown puzzle path")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][2]["puzzles"].append("puzzled-pint/grinch-2020/a-lusterless-light")
    rejects(puzzles, bad, "duplicate puzzle")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["chapters"][1]["id"] = "a1"
    rejects(puzzles, bad, "duplicate chapter id")

    bad = copy.deepcopy(data)
    b1, b2 = bad["tracks"][1]["chapters"]
    b1["puzzles"] = ["advent/01-badge-trouble/part2"]
    b2["puzzles"] = ["advent/01-badge-trouble"] + b2["puzzles"]
    rejects(puzzles, bad, "part 2 before part 1")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["id"] = "puzzles"
    bad["tracks"][1]["chapters"][0]["puzzles"] = ["advent/01-badge-trouble/part2"]
    bad["tracks"][0]["chapters"][0]["puzzles"].append("advent/01-badge-trouble")
    rejects(puzzles, bad, "duplicate track id")

    with tempfile.TemporaryDirectory() as tmp:
        empty = Path(tmp) / "route.yml"
        empty.write_text("")
        try:
            catalog.load_route(puzzles, empty)
            check(False, "empty route file: expected ValueError")
        except ValueError as e:
            print(f"  ok   empty route file: {e}")
        except Exception as e:
            check(False, f"empty route file: expected ValueError, got {type(e).__name__}: {e}")

    bad = copy.deepcopy(data)
    bad["tracks"].append("oops")
    rejects(puzzles, bad, "non-mapping track")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][0]["puzzles"].append(42)
    rejects(puzzles, bad, "non-string puzzle entry")

    bad = copy.deepcopy(data)
    bad["tracks"] = {"puzzles": bad["tracks"][0]}
    rejects(puzzles, bad, "tracks not a list")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["chapters"][0]["puzzles"].remove("advent/01-badge-trouble")
    rejects(puzzles, bad, "requirement left in bonus")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][0]["puzzles"] = "puzzled-pint/grinch-2020/a-lusterless-light"
    try:
        catalog.load_route(puzzles, data=bad)
        check(False, "puzzles not a list: expected ValueError")
    except ValueError as e:
        check("must be a list" in str(e), f"puzzles not a list: wrong error: {e}")
        print(f"  ok   puzzles not a list: {e}")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["chapters"][0]["puzzles"].remove("advent/01-badge-trouble/part2")
    bad["tracks"][0]["chapters"][0]["puzzles"].append("advent/01-badge-trouble/part2")
    rejects(puzzles, bad, "requirement in another track")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["id"] = "puzzles"
    rejects(puzzles, bad, "duplicate track id, no requirement split")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["chapters"][1]["id"] = "bonus"
    rejects(puzzles, bad, "reserved chapter id 'bonus'")

    for bad_id in ("A1", "a 1"):
        bad = copy.deepcopy(data)
        bad["tracks"][0]["chapters"][0]["id"] = bad_id
        rejects(puzzles, bad, f"invalid chapter id {bad_id!r}")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][1]["story"] = "   "
    rejects(puzzles, bad, "empty story")

    bad = copy.deepcopy(data)
    bad["bonus"]["title"] = ""
    rejects(puzzles, bad, "empty bonus title")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][1]["puzzles"] = []
    rejects(puzzles, bad, "empty chapter puzzles")

    bad = copy.deepcopy(data)
    del bad["tracks"][0]["chapters"][1]["puzzles"]
    rejects(puzzles, bad, "missing chapter puzzles")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapters"][1]["puzzle"] = ["puzzled-pint/grinch-2020/evermean"]
    rejects(puzzles, bad, "unknown chapter key 'puzzle'")

    bad = copy.deepcopy(data)
    bad["tracks"][1]["chapters"] = []
    rejects(puzzles, bad, "track with no chapters")

    bad = copy.deepcopy(data)
    bad["track"] = bad.pop("tracks")
    rejects(puzzles, bad, "unknown top-level key 'track'")

    bad = copy.deepcopy(data)
    bad["tracks"][0]["chapter"] = []
    rejects(puzzles, bad, "unknown track key 'chapter'")

    bad = copy.deepcopy(data)
    bad["bonus"]["puzzles"] = []
    rejects(puzzles, bad, "unknown bonus key 'puzzles'")

    with tempfile.TemporaryDirectory() as tmp:
        broken = Path(tmp) / "route.yml"
        broken.write_text("tracks:\n  - id: puzzles\n    title: [unclosed\n")
        try:
            catalog.load_route(puzzles, broken)
            check(False, "YAML syntax error: expected ValueError")
        except ValueError as e:
            check(str(e).startswith(str(broken)), f"YAML syntax error: message should start with the path: {e}")
            print(f"  ok   YAML syntax error: {str(e).splitlines()[0]}")
        except Exception as e:
            check(False, f"YAML syntax error: expected ValueError, got {type(e).__name__}: {e}")

    print("prereqs")
    pre = catalog.chapter_prereqs(route)
    check(pre["a1"] == [] and pre["b1"] == [], f"a1/b1 prereqs: {pre['a1']}, {pre['b1']}")
    check(pre["a2"] == expected["a1"], f"a2 prereqs: {pre['a2']}")
    check(pre["a3"] == expected["a2"], f"a3 prereqs: {pre['a3']}")
    check(pre["b2"] == expected["b1"], f"b2 prereqs: {pre['b2']}")
    check(sorted(pre["bonus"]) == sorted(track_ids) and len(pre["bonus"]) == 10, f"bonus prereqs: {pre['bonus']}")

    print("titles and story")
    for c in [c for t in route.tracks for c in t.chapters] + [route.bonus]:
        check(bool(c.title.strip()) and bool(c.story.strip()), f"{c.id}: empty title or story")

    print(f"\n{len(failures)} failure(s)" if failures else "\nall route checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
