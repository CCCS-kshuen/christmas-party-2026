# Puzzled Pint – Christmas puzzle sets

Four Christmas-themed puzzle sets from [Puzzled Pint](https://puzzledpint.org), a free monthly
puzzle event. Each puzzle is a standalone CTFd challenge. Players download the original PDF,
solve it, and submit the answer.

## License and attribution

All puzzles, solutions and hints are © their Puzzled Pint authors and licensed under
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) (see the
[Puzzled Pint charter](https://puzzledpint.org/about/charter/)). We use them for a free,
internal, non-commercial party:

- The PDFs are the unmodified originals from the Puzzled Pint archive.
- Every challenge credits Puzzled Pint in its `author`, `attribution` and `description`, and links
  to the original set page.
- Hints in CTFd are short rewrites of the published hints and solutions.

| Set | Original | Authors (from the set page) |
|---|---|---|
| The Grinch (Dec 2020) | https://puzzledpint.org/archive-puzzles/december-2020/ | Jimmy Chang & Chelsea Cullen (Los Angeles) |
| Christmas in July (Jul 2023) | https://puzzledpint.org/events/july-2023/ | Andria & John Lewis (Toronto) |
| The Nightmare Before Christmas (Dec 2018) | https://puzzledpint.org/archive-puzzles/puzzles-december-2018/ | Leanna Lewis (Sydney), ed. Jen Dumont |
| Reason's Greetings (Dec 2014) | https://puzzledpint.org/archive-puzzles/puzzles-december-2014/ | Puzzled Pint organizers from Portland, Chicago and the Bay Area |

## Layout

```
<set>/<puzzle>/challenge.yml   # ctfcli spec
<set>/<puzzle>/dist/*.pdf      # player files: puzzle PDF plus shared handouts (code sheet, intro, answer sheet, ...)
<set>/solution/                # official solutions/hints + answers.md. SPOILERS, never upload.
test_flags.py                  # flag/file validation
```

Shared handouts are copied into every puzzle that uses them:
- The Grinch: `CodeSheet-201912.pdf` and `Intro_-_The_Grinch.pdf` on every puzzle, plus the answer sheet on the meta.
- Christmas in July: `Code_Sheet.pdf` and `Puzzling_Basics.pdf` on every puzzle, `NonogramInstructions_ChristmasInJuly.pdf` on Wrap Music, and the answer sheet on the meta.
- Nightmare Before Christmas: the meta also has the answer sheet and the location puzzle (its flavor text refers to the holiday doors).

## Flags

Each challenge has one case-insensitive regex flag built from the official answer. Players can
submit the bare answer (`home alone`) or wrap it (`XMAS{HOME ALONE}`). Case, spaces, `_` and `-`
between words, and apostrophes (`'Tis`, `Valentine's`) don't matter.

Validate with:

```
uv run --with pyyaml python puzzles/challenges/puzzled-pint/test_flags.py
```

## Points

Location puzzle 50, main puzzle 100, meta 200, bonus 150. Hint cost is 25% of the value (rounded).
None of the challenges have prerequisites. Metas are open from the start, but you need the other answers in the set to solve them.

| Set | Challenge | Type | Points | Hint |
|---|---|---|---|---|
| The Grinch | The Grinch: A Lusterless Light | location | 50 | 13 |
| The Grinch | The Grinch: Who Got What | main | 100 | 25 |
| The Grinch | The Grinch: A Dolorous Din | main | 100 | 25 |
| The Grinch | The Grinch: Evermean | main | 100 | 25 |
| The Grinch | The Grinch: Least of a Feast | main | 100 | 25 |
| The Grinch | The Grinch: Grinch in a Pinch | meta | 200 | 50 |
| The Grinch | The Grinch: The Digging-est Dog | bonus (spoils main set) | 150 | 38 |
| Christmas in July | Christmas in July: From the Desk of Ol' St. Nick | location | 50 | 13 |
| Christmas in July | Christmas in July: Christmas Movie Magic | main | 100 | 25 |
| Christmas in July | Christmas in July: Naughty or Nice? | main | 100 | 25 |
| Christmas in July | Christmas in July: Tidying the Workshop | main | 100 | 25 |
| Christmas in July | Christmas in July: Wrap Music | main | 100 | 25 |
| Christmas in July | Christmas in July: The 12 Days of Christmas | meta | 200 | 50 |
| Christmas in July | Christmas in July: Beach Day | bonus | 150 | 38 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Holiday Doors | location | 50 | 13 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Making Christmas | main | 100 | 25 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Mayor's Christmas Countdown | main | 100 | 25 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Oogie Boogie's Gamble | main | 100 | 25 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Sally's Patchwork | main | 100 | 25 |
| Nightmare Before Christmas | The Nightmare Before Christmas: Spiral Hill | meta | 200 | 50 |
| Reason's Greetings | Reason's Greetings: Elf Adventures | main | 100 | 25 |
| Reason's Greetings | Reason's Greetings: Make It Snow! | main | 100 | – |
| Reason's Greetings | Reason's Greetings: Solstice | main | 100 | 25 |
| Reason's Greetings | Reason's Greetings: Yule Log | main | 100 | – |
| Reason's Greetings | Reason's Greetings: A Gift for My True Love | meta | 200 | 50 |
| Reason's Greetings | Reason's Greetings: Spin the Dreidels | bonus | 150 | – |

**Total: 26 challenges, 3000 points** (Grinch 800, Christmas in July 800, Nightmare 650, Reason's Greetings 750).

## Skipped

- **Reason's Greetings – Gift Exchange (location puzzle).** The set page says its location puzzles "lead people to bars". Only the solution PDF is published (no player PDF), and it has no single universal answer. The solution is kept in `reasons-greetings-2014/solution/` for reference only.
- **The Grinch – Meta-Meta "My Hope For 2021"** (`MetaMeta_-_2020.pdf`) and **Nightmare Before Christmas – Bonus "Analogies"** (`04_Dec2018_BonusMetaMeta.pdf`). Both are year-long meta-metas that need the meta answers from the other months.
- **The Grinch – Intro (Not a Puzzle!)** is not a challenge. It is attached to the Grinch puzzles as a handout.
- `All_Puzzles_*` bundles and the separate answer sheets are not challenges. Answer sheets are attached to the metas.
