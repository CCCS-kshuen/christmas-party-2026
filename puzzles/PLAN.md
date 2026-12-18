# Component 2: Puzzles & coding

One of two independent components of [Operation Silent Night](../PLAN.md). Word puzzles, logic puzzles and programming
puzzles, all solved offline. **It needs no server, cluster, gateway or CTFd.** Players open an HTML file in a browser.
Nothing here depends on the CTF component, and nothing in the CTF depends on this.

Status: **32 puzzles (3950 points) ready and tested** in the offline pack, now a chaptered website with two tracks.
The main route is 10 puzzles (about 3h solo, not playtested yet), and Bonus has the other 22. Elf Entrance Exam not built yet.

## Story arc (independent of the CTF)
Krampus has scrambled the North Pole's records. Before the elves can rebuild, HR insists every responder passes the
**Elf Entrance Exam**, then helps Shifty from Elf Security with the coding cases and works through the archive of North Pole puzzles (Puzzled Pint).

## Delivery: offline puzzle pack (primary)
- Build: `uv run --with pyyaml,markdown python puzzles/tools/build_pack.py` → `puzzles/dist/puzzle-pack/` and `puzzle-pack.zip` (~40 MB).
- Share the zip on Teams/SharePoint/email.
- **How to play on Windows:** unzip the zip, open the `puzzle-pack` folder and double-click `index.html`. It opens in Edge.
  No install is needed, and it works offline from `file://`.
- The page is a chaptered website with **two tracks side by side**: **Puzzles** (The Grinch 2020) and **Workshop Coding**.
  Players can work on both at the same time.
- **Unlock rules:**
  - Chapters in a track open in order. Every puzzle in a chapter must be solved to open the next one.
  - The **Bonus** chapter opens when both tracks are done. It has all the remaining puzzles.
  - Part 2s still unlock after their part 1, also inside Bonus.
  - Locked chapters show only their title, "🔒 Finish <previous chapter> to open" and a puzzle count. No puzzle names or story text.
  - The header shows `⭐ <score> pts · Main route <n>/10 · Bonus <m>/22`.
- In the page: read the chapter story, download PDFs/inputs, reveal paid hints, and type answers. There are no teams and
  no name prompt. Case, spaces and punctuation don't matter, and `XMAS{...}` is optional.
- Accents are folded in answers and names (`ü`→`U`, `é`→`E`, so `Jörg` = `Jorg`). Names need at least one Latin letter or digit.
- Progress is saved in the browser (localStorage `xmas-progress`). Progress from earlier test copies of the pack isn't carried over.
- **Answer checking without spoilers:** the page only contains salted SHA-256 hashes of the normalised answers, never the answers themselves.
  Short word answers could in theory be brute-forced from the hash. That's acceptable for a party, and Puzzled Pint answers are public anyway.
- **Scoring without a server:** when done, the player types their name in the report box, clicks *Show report* or *Copy*,
  and sends the report to the game master. Each solve code is made from the player's own answer plus that name, so lines
  copied into a report under a different name fail. One name per report.
- The game master runs `uv run --with pyyaml python puzzles/tools/verify_report.py report1.txt report2.txt ...` to get a
  verified, ranked scoreboard. Hint costs are subtracted, and forged or borrowed codes are flagged. A solve of a puzzle whose
  chapter wasn't open yet is flagged as `<name> solved before its chapter was unlocked`. Its points still count; the warning
  is for the game master. It also flags several names in one report (merged reports; only the first name counts),
  unreadable lines, and a file that is not a v1 report.
  It also flags `claimed score <c> but verified <v>` (e.g. deleted hint lines) and `missing claimed score`.
- Test: `uv run --with pyyaml,markdown python puzzles/tools/test_pack.py`. It builds the pack, runs the page's JavaScript in Node
  against every answer, and checks JS/Python hashes, solve codes and the report verifier (including forged and copied codes).
  It also checks the chapter unlock logic and what locked chapters show.
- Route test: `uv run --with pyyaml,markdown python puzzles/tools/test_route.py`. It checks that `route.yml` loads, every puzzle
  appears exactly once, and bad routes are rejected.
- Report test: `uv run --with pyyaml python puzzles/tools/test_report.py`. It checks `verify_report.py` scoring, the one-name
  rule, broken or mutated reports (problems, never a crash) and that codes are tied to the name.

## Route (about 3 hours solo)

| Track | Chapter | Puzzles | Points | Est. solo time |
|---|---|---|---|---|
| Puzzles | A1 Warm-up | The Grinch: A Lusterless Light | 50 | 10 min |
| Puzzles | A2 The Grinch Files | Who Got What, A Dolorous Din, Evermean, Least of a Feast | 400 | 60–80 min |
| Puzzles | A3 Grinch in a Pinch | Grinch in a Pinch (meta) | 200 | 15–25 min |
| Workshop Coding | B1 Badge Trouble | Badge Trouble Part 1 → Part 2 | 200 | 20–30 min |
| Workshop Coding | B2 Snowflake Cipher | Shifty's Snowflake Cipher Part 1 → Part 2 | 300 | 30–45 min |
| — | Bonus | the other 22 puzzles (other 3 Puzzled Pint sets, Digging-est Dog, Cutting Krampus Off) | 2800 | — |

Main route: 10 puzzles, 1150 points, an estimated 2h15–3h15 solo. **These times are guesses until someone playtests.**
Fast players will finish early; Bonus covers that and breaks ties.

To change the route, edit `puzzles/route.yml`:
- `tracks` → `chapters` → `puzzles`. Each puzzle is its challenge dir relative to `challenges/`, e.g. `advent/01-badge-trouble/part2`.
- Each chapter and the `bonus` have a `title` and a `story` (markdown).
- Anything not listed in a track goes to Bonus automatically (e.g. the Entrance Exam once it's built).
- A part 2 can't be in an earlier chapter or another track than its part 1. Unknown paths, duplicates and duplicate chapter ids are rejected.
- Unknown keys (e.g. `puzzle:` instead of `puzzles:`), empty chapters and YAML syntax errors are rejected too.
- Rebuild and test: `uv run --with pyyaml,markdown python puzzles/tools/test_pack.py` and
  `uv run --with pyyaml,markdown python puzzles/tools/test_route.py`.
- The intro paragraph in `tools/build_pack.py` names the tracks "Puzzles" and "Workshop Coding". Update it if you rename a track.

## Delivery: CTFd (optional bonus)
If the CTF's CTFd is reachable, the same `challenge.yml` files can be imported there too. They're standard ctfcli format with regex
flags accepting the same answers. Import recursively, part 1s before part 2s. This is optional: the pack alone is enough.

## Categories

| Category | Where | Puzzles | Points | Status |
|---|---|---|---|---|
| Elf Entrance Exam | `challenges/entrance-exam/` (to create) | 3 | 300 | Designed, not built |
| Workshop Coding (original puzzles in the style of Advent of Code) | `challenges/advent/` | 6 | 950 | Done, tested |
| Puzzled Pint (4 Christmas sets) | `challenges/puzzled-pint/` | 26 | 3000 | Done, tested |

### Elf Entrance Exam
Three stages, each with an answer:
1. **Cryptic Christmas crossword** (PDF): the highlighted cells spell answer 1.
2. **Puzzle chain** (text/PDF): anagram → emoji rebus → Vigenère, with the Vigenère key taken from the crossword. Gives answer 2.
3. **Christmas Wordle** (one self-contained HTML file): a win reveals an encoded string that decodes to answer 3.
   The Wordle answer isn't in the JS in plain text. Reversing it anyway is an acceptable "hacker's solve".

Each stage is a normal `challenge.yml` plus `solution/answer.txt`; the pack builder picks it up automatically.
Content: I draft it with team in-jokes (gobble, bifrost, shifty, kafka), you review.

### Workshop Coding (`challenges/advent/`)
Three **original** two-part puzzles. Advent of Code's author asks people not to copy or redistribute its puzzle text or inputs,
or make look-alikes, so the story, text, mechanics and inputs are ours.

| Puzzle | Part 1 / Part 2 | Skills |
|---|---|---|
| Badge Trouble at the Bifrost Gate | 100 / 100 | parsing, simulation, sets |
| Shifty's Snowflake Cipher | 150 / 150 | LCG stream cipher, known-plaintext brute force |
| Cutting Krampus Off | 200 / 250 | graph reachability, max-flow / min-cut |

Each has `gen.py` (deterministic input), `dist/input.txt` and `solution/solve.py`. Test: `uv run --with pyyaml python puzzles/challenges/advent/test_answers.py`.

### Puzzled Pint (`challenges/puzzled-pint/`)
Four Christmas-themed sets from https://puzzledpint.org, used as-is under **CC BY-NC-SA 4.0** (free, internal, non-commercial).
The PDFs are unmodified and every puzzle carries attribution, which the pack shows.

| Set | Puzzles | Points |
|---|---|---|
| The Grinch (Dec 2020) | 7 | 800 |
| Christmas in July (Jul 2023) | 7 | 800 |
| The Nightmare Before Christmas (Dec 2018) | 6 | 650 |
| Reason's Greetings (Dec 2014) | 6 | 750 |

Official solutions and `answers.md` are in each set's `solution/` folder and never go into the pack.
Test: `uv run --with pyyaml python puzzles/challenges/puzzled-pint/test_flags.py`.

## Folder layout
```
puzzles/
  PLAN.md  TODO.md
  route.yml          tracks, chapters, story text and bonus for the pack
  challenges/        advent/, puzzled-pint/, entrance-exam/ (to come): challenge.yml + dist/ + solution/
  tools/             catalog.py (loads puzzles, answers + route), build_pack.py, verify_report.py, test_pack.py, test_route.py, test_report.py
  dist/              built pack (generated; rebuild after any change)
```
