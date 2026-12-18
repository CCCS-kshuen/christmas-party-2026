# Workshop Coding: Advent-style programming puzzles

Three **original** two-part programming puzzles in the spirit of Advent of Code, set in our
"Operation Silent Night" story. Each part is its own CTFd challenge, and part 2 unlocks once part 1 is solved.

**Why original, not copied from Advent of Code:** Advent of Code's author asks people not to copy or redistribute its puzzle
text or inputs, or to make something that looks like or is named like Advent of Code
(https://adventofcode.com/2025/about, "Can I copy/redistribute part of Advent of Code?"). So the story, text, mechanics
and inputs here are all ours, and the category is "Workshop Coding", not anything AoC-like.
It's fine to point players to adventofcode.com afterwards.

| # | Puzzle | Part 1 | Part 2 | Skills |
|---|---|---|---|---|
| 1 | Badge Trouble at the Bifrost Gate | 100 | 100 | parsing, simulation, sets |
| 2 | Shifty's Snowflake Cipher | 150 | 150 | LCG stream cipher, known-plaintext brute force |
| 3 | Cutting Krampus Off | 200 | 250 | graph reachability, max-flow / min-cut |

Total: 950 points.

## Layout

```
NN-<slug>/
  challenge.yml          part 1 (has the input file)
  part2/challenge.yml    part 2 (same input, requires part 1)
  gen.py                 regenerates dist/input.txt (fixed seed, deterministic)
  dist/input.txt         the player input (one shared input for all teams)
  solution/solve.py      reference solver: prints the part 1 and part 2 answers
```

## Checking

```
uv run --with pyyaml python puzzles/challenges/advent/test_answers.py
```
For each puzzle, this checks that `gen.py` reproduces the input byte for byte, and that the solver's answers are accepted by
the flags using CTFd's matching rules, both with and without the `XMAS{...}` wrapper. It also checks that wrong answers
are rejected.

If you change a generator's seed or logic, re-run `gen.py`, put the new answers from `solve.py` into the flags,
and re-run the test.

## Notes

- Answers are shared between teams (one input). Numeric answers are large enough that guessing isn't practical.
- Puzzle 2's brute force takes about 0.5 s in Python with the early-reject trick, and a few seconds for the full 2^24 range.
- Puzzle 3's example cut (cost 9) was checked by brute force over every subset of rules.
