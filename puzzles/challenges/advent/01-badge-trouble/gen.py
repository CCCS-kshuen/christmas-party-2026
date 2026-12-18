#!/usr/bin/env python3
"""Generates dist/input.txt for "Badge Trouble at the Bifrost Gate". Deterministic (fixed seed)."""
import random
from pathlib import Path

SEED = 20261224
DAY_START, DAY_END = 6 * 3600, 22 * 3600


def fmt(t: int) -> str:
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"


def main() -> None:
    rng = random.Random(SEED)
    used: set[int] = set()

    def unique_times(n: int, lo: int = DAY_START, hi: int = DAY_END) -> list[int]:
        out: set[int] = set()
        while len(out) < n:
            t = rng.randrange(lo, hi)
            if t not in used and t not in out:
                out.add(t)
        used.update(out)
        return sorted(out)

    badges = rng.sample(range(1000, 10000), 240)
    cloned = rng.choice(badges)
    events: list[tuple[int, int, str]] = []

    for badge in badges:
        sessions = rng.randint(1, 4)
        times = unique_times(2 * sessions)
        for i, t in enumerate(times):
            events.append((t, badge, "IN" if i % 2 == 0 else "OUT"))

    # Krampus's copy of one badge: its own valid-looking sessions, interleaved with the real owner's.
    for t_in, t_out in zip(*[iter(unique_times(6))] * 2):
        events.append((t_in, cloned, "IN"))
        events.append((t_out, cloned, "OUT"))

    events.sort()
    lines = [f"{fmt(t)} elf-{b} {a}" for t, b, a in events]
    out = Path(__file__).parent / "dist" / "input.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out} ({len(lines)} events, cloned badge elf-{cloned})")


if __name__ == "__main__":
    main()
