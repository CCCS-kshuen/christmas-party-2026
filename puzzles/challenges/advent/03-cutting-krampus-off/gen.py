#!/usr/bin/env python3
"""Generates dist/input.txt for "Cutting Krampus Off". Deterministic (fixed seed)."""
import random
from pathlib import Path

SEED = 2512


def main() -> None:
    rng = random.Random(SEED)
    group = lambda prefix, n: [f"{prefix}-{i:02d}" for i in rng.sample(range(1, 100), n)]
    ws, kafka, bifrost, toy = group("elf-ws", 45), group("kafka", 10), group("bifrost", 6), group("toy-api", 12)
    gobble, db, hr = group("gobble", 8), group("db", 8), group("hr", 14)
    edges: dict[tuple[str, str], int] = {}

    def link(srcs, dsts, per_src, lo=1, hi=99):
        for s in srcs:
            for d in rng.sample(dsts, min(per_src, len(dsts))):
                if s != d:
                    edges.setdefault((s, d), rng.randint(lo, hi))

    link(["krampus-laptop"], ws, 6, 40, 99)
    link(ws, ws, 1)
    link(ws, kafka + bifrost + toy, 2)
    link(kafka + bifrost + toy, gobble + db, 2)
    link(kafka, kafka + toy, 1)
    link(gobble + db, ["sleigh-ctl"], 1, 5, 60)
    link(gobble, db, 1)
    link(db, ws, 1)
    # HR's segment can talk *out* to the rest, but nothing reachable talks *in* to HR.
    link(hr, hr, 2)
    link(hr, ws + kafka + db, 1)
    link(["sleigh-ctl"], db, 2)

    lines = [f"{s} -> {d} cost={c}" for (s, d), c in edges.items()]
    rng.shuffle(lines)
    out = Path(__file__).parent / "dist" / "input.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out} ({len(lines)} rules)")


if __name__ == "__main__":
    main()
