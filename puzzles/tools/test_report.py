#!/usr/bin/env python3
"""Tests for verify_report.py (the game master's report checker).

1. A valid in-order report scores the sum of its puzzle values minus hint costs, with no problems.
2. Only the first name line counts; solves before the name line or after a second one don't count.
3. Broken lines, a missing or wrong header and random mutations are reported as problems, never a crash.
4. Keys are case-insensitive, codes are compared lower-cased, and CRLF, tabs and non-breaking spaces work.
5. Warnings are deterministic and fire for the right chapters; duplicates count once; codes are tied to the name.
6. A claimed score that differs from the verified one (or is missing) is a problem; BOM, UTF-16 and cp1252 files work.

Run: uv run --with pyyaml python puzzles/tools/test_report.py
"""
from __future__ import annotations

import os
import random
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import catalog  # noqa: E402
import verify_report  # noqa: E402

failures: list[str] = []
HEADER = "XMAS PUZZLE REPORT v1"
WARN = "solved before its chapter was unlocked"


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print("  FAIL " + msg)


def main() -> int:
    puzzles = catalog.load()
    by_id = {p.id: p for p in puzzles}
    route = catalog.load_route(puzzles)
    ch = {c.id: c.puzzle_ids for t in route.tracks for c in t.chapters}
    ch["bonus"] = route.bonus.puzzle_ids
    track = [i for t in route.tracks for c in t.chapters for i in c.puzzle_ids]
    value = lambda ids: sum(int(by_id[i].spec["value"]) for i in ids)  # noqa: E731

    def code(pid: str, name: str = "Rudolph") -> str:
        return catalog.solve_code(pid, by_id[pid].answers[0], name)

    def solved(ids: list[str], name: str = "Rudolph") -> list[str]:
        return [f"solved {i} {code(i, name)}" for i in ids]

    def report(lines: list[str], name: str = "Rudolph", header: str | None = HEADER) -> str:
        # The claimed score is the verified score of the same report, like the page would claim. The score itself is
        # checked against value(...) in each test.
        text = "\n".join(([header] if header is not None else []) + [f"team: {name}"] + lines)
        claimed = verify_report.verify(text, by_id, route)[1]
        return "\n".join(([header] if header is not None else []) + [f"team: {name}", f"claimed-score: {claimed}"] + lines)

    def verify(text: str) -> tuple[str, int, list[str]]:
        try:
            return verify_report.verify(text, by_id, route)
        except Exception as e:  # noqa: BLE001
            check(False, f"verify raised {type(e).__name__}: {e} on {text[:80]!r}")
            return "?", 0, ["<crash>"]

    hinted = next(i for i in ch["b1"] + ch["bonus"] if by_id[i].spec.get("hints")
                  and isinstance(by_id[i].spec["hints"][0], dict) and by_id[i].spec["hints"][0].get("cost"))
    hint_cost = int(by_id[hinted].spec["hints"][0]["cost"])

    print("main path")
    in_order = ch["a1"] + ch["a2"]
    got = verify(report(solved(in_order + [hinted]) + [f"hint {hinted} 0"]))
    check(got == ("Rudolph", value(in_order + [hinted]) - hint_cost, []), f"valid report: {got}")

    print("AC7.1 one name per report")
    merged = report(solved(in_order)) + "\n" + report(solved(ch["b1"], "Grinch"), "Grinch")
    got = verify(merged)
    check(got == ("Rudolph", value(in_order), ["several names in one report"]), f"merged report: {got}")
    early = "\n".join([HEADER] + solved(ch["a1"]) + ["team: Rudolph"] + solved(ch["b1"]))
    got = verify(early)
    check(got[1] == value(ch["b1"]), f"solve before name line counted: {got}")
    check("solved before name line" in got[2], f"solve before name line not flagged: {got}")

    print("AC7.2 unreadable lines and headers")
    base = solved(ch["b1"])
    cases = {
        "hint ordinal": (f"hint {hinted} 1st", 6),
        "hint no index": (f"hint {hinted}", 6),
        "hint too many": (f"hint {hinted} 0 0", 6),
        "solved no code": (f"solved {ch['b1'][0]}", 6),
        "garbage": ("hello world " + "x" * 60, 6),
    }
    for label, (line, n) in cases.items():
        got = verify(report(base + [line]))
        check(got[1] == value(ch["b1"]), f"{label}: score {got[1]}")
        check(got[2] == [f"unreadable line {n}: {line.strip()[:40]}"], f"{label}: problems {got[2]}")
    got = verify(report(base, header=None))
    check(got[1:] == (value(ch["b1"]), ["not a v1 report"]), f"missing header: {got}")
    got = verify(report(base, header="XMAS PUZZLE REPORT v2"))
    check(got[1] == value(ch["b1"]) and "not a v1 report" in got[2], f"wrong version: {got}")
    got = verify("\n\n  " + report(base) + "\n\n")
    check(got[1:] == (value(ch["b1"]), []), f"blank lines: {got}")
    for text in ["", "\n\n", "x", "team:", "solved", "hint", "\x00\xff", "team: \nsolved a b c d"]:
        verify(text)

    rng = random.Random(2026)
    valid = report(solved(in_order + ch["b1"] + [hinted]) + [f"hint {hinted} 0", f"hint {hinted} 1"]).splitlines()
    alphabet = "abcXYZ019 :\t\r\u00a0-_{}\x00é\n"
    for _ in range(500):
        lines = list(valid)
        for _ in range(rng.randint(1, 4)):
            i = rng.randrange(len(lines))
            s = lines[i]
            op = rng.randrange(7)
            if op == 0 and s:
                j = rng.randrange(len(s))
                lines[i] = s[:j] + s[j + 1:]
            elif op == 1:
                j = rng.randint(0, len(s))
                lines[i] = s[:j] + "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 5))) + s[j:]
            elif op == 2:
                parts = s.split()
                rng.shuffle(parts)
                lines[i] = " ".join(parts)
            elif op == 3:
                lines.insert(i, s)
            elif op == 4:
                lines[i] = s[:rng.randint(0, len(s))]
            elif op == 5:
                lines[i] = s.upper() if rng.random() < 0.5 else s.swapcase()
            else:
                del lines[i]
                if not lines:
                    lines = [""]
        verify("\n".join(lines))

    print("AC7.3 case and whitespace variants")
    canonical = report(solved(ch["a1"] + ch["b1"] + [hinted]) + [f"hint {hinted} 0"])
    want = verify(canonical)
    variants = {
        "Solved": canonical.replace("solved ", "Solved "),
        "SOLVED": canonical.replace("solved ", "SOLVED "),
        "TEAM:": canonical.replace("team:", "TEAM:"),
        "Hint": canonical.replace("hint ", "Hint "),
        "Claimed-Score": canonical.replace("claimed-score:", "Claimed-Score:"),
        "upper-case codes": "\n".join(" ".join(ln.split()[:2] + [ln.split()[2].upper()]) if ln.startswith("solved") else ln
                                      for ln in canonical.splitlines()),
        "CRLF": canonical.replace("\n", "\r\n"),
        "tabs": canonical.replace(" ", "\t"),
        "nbsp": canonical.replace("solved ", "solved\u00a0"),
        "indent": "\n".join("  " + ln + "  " for ln in canonical.splitlines()),
    }
    for label, text in variants.items():
        got = verify(text)
        check(got == want, f"{label}: {got} != {want}")

    print("AC7.4 determinism")
    part2s = [i for i in by_id if i.endswith("--part2")]
    text = report(solved([i for i in track if not i.startswith("advent")] + part2s))
    outs = []
    for seed in ("1", "2", "3"):
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "verify_report.py")], input=text,
                           capture_output=True, text=True, env={**os.environ, "PYTHONHASHSEED": seed})
        check(r.returncode == 0, f"verify_report.py exit {r.returncode}: {r.stderr[-300:]}")
        outs.append(r.stdout)
    check(outs[0].count("solved without its prerequisite") >= 2, f"test report should warn several times: {outs[0]}")
    check(len(set(outs)) == 1, "output differs between PYTHONHASHSEED values:\n" + "\n".join(outs))

    print("AC7.4 chapter warnings")

    def warned(ids: list[str]) -> list[str]:
        return sorted(x[: -len(WARN) - 1] for x in verify(report(solved(ids)))[2] if x.endswith(WARN))

    names = lambda ids: sorted(by_id[i].name for i in ids)  # noqa: E731
    for c, prev in {"a2": "a1", "a3": "a2", "b2": "b1"}.items():
        for missing in ch[prev]:
            got = [n for n in warned([i for i in track if i != missing]) if n in names(ch[c])]
            check(got == names(ch[c]), f"{c} with {missing} missing: warned {got}")
    for missing in track:
        got = [n for n in warned([i for i in track if i != missing] + ch["bonus"]) if n in names(ch["bonus"])]
        check(got == names(ch["bonus"]), f"bonus with {missing} missing: warned {got}")
    first = set(names(ch["a1"] + ch["b1"]))
    for _ in range(100):
        ids = rng.sample(list(by_id), rng.randint(0, len(by_id)))
        bad = first & set(warned(ids))
        check(not bad, f"a1/b1 puzzle warned: {bad}")

    print("AC7.4 duplicates and names")
    got = verify(report(solved([hinted]) + [f"hint {hinted} 0"] * 3))
    check(got[1] == value([hinted]) - hint_cost, f"duplicate hints: {got}")
    got = verify(report(solved(ch["b1"]) * 3))
    check(got[1:] == (value(ch["b1"]), []), f"duplicate solves: {got}")
    got = verify(report(solved(ch["a1"], "Rudolph"), "Grinch"))
    check(got[1] == 0 and any("BAD CODE" in x for x in got[2]), f"code for another name: {got}")

    print("F1 claimed score")
    honest = report(solved(in_order + [hinted]) + [f"hint {hinted} 0"])
    verified = value(in_order + [hinted]) - hint_cost
    check(f"claimed-score: {verified}" in honest, f"fixture claims the wrong score: {honest[:120]!r}")
    check(verify(honest) == ("Rudolph", verified, []), f"honest claim: {verify(honest)}")
    no_hints = "\n".join(ln for ln in honest.splitlines() if not ln.startswith("hint "))
    got = verify(no_hints)
    check(got[1:] == (verified + hint_cost, [f"claimed score {verified} but verified {verified + hint_cost}"]), f"deleted hint lines: {got}")
    got = verify(honest.replace(f"claimed-score: {verified}", "claimed-score: 99999"))
    check(got[1:] == (verified, [f"claimed score 99999 but verified {verified}"]), f"inflated claim: {got}")
    for label, text in {"missing": "\n".join(ln for ln in honest.splitlines() if not ln.startswith("claimed-score")),
                        "empty": honest.replace(f"claimed-score: {verified}", "claimed-score:"),
                        "words": honest.replace(f"claimed-score: {verified}", "claimed-score: lots"),
                        "float": honest.replace(f"claimed-score: {verified}", f"claimed-score: {verified}.0")}.items():
        got = verify(text)
        check(got[1:] == (verified, ["missing claimed score"]), f"{label} claimed score: {got}")
    got = verify(honest.replace(f"claimed-score: {verified}", f"Claimed-Score:\t{verified} "))
    check(got[1:] == (verified, []), f"claimed score with tab and case: {got}")

    print("F4 BOM and encodings")
    got = verify("\ufeff" + honest)
    check(got == ("Rudolph", verified, []), f"leading BOM: {got}")
    jorg = report(solved(in_order + [hinted], "Jörg") + [f"hint {hinted} 0"], "Jörg")
    want_out = f"1. Jörg: {verified} pts\n"
    tmp = Path(tempfile.mkdtemp(prefix="test_report_"))
    files = {"plain": jorg.encode("utf-8"), "utf-8-bom": b"\xef\xbb\xbf" + jorg.encode("utf-8"),
             "utf-16-le-bom": b"\xff\xfe" + jorg.replace("\n", "\r\n").encode("utf-16-le"),
             "utf-16-be-bom": b"\xfe\xff" + jorg.encode("utf-16-be"), "cp1252": jorg.encode("cp1252")}
    for label, data in files.items():
        f = tmp / f"{label}.txt"
        f.write_bytes(data)
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "verify_report.py"), str(f)], capture_output=True,
                           env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        out = r.stdout.decode("utf-8", "replace")
        check(r.returncode == 0 and out == want_out, f"{label} file: exit {r.returncode} {out!r} {r.stderr.decode('utf-8', 'replace')[-300:]}")
    r = subprocess.run([sys.executable, str(Path(__file__).parent / "verify_report.py")], input=b"\xef\xbb\xbf" + jorg.encode("utf-8"),
                       capture_output=True, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    check(r.returncode == 0 and r.stdout.decode("utf-8", "replace") == want_out, f"BOM on stdin: {r.stdout!r} {r.stderr[-300:]!r}")

    print(f"\n{len(failures)} failure(s)" if failures else "\nall report checks passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
