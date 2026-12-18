#!/usr/bin/env python3
"""Generates dist/input.txt for "Shifty's Snowflake Cipher". Deterministic (fixed seed)."""
import random
from pathlib import Path

SEED = 1224
FLAG1 = "XMAS{sh1fty_s4ys_n3v3r_r0ll_y0ur_0wn_crypt0}"
FLAG2_TEMPLATE = "XMAS{{kr4mpus_s33d_{seed:06x}_cr4ck3d}}"

MEMO = (
    "MEMO from Shifty, Elf Security.\n"
    "Good work, you decrypted this. Your flag: {flag}\n"
    "Bad news: Krampus stole the Snowflake Cipher and uses it for his own notes.\n"
    "He's lazy, so his seeds are always smaller than 16777216 (2^24),\n"
    "and he starts every single note with the words 'Dear Krampus'.\n"
    "The second message in your input is one of his. Crack it.\n"
)
KRAMPUS_NOTE = (
    "Dear Krampus, note to self:\n"
    "Phase 2 is go. The elves will never break my seed.\n"
    "Launch code for the sleigh override: {flag}\n"
    "Remember to buy more coal.\n"
)


def keystream(seed: int):
    s = seed
    while True:
        s = (1103515245 * s + 12345) % 2**31
        yield (s >> 16) & 0xFF


def encrypt(seed: int, text: str) -> str:
    return bytes(b ^ k for b, k in zip(text.encode(), keystream(seed))).hex()


def main() -> None:
    rng = random.Random(SEED)
    elf_seed = 20261224
    krampus_seed = rng.randrange(2**20, 2**24)
    lines = [
        f"seed: {elf_seed}",
        f"message: {encrypt(elf_seed, MEMO.format(flag=FLAG1))}",
        "",
        "seed: ?",
        f"message: {encrypt(krampus_seed, KRAMPUS_NOTE.format(flag=FLAG2_TEMPLATE.format(seed=krampus_seed)))}",
    ]
    out = Path(__file__).parent / "dist" / "input.txt"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(f"wrote {out} (krampus seed {krampus_seed})")


if __name__ == "__main__":
    main()
