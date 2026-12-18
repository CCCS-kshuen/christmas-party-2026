#!/usr/bin/env python3
"""Reference solver. Usage: solve.py <input.txt>  -> prints part 1 and part 2 flags."""
import re
import sys

A, C, M = 1103515245, 12345, 2**31
KNOWN = b"Dear Krampus"


def decrypt(seed: int, data: bytes) -> bytes:
    out, s = bytearray(), seed
    for b in data:
        s = (A * s + C) % M
        out.append(b ^ ((s >> 16) & 0xFF))
    return bytes(out)


def crack(data: bytes) -> int:
    # Keystream bytes we know from the plaintext prefix.
    want = [c ^ p for c, p in zip(data, KNOWN)]
    for seed in range(2**24):
        s = (A * seed + C) % M
        if (s >> 16) & 0xFF != want[0]:
            continue
        if decrypt(seed, data[: len(KNOWN)]) == KNOWN:
            return seed
    raise SystemExit("seed not found")


def flag(text: bytes) -> str:
    return re.search(rb"XMAS\{[^}]+\}", text).group().decode()


if __name__ == "__main__":
    blocks = open(sys.argv[1]).read().strip().split("\n\n")
    msgs = [dict(line.split(": ", 1) for line in b.splitlines()) for b in blocks]
    print(flag(decrypt(int(msgs[0]["seed"]), bytes.fromhex(msgs[0]["message"]))))
    secret = bytes.fromhex(msgs[1]["message"])
    print(flag(decrypt(crack(secret), secret)))
