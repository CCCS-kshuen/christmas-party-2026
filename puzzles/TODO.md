# TODO — Puzzles & coding

Open actions as of 2026-12-16. Plan: `PLAN.md`. This component has no infrastructure and doesn't depend on the CTF.

## Build
- [ ] **Elf Entrance Exam:** write the crossword, puzzle chain and Wordle in `challenges/entrance-exam/` (challenge.yml + `solution/answer.txt` each). I draft, you review.
- [ ] Rebuild the pack after any change: `uv run --with pyyaml,markdown python puzzles/tools/test_pack.py` (builds and tests).

## Decisions needed
- [ ] **Wrap Music** only accepts the official pun "AWREATHA FRANKLIN". To accept "ARETHA" too, change the regex to `AW?REATHA` (the pack accepts whatever the CTFd flag accepts, via `catalog.py`).
- [ ] Prizes for "Best Puzzlers". Game length and stop time (the pack has no timer, so announce when reports are due). The main route is sized for ~3h solo; Bonus breaks ties.
- [ ] How to share the pack: a Teams/SharePoint link to `dist/puzzle-pack.zip` (~40 MB). Test that a colleague can download and open it on a managed laptop.

## Before the party
- [ ] Solo playtest of the main route (10 puzzles): one person, timed; adjust `route.yml` if it's far from ~3h.
- [ ] Review the story text in `puzzles/route.yml` (wording, in-jokes).
- [ ] Open the pack in Edge on a work laptop: no team prompt, two tracks visible, locked chapters show no puzzle names, solving the warm-up opens "The Grinch Files", story text shows, the header score goes up. Type a name in the report box and click *Show report*.
- [ ] Open the pack in Edge and Chrome on a company laptop from a downloaded and unzipped copy. Check PDFs open, an answer gets accepted, hints reveal, and the report copies.
- [ ] Dry run: one colleague solves a couple of puzzles, types their name in the report box and sends the report. Check it with `verify_report.py`.
- [ ] Prepare the game-master sheet: `solution/answers.md` per Puzzled Pint set and `solve.py` output for the coding puzzles. Keep these away from players.

## At the party
- [ ] Share the zip at kick-off. Collect reports at the end (Teams chat or email). Run
      `uv run --with pyyaml python puzzles/tools/verify_report.py reports/*.txt` and announce the winners.

## Optional
- [ ] If the CTF's CTFd is up, also import these challenges there (recursive ctfcli import, part 1s first). Not required.
