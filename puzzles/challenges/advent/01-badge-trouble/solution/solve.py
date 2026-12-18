#!/usr/bin/env python3
"""Reference solver. Usage: solve.py <input.txt>  -> prints part 1 and part 2 answers."""
import sys
from collections import Counter


def parse(text: str):
    for line in text.split("\n"):
        if not line.strip():
            continue
        ts, badge, action = line.split()
        h, m, s = map(int, ts.split(":"))
        yield h * 3600 + m * 60 + s, int(badge.removeprefix("elf-")), action


def part1(events) -> int:
    occupancy, best, best_t = 0, 0, 0
    for t, _, action in events:
        occupancy += 1 if action == "IN" else -1
        if occupancy > best:
            best, best_t = occupancy, t
    return best * best_t


def part2(events) -> int:
    inside: set[int] = set()
    errors: Counter[int] = Counter()
    for _, badge, action in events:
        if (action == "IN") == (badge in inside):
            errors[badge] += 1
        if action == "IN":
            inside.add(badge)
        else:
            inside.discard(badge)
    assert len(errors) == 1, f"expected exactly one suspicious badge, got {errors}"
    badge, count = errors.most_common(1)[0]
    return badge * count


if __name__ == "__main__":
    events = list(parse(open(sys.argv[1]).read()))
    print(part1(events))
    print(part2(events))
