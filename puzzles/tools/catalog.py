"""Loads every puzzle challenge and its answer. Used by build_pack.py and verify_report.py.

Answer sources, in order:
  1. <challenge dir>/solution/answer.txt   (one accepted answer per line; for new puzzles, e.g. the Entrance Exam)
  2. advent/<NN-slug>/solution/solve.py    (prints the part 1 and part 2 answers)
  3. puzzled-pint/<set>/solution/answers.md (markdown table: | Puzzle | Type | **ANSWER** | Source |)
Every answer is checked against the challenge's own CTFd flag, so the pack and CTFd always agree.

load_route() reads puzzles/route.yml (tracks of chapters that unlock in order; every other puzzle goes to the bonus chapter).
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import yaml

CHALLENGES = Path(__file__).resolve().parent.parent / "challenges"
ROUTE_FILE = CHALLENGES.parent / "route.yml"


@dataclass
class Puzzle:
    id: str
    path: Path
    spec: dict
    answers: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.spec["name"]


def norm(text: str) -> str:
    """Normalises an answer: fold accents (NFKD, drop combining marks), drop an optional XMAS{...} wrapper, uppercase,
    keep only A-Z and 0-9. The page's JS norm in build_pack.py does the same."""
    t = "".join(c for c in unicodedata.normalize("NFKD", text) if unicodedata.category(c) != "Mn")
    t = t.strip()
    m = re.fullmatch(r"(?i)xmas\{(.*)\}", t, re.S)
    if m:
        t = m.group(1)
    return re.sub(r"[^A-Z0-9]", "", t.upper())


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def solve_code(puzzle_id: str, answer: str, team: str) -> str:
    return sha256(f"code|{puzzle_id}|{norm(answer)}|{norm(team)}")[:8]


def flag_accepts(flag, provided: str) -> bool:
    if isinstance(flag, str):
        return flag == provided
    if flag.get("type") == "regex":
        m = re.match(flag["content"], provided, re.IGNORECASE)
        return bool(m) and m.group() == provided
    if flag.get("data") == "case_insensitive":
        return flag["content"].lower() == provided.lower()
    return flag["content"] == provided


def _advent_answers(path: Path) -> list[str]:
    root = path.parent if path.name == "part2" else path
    out = subprocess.run(
        [sys.executable, root / "solution" / "solve.py", root / "dist" / "input.txt"],
        check=True, capture_output=True, text=True,
    ).stdout.split()
    return [out[1] if path.name == "part2" else out[0]]


def _puzzled_pint_answers(path: Path, name: str) -> list[str]:
    table = (path.parent / "solution" / "answers.md").read_text()
    title = name.split(": ", 1)[1]
    for row in table.splitlines():
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0] == title:
            return [cells[2].strip("*")]
    raise LookupError(f"no answer for {name!r} in {path.parent / 'solution/answers.md'}")


def load() -> list[Puzzle]:
    puzzles = []
    for yml in sorted(CHALLENGES.rglob("challenge.yml")):
        path = yml.parent
        rel = path.relative_to(CHALLENGES)
        spec = yaml.safe_load(yml.read_text())
        p = Puzzle(id="--".join(rel.parts), path=path, spec=spec)
        custom = path / "solution" / "answer.txt"
        if custom.exists():
            p.answers = [a for a in custom.read_text().splitlines() if a.strip()]
        elif rel.parts[0] == "advent":
            p.answers = _advent_answers(path)
        elif rel.parts[0] == "puzzled-pint":
            p.answers = _puzzled_pint_answers(path, spec["name"])
        else:
            raise LookupError(f"don't know where the answer for {rel} is (add solution/answer.txt)")
        for a in p.answers:
            if not any(flag_accepts(f, a) for f in spec["flags"]):
                raise ValueError(f"{p.name}: answer {a!r} is not accepted by its own CTFd flag")
        puzzles.append(p)

    names = {p.name: p.id for p in puzzles}
    for p in puzzles:
        for req in p.spec.get("requirements") or []:
            if req not in names:
                raise ValueError(f"{p.name}: unknown requirement {req!r}")
    return puzzles


def requirement_ids(puzzle: Puzzle, puzzles: list[Puzzle]) -> list[str]:
    by_name = {p.name: p.id for p in puzzles}
    return [by_name[r] for r in puzzle.spec.get("requirements") or []]


@dataclass
class Chapter:
    id: str
    title: str
    story: str
    puzzle_ids: list[str] = field(default_factory=list)


@dataclass
class Track:
    id: str
    title: str
    chapters: list[Chapter] = field(default_factory=list)


@dataclass
class Route:
    tracks: list[Track]
    bonus: Chapter


def _text(item: dict, key: str, where: str) -> str:
    value = item.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}: missing or empty {key!r}")
    return value


def _route_id(item: dict, where: str) -> str:
    value = item.get("id")
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9-]+", value):
        raise ValueError(f"{where}: id {value!r} must match [a-z0-9-]+")
    return value


def _mapping(value, where: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected a mapping, got {type(value).__name__}")
    return value


def _list(item: dict, key: str, where: str) -> list:
    value = item.get(key) or []
    if not isinstance(value, list):
        raise ValueError(f"{where}: {key!r} must be a list, got {type(value).__name__}")
    return value


def _keys(item: dict, allowed: tuple[str, ...], where: str) -> None:
    unknown = [k for k in item if k not in allowed]
    if unknown:
        raise ValueError(f"{where}: unknown key(s) {', '.join(map(repr, unknown))}; allowed: {', '.join(allowed)}")


def load_route(puzzles: list[Puzzle], path: Path = ROUTE_FILE, *, data: dict | None = None) -> Route:
    if data is None:
        try:
            data = yaml.safe_load(Path(path).read_text())
        except yaml.YAMLError as e:
            raise ValueError(f"{path}: {e}") from e
    data = _mapping(data, f"{path}")
    _keys(data, ("tracks", "bonus"), f"{path}")
    by_id = {p.id: p for p in puzzles}
    placed: dict[str, tuple[int, int]] = {}
    chapter_ids: set[str] = set()
    tracks = []
    for ti, t in enumerate(_list(data, "tracks", f"{path}")):
        t = _mapping(t, f"{path}: track {ti + 1}")
        tid = _route_id(t, f"{path}: track")
        if any(tr.id == tid for tr in tracks):
            raise ValueError(f"{path}: track {tid}: duplicate track id {tid!r}")
        _keys(t, ("id", "title", "chapters"), f"{path}: track {tid}")
        track = Track(id=tid, title=_text(t, "title", f"{path}: track {tid}"))
        chapters = _list(t, "chapters", f"{path}: track {tid}")
        if not chapters:
            raise ValueError(f"{path}: track {tid}: missing or empty 'chapters'")
        for n, c in enumerate(chapters):
            c = _mapping(c, f"{path}: track {tid} chapter {n + 1}")
            cid = _route_id(c, f"{path}: track {tid} chapter")
            where = f"{path}: chapter {cid}"
            if cid == "bonus" or cid in chapter_ids:
                raise ValueError(f"{where}: duplicate or reserved chapter id {cid!r}")
            chapter_ids.add(cid)
            _keys(c, ("id", "title", "story", "puzzles"), where)
            chapter = Chapter(id=cid, title=_text(c, "title", where), story=_text(c, "story", where))
            entries = _list(c, "puzzles", where)
            if not entries:
                raise ValueError(f"{where}: missing or empty 'puzzles'")
            for rel in entries:
                if not isinstance(rel, str):
                    raise ValueError(f"{where}: puzzle entry {rel!r} must be a string")
                pid = "--".join(Path(rel).parts)
                if pid not in by_id:
                    raise ValueError(f"{where}: unknown puzzle {rel!r}")
                if pid in placed:
                    raise ValueError(f"{where}: puzzle {rel!r} is listed twice")
                placed[pid] = (ti, n)
                chapter.puzzle_ids.append(pid)
            track.chapters.append(chapter)
        tracks.append(track)

    for pid, (ti, n) in placed.items():
        for req in requirement_ids(by_id[pid], puzzles):
            if req not in placed or placed[req][0] != ti or placed[req][1] > n:
                raise ValueError(f"{path}: {by_id[pid].name} needs {by_id[req].name} in the same or an earlier chapter of track {tracks[ti].id}")

    b = _mapping(data.get("bonus") or {}, f"{path}: bonus")
    _keys(b, ("title", "story"), f"{path}: bonus")
    bonus = Chapter(id="bonus", title=_text(b, "title", f"{path}: bonus"), story=_text(b, "story", f"{path}: bonus"),
                    puzzle_ids=[p.id for p in puzzles if p.id not in placed])
    return Route(tracks=tracks, bonus=bonus)


def chapter_prereqs(route: Route) -> dict[str, list[str]]:
    prereqs = {}
    for t in route.tracks:
        prev: list[str] = []
        for c in t.chapters:
            prereqs[c.id] = list(prev)
            prev = c.puzzle_ids
    prereqs[route.bonus.id] = [i for t in route.tracks for c in t.chapters for i in c.puzzle_ids]
    return prereqs
