#!/usr/bin/env python3
"""End-to-end test for the offline puzzle pack.

1. Builds the pack.
2. Runs the page's own JavaScript in Node and checks, for every puzzle, that the real answer (plain, lower-case,
   XMAS{...}-wrapped) is accepted and wrong answers are rejected, and that JS and Python agree on SHA-256,
   normalisation and solve codes.
3. Builds a report like a player would and checks verify_report.py scores it correctly, including hint costs,
   a forged code, and a code made under another player's name.
4. Checks the embedded route and chapter unlock logic in Node (empty state, progression, bonus, part 2s), and that
   the JS chapterOpen matches Python's catalog.chapter_prereqs for random solved sets.
5. Checks the page's view model view(state): chapter status, locked chapters hiding puzzle names and story,
   locked reasons, the header summary, bonus puzzle order and the bonus "done" status.
6. Checks the player flow with a fake localStorage: no team prompt, a solve stores the normalised answer under
   xmas-progress, broken stored state loads without throwing, report(name) only works with a name and makes codes
   that verify_report.py accepts for that name only, the Copy fallback (clipboard, then execCommand), and the
   report box (name input, "Enter your name first", "Please use Latin letters or digits in your name") through a
   minimal DOM stub, and that the page's claimed score always matches verify_report.py's score.
7. Accent folding: JS and Python norm agree on accented names and answers (Jörg == Jorg, Müller != Möller), accented
   answers are accepted, and ASCII answers keep their old normalisation and hashes.

Run: uv run --with pyyaml,markdown python puzzles/tools/test_pack.py
"""
from __future__ import annotations

import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_pack  # noqa: E402
import catalog  # noqa: E402
import verify_report  # noqa: E402

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print("  FAIL " + msg)


def main() -> int:
    pack = build_pack.build()
    puzzles = catalog.load()
    html = (pack / "index.html").read_text()
    script = re.search(r"<script>(.*)</script>", html, re.S).group(1)

    for p in puzzles:
        for f in p.spec.get("files") or []:
            check((pack / "files" / p.id / Path(f).name).exists(), f"{p.name}: file {f} missing from pack")
        check(not any("solution" in f for f in p.spec.get("files") or []), f"{p.name}: solution file in pack")

    cases = {p.id: p.answers for p in puzzles}
    probe = ["", "abc", "XMAS{x}", "Ünïcödé ❄", "a" * 200, "Jörg", "Jorg", "Müller", "Möller", "Zoë", "Zoé", "Ångström",
             "ﬁnal", "xmas{Crème Brûlée}", "Ｆｕｌｌｗｉｄｔｈ", "Łukasz", "Straße", "Ольга", "李明", "Γιώργος"]
    names = ["Jörg Müller", "Jörg Möller", "Jorg Muller", "Zoë", "Ümit", "Ada"]
    accent = {"A": "Á", "E": "É", "I": "Ï", "O": "Ö", "U": "Ü", "N": "Ñ", "C": "Ç"}
    accented = {pid: "".join(accent.get(ch, ch) for ch in ans[0]) for pid, ans in cases.items()}
    node_test = script + f"""
const CASES = {json.dumps(cases)}, PROBE = {json.dumps(probe)}, NAMES = {json.dumps(names)}, ACCENTED = {json.dumps(accented)};
const out = {{accept: {{}}, reject: {{}}, sha: PROBE.map(sha256), norm: PROBE.map(norm), codes: {{}}, nameCodes: {{}}, accented: {{}}}};
for (const p of PUZZLES) {{
  const ans = CASES[p.id];
  out.accept[p.id] = ans.every(a => check(p, a) && check(p, a.toLowerCase()) && check(p, /^xmas\\{{/i.test(a) ? a : "XMAS{{" + a + "}}") && check(p, " " + a + " "));
  out.reject[p.id] = ["", "XMAS{{wrong}}", ans[0] + "X", ans[0].slice(0, -1)].every(w => !check(p, w));
  out.codes[p.id] = solveCode(p.id, ans[0], "Team Rudolph");
  out.nameCodes[p.id] = NAMES.map(n => solveCode(p.id, ans[0], n));
  out.accented[p.id] = check(p, ACCENTED[p.id]);
}}
console.log(JSON.stringify(out));
"""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
        fh.write("var module = {};\n" + node_test)
    res = json.loads(subprocess.run(["node", fh.name], check=True, capture_output=True, text=True).stdout)

    for p in puzzles:
        check(res["accept"][p.id], f"{p.name}: JS rejects the real answer")
        check(res["reject"][p.id], f"{p.name}: JS accepts a wrong answer")
        check(res["codes"][p.id] == catalog.solve_code(p.id, p.answers[0], "Team Rudolph"), f"{p.name}: JS/Python solve codes differ")
    check(res["sha"] == [catalog.sha256(x) for x in probe], "JS and Python SHA-256 differ")
    check(res["norm"] == [catalog.norm(x) for x in probe], "JS and Python normalisation differ")
    want = {"Jörg": "JORG", "Müller": "MULLER", "Möller": "MOLLER", "Zoë": "ZOE", "Zoé": "ZOE", "Ångström": "ANGSTROM",
            "ﬁnal": "FINAL", "xmas{Crème Brûlée}": "CREMEBRULEE", "Ｆｕｌｌｗｉｄｔｈ": "FULLWIDTH", "Ünïcödé ❄": "UNICODE", "Ольга": ""}
    got = {x: catalog.norm(x) for x in want}
    check(got == want, f"accent folding: Python norm gives {got}")
    js_norm = dict(zip(probe, res["norm"]))
    check(js_norm["Jörg"] == js_norm["Jorg"] == "JORG" and js_norm["Müller"] != js_norm["Möller"], f"accent folding: JS norm gives {js_norm}")
    for p in puzzles:
        check(res["nameCodes"][p.id] == [catalog.solve_code(p.id, p.answers[0], n) for n in names], f"{p.name}: JS/Python solve codes differ for accented names")
        jm, jo, ascii_jm = res["nameCodes"][p.id][:3]
        check(jm != jo and jm == ascii_jm, f"{p.name}: Müller/Möller codes {jm} {jo} {ascii_jm}")
        check(res["accented"][p.id], f"{p.name}: JS rejects the accented answer {accented[p.id]!r}")
        check(all(catalog.norm(a) == ascii_norm(a) for a in p.answers if a.isascii()), f"{p.name}: ASCII answer norm (and hash) changed")
    page = {d["id"]: d for d in json.loads(re.search(r"const PUZZLES = (.*);\nconst ROUTE", script).group(1))}
    for p in puzzles:
        d = page[p.id]
        check({catalog.sha256(f"{d['salt']}|{ascii_norm(a)}") for a in p.answers if a.isascii()} <= set(d["hashes"]),
              f"{p.name}: page hash for an ASCII answer changed")

    test_unlock(script, puzzles)
    test_view(script, puzzles)
    test_player(script, puzzles)

    # Simulated reports.
    by_id = {p.id: p for p in puzzles}
    a, b = puzzles[0], next(p for p in puzzles if p.spec.get("hints"))
    hint_cost = b.spec["hints"][0]["cost"] if isinstance(b.spec["hints"][0], dict) else 0
    expected = a.spec["value"] + (b.spec["value"] if b.id != a.id else 0) - hint_cost
    report = "\n".join([
        "XMAS PUZZLE REPORT v1", "team: Team Rudolph", f"claimed-score: {expected}",
        f"solved {a.id} {catalog.solve_code(a.id, a.answers[0], 'Team Rudolph')}",
        f"solved {b.id} {catalog.solve_code(b.id, b.answers[0], 'Team Rudolph')}",
        f"hint {b.id} 0",
    ])
    team, score, problems = verify_report.verify(report, by_id)
    check((team, score, problems) == ("Team Rudolph", expected, []), f"valid report scored {score}, {problems}")

    forged = report.replace(catalog.solve_code(a.id, a.answers[0], "Team Rudolph"), "deadbeef")
    check(any("BAD CODE" in x for x in verify_report.verify(forged, by_id)[2]), "forged code not detected")
    stolen = report.replace("team: Team Rudolph", "team: Team Grinch")
    check(verify_report.verify(stolen, by_id)[2] != [], "code made under another name not detected")

    route = catalog.load_route(puzzles)
    chapters = {c.id: c.puzzle_ids for t in route.tracks for c in t.chapters}

    def player_report(ids: list[str]) -> str:
        return "\n".join(["XMAS PUZZLE REPORT v1", "team: Team Rudolph", f"claimed-score: {sum(by_id[i].spec['value'] for i in ids)}"] + [
            f"solved {i} {catalog.solve_code(i, by_id[i].answers[0], 'Team Rudolph')}" for i in ids])

    in_order = chapters["a1"] + chapters["a2"]
    team, score, problems = verify_report.verify(player_report(in_order), by_id, route)
    check((score, problems) == (sum(by_id[i].spec["value"] for i in in_order), []), f"in-order report scored {score}, {problems}")

    meta = "puzzled-pint--grinch-2020--grinch-in-a-pinch"
    early = chapters["a1"] + chapters["a2"][:1] + [meta]
    team, score, problems = verify_report.verify(player_report(early), by_id)
    check(score == sum(by_id[i].spec["value"] for i in early), f"out-of-order report scored {score}, meta points not kept")
    check([x for x in problems if "solved before its chapter was unlocked" in x] == [f"{by_id[meta].name} solved before its chapter was unlocked"],
          f"out-of-order meta solve not flagged: {problems}")

    total = sum(p.spec["value"] for p in puzzles)
    print(f"\n{len(puzzles)} puzzles, {total} points: " + (f"FAILED ({len(failures)})" if failures else "all checks passed"))
    return 1 if failures else 0


def ascii_norm(text: str) -> str:
    """The normalisation before accent folding; for ASCII text catalog.norm must give the same (so answer hashes stay)."""
    m = re.fullmatch(r"(?i)xmas\{(.*)\}", text.strip(), re.S)
    return re.sub(r"[^A-Z0-9]", "", (m.group(1) if m else text.strip()).upper())


def run_node(code: str) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
        fh.write("var module = {};\n" + code)
    proc = subprocess.run(["node", fh.name], capture_output=True, text=True)
    if proc.returncode:
        sys.exit(f"node failed:\n{proc.stderr}")
    return json.loads(proc.stdout)


def test_unlock(script: str, puzzles: list) -> None:
    route = catalog.load_route(puzzles)
    prereqs = catalog.chapter_prereqs(route)
    chapters = {c.id: c.puzzle_ids for t in route.tracks for c in t.chapters} | {"bonus": route.bonus.puzzle_ids}
    track_ids = [i for t in route.tracks for c in t.chapters for i in c.puzzle_ids]
    all_ids = [p.id for p in puzzles]
    light, b1p1, b1p2 = "puzzled-pint--grinch-2020--a-lusterless-light", "advent--01-badge-trouble", "advent--01-badge-trouble--part2"
    k1, k2 = "advent--03-cutting-krampus-off", "advent--03-cutting-krampus-off--part2"
    rng = random.Random(2026)
    random_sets = []
    for _ in range(50):
        density = rng.random() ** 0.25  # skewed towards dense sets so later chapters and bonus open too
        random_sets.append([i for i in all_ids if rng.random() < density])
    named = {
        "empty": [], "a1": chapters["a1"], "b1p1": [b1p1],
        "nine": track_ids[:-1], "ten": track_ids, "ten+k1": track_ids + [k1],
    }
    sets = {**named, **{f"r{n}": s for n, s in enumerate(random_sets)}}
    res = run_node(script + f"""
const SETS = {json.dumps(sets)}, out = {{route: ROUTE, chapter: {{}}, prereqs: PREREQS, open: {{}}, chapters: {{}}}};
for (const p of PUZZLES) out.chapter[p.id] = p.chapter;
for (const [name, ids] of Object.entries(SETS)) {{
  const solved = Object.fromEntries(ids.map(i => [i, "code"]));
  out.open[name] = PUZZLES.filter(p => puzzleOpen(p, solved)).map(p => p.id);
  out.chapters[name] = Object.fromEntries(Object.keys(PREREQS).map(c => [c, chapterOpen(c, solved)]));
}}
console.log(JSON.stringify(out));
""")

    # unlock: route embedded
    r = res["route"]
    check([[t["id"], [[c["id"], c["puzzles"]] for c in t["chapters"]]] for t in r["tracks"]]
          == [[t.id, [[c.id, c.puzzle_ids] for c in t.chapters]] for t in route.tracks], "ROUTE tracks differ from catalog.load_route")
    check((r["bonus"]["id"], r["bonus"]["puzzles"]) == ("bonus", route.bonus.puzzle_ids), "ROUTE bonus differs from catalog.load_route")
    check(all(c["html"].startswith("<p>") and c["title"] for t in r["tracks"] for c in t["chapters"]) and r["bonus"]["html"].startswith("<p>"),
          "ROUTE chapter story not rendered to HTML")
    check(res["chapter"] == {pid: cid for cid, ids in chapters.items() for pid in ids}, "PUZZLES chapter fields wrong")

    # unlock: empty
    check(set(res["open"]["empty"]) == {light, b1p1}, f"unlock: empty opens {res['open']['empty']}")

    # unlock: progression
    opened = set(res["open"]["a1"])
    check(set(chapters["a2"]) <= opened and not opened & set(chapters["a3"]), "unlock: progression: a1 should open a2 and not a3")
    opened = set(res["open"]["b1p1"])
    check(b1p2 in opened and not opened & set(chapters["b2"]), "unlock: progression: b1 part 1 should open part 2 and not b2")

    # unlock: bonus
    check(len(track_ids) == 10, f"main route has {len(track_ids)} puzzles, expected 10")
    check(not res["chapters"]["nine"]["bonus"] and not set(res["open"]["nine"]) & set(chapters["bonus"]), "unlock: bonus open with 9/10")
    check(res["chapters"]["ten"]["bonus"] and k1 in res["open"]["ten"] and k2 not in res["open"]["ten"], "unlock: bonus wrong with 10/10")
    check(k2 in res["open"]["ten+k1"], "unlock: bonus part 2 not open after part 1")

    # unlock: parity
    check(res["prereqs"] == prereqs, "unlock: parity: JS PREREQS differ from chapter_prereqs")
    for n, s in enumerate(random_sets):
        expected = {c: all(x in s for x in pre) for c, pre in prereqs.items()}
        check(res["chapters"][f"r{n}"] == expected, f"unlock: parity: solved set r{n} differs")


def test_view(script: str, puzzles: list) -> None:
    route = catalog.load_route(puzzles)
    by_id = {p.id: p for p in puzzles}
    titles = {c.id: c.title for t in route.tracks for c in t.chapters}
    chapters = {c.id: c.puzzle_ids for t in route.tracks for c in t.chapters} | {"bonus": route.bonus.puzzle_ids}
    track_ids = [i for t in route.tracks for c in t.chapters for i in c.puzzle_ids]
    a1 = chapters["a1"][0]
    hint = by_id[a1].spec["hints"][0]
    hint_cost = int(hint.get("cost", 0)) if isinstance(hint, dict) else 0
    states = {
        "empty": {"solved": {}, "hints": {}},
        "a1": {"solved": {a1: "code"}, "hints": {}},
        "a1hint": {"solved": {a1: "code"}, "hints": {a1: [0]}},
        "ten": {"solved": {i: "code" for i in track_ids}, "hints": {}},
        "all": {"solved": {p.id: "code" for p in puzzles}, "hints": {}},
    }
    res = run_node(script + f"""
const STATES = {json.dumps(states)}, out = {{}};
for (const [name, s] of Object.entries(STATES)) out[name] = view(s);
console.log(JSON.stringify(out));
""")

    def chapter(v: dict, cid: str) -> dict:
        return v["bonus"] if cid == "bonus" else next(c for t in v["tracks"] for c in t["chapters"] if c["id"] == cid)

    # view: locked hides
    empty = res["empty"]
    for cid in ["a2", "a3", "b2", "bonus"]:
        c = chapter(empty, cid)
        check(c["status"] == "locked", f"view: locked hides: {cid} status {c['status']}")
        check("puzzles" not in c and "storyHtml" not in c, f"view: locked hides: {cid} has puzzles or storyHtml")
        check(c["count"] == len(chapters[cid]), f"view: locked hides: {cid} count {c['count']}")
        text = json.dumps(c, ensure_ascii=False)
        leaked = [by_id[i].name for i in chapters[cid] if by_id[i].name in text]
        check(not leaked, f"view: locked hides: {cid} leaks {leaked}")
    for cid in ["a1", "b1"]:
        c = chapter(empty, cid)
        check(c["status"] == "open" and c.get("storyHtml", "").startswith("<p>"), f"view: {cid} should be open with story")
        check([p["id"] for p in c.get("puzzles", [])] == chapters[cid], f"view: {cid} puzzles wrong")
    check([[t["id"], t["title"]] for t in empty["tracks"]] == [[t.id, t.title] for t in route.tracks], "view: tracks differ from route")

    # view: lockedReason
    check(chapter(empty, "a2").get("lockedReason") == f'Finish "{titles["a1"]}" to open', "view: a2 lockedReason wrong")
    check(chapter(empty, "b2").get("lockedReason") == f'Finish "{titles["b1"]}" to open', "view: b2 lockedReason wrong")
    check(empty["bonus"].get("lockedReason") == "Finish both tracks to open", "view: bonus lockedReason wrong")

    # view: done
    check(chapter(res["a1"], "a1")["status"] == "done", "view: a1 not done after solving it")
    check(chapter(res["a1"], "a2")["status"] == "open", "view: a2 not open after solving a1")

    # view: summary
    check(empty["summary"] == "⭐ 0 pts · Main route 0/10 · Bonus 0/22", f"view: summary empty: {empty['summary']}")
    expected = f"⭐ {by_id[a1].spec['value'] - hint_cost} pts · Main route 1/10 · Bonus 0/22"
    check(res["a1hint"]["summary"] == expected, f"view: summary with hint: {res['a1hint']['summary']} != {expected}")

    # view: bonus order
    bonus = res["ten"]["bonus"]
    check(bonus["status"] == "open" and [p["id"] for p in bonus.get("puzzles", [])] == route.bonus.puzzle_ids,
          "view: bonus puzzles not in route order")

    # view: bonus done
    check(res["all"]["bonus"]["status"] == "done", f"view: bonus status {res['all']['bonus']['status']} with every puzzle solved")
    check(all(c["status"] == "done" for t in res["all"]["tracks"] for c in t["chapters"]), "view: track chapters not done with every puzzle solved")


FAKE_STORAGE = """
var localStorage = (() => {
  const m = new Map(Object.entries(typeof INIT_STORAGE === "undefined" ? {} : INIT_STORAGE)), reads = [];
  return { getItem: k => (reads.push(k), m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)),
           removeItem: k => m.delete(k), raw: () => Object.fromEntries(m), reads };
})();
var prompt = () => { throw new Error("prompt called"); };
"""


def test_player(script: str, puzzles: list) -> None:
    route = catalog.load_route(puzzles)
    by_id = {p.id: p for p in puzzles}
    chapters = {c.id: c.puzzle_ids for t in route.tracks for c in t.chapters}
    a1 = chapters["a1"][0]
    ids = chapters["a1"] + chapters["a2"]
    hint = by_id[a1].spec["hints"][0]
    hint_cost = int(hint.get("cost", 0)) if isinstance(hint, dict) else 0

    # player: no team in the page (AC6.1)
    check("prompt(" not in script, "player: page script contains prompt(")
    check("xmas-team" not in script, "player: page script mentions xmas-team")
    html = (build_pack.PACK / "index.html").read_text()
    check("Team:" not in html and 'id="switch"' not in html and "switch team" not in html.lower(), "player: page still has a team header or switch button")
    check('id="player"' in html and 'id="report-status"' in html, "player: report section has no name input or status")

    # player: a solve stores the normalised answer under xmas-progress
    raw = {i: "  xmas{" + by_id[i].answers[0].lower() + "} " if not by_id[i].answers[0].upper().startswith("XMAS{") else by_id[i].answers[0].lower()
           for i in ids}
    stale = json.dumps({"solved": {a1: "deadbeef"}, "hints": {}})
    res = run_node(f"var INIT_STORAGE = {json.dumps({'xmas-team': 'Old Team', 'xmas-progress:OLDTEAM': stale})};\n" + FAKE_STORAGE + script + f"""
const RAW = {json.dumps(raw)}, out = {{}};
out.wrong = submitAnswer(PUZZLES.find(p => p.id === {json.dumps(a1)}), "definitely wrong");
out.afterWrong = localStorage.raw()["xmas-progress"] || null;
out.ok = Object.entries(RAW).map(([id, a]) => submitAnswer(PUZZLES.find(p => p.id === id), a));
const st = load(); st.hints[{json.dumps(a1)}] = [0]; save(st);
out.storage = localStorage.raw();
out.report = report("Ada Lovelace");
out.reportPadded = report("  Ada Lovelace  ");
out.empty = ["", "  ", "!!!", null, undefined].map(n => report(n));
out.reads = localStorage.reads;
console.log(JSON.stringify(out));
""")
    check(res["wrong"] is False and res["afterWrong"] is None, "player: a wrong answer was stored")
    check(all(res["ok"]), "player: submitAnswer rejected a real answer")
    stored = json.loads(res["storage"].get("xmas-progress", "{}"))
    check(stored == {"solved": {i: catalog.norm(raw[i]) for i in ids}, "hints": {a1: [0]}},
          f"player: xmas-progress holds {stored}")
    check(all(stored.get("solved", {}).get(i) == catalog.norm(by_id[i].answers[0]) for i in ids), "player: stored answer not normalised")
    check(not [k for k in res["storage"] if k.startswith("xmas-progress:")] or res["storage"]["xmas-progress:OLDTEAM"] == stale,
          "player: old team progress key changed")
    check(not any(k == "xmas-team" or k.startswith("xmas-progress:") for k in res["reads"]), f"player: old keys read: {res['reads']}")

    # player: report verifies under the typed name (AC6.2)
    expected = sum(by_id[i].spec["value"] for i in ids) - hint_cost
    rep = res["report"] or ""
    lines = rep.split("\n")
    check(lines[:3] == ["XMAS PUZZLE REPORT v1", "team: Ada Lovelace", f"claimed-score: {expected}"], f"player: report header {lines[:3]}")
    check([x for x in lines if x.startswith("solved ")] == [f"solved {p.id} {catalog.solve_code(p.id, p.answers[0], 'Ada Lovelace')}" for p in puzzles if p.id in ids],
          "player: report solved lines wrong")
    check([x for x in lines if x.startswith("hint ")] == [f"hint {a1} 0"], "player: report hint lines wrong")
    name, score, problems = verify_report.verify(rep, by_id, route)
    check((name, score, problems) == ("Ada Lovelace", expected, []), f"player: report scored {name} {score} {problems}")
    check(res["reportPadded"] == rep, "player: report name not trimmed")
    other = rep.replace("team: Ada Lovelace", "team: Grace Hopper")
    name, score, problems = verify_report.verify(other, by_id, route)
    check(len([x for x in problems if "BAD CODE" in x]) == len(ids) and score == -hint_cost,
          f"player: report under another name scored {score}, {problems}")
    check(res["empty"] == [None] * 5, f"player: empty names gave reports {res['empty']}")

    # player: broken stored state loads without throwing (AC6.4)
    broken = {
        "missing": None,
        "solvedOnly": json.dumps({"solved": {a1: catalog.norm(by_id[a1].answers[0])}}),
        "hintsOnly": json.dumps({"hints": {}}),
        "notJson": "not json",
        "array": "[]",
        "null": "null",
        "number": "42",
        "wrongTypes": json.dumps({"solved": [], "hints": "x"}),
        "badHints": json.dumps({"solved": {a1: catalog.norm(by_id[a1].answers[0]), "no-such-puzzle": "X"},
                                "hints": {a1: [99, -1, "0", 0.5, None], "no-such-puzzle": [0], chapters["a2"][0]: 7}}),
    }
    res = run_node(FAKE_STORAGE + script + f"""
const BROKEN = {json.dumps(broken)}, out = {{}};
for (const [name, raw] of Object.entries(BROKEN)) {{
  if (raw === null) localStorage.removeItem("xmas-progress"); else localStorage.setItem("xmas-progress", raw);
  try {{ const s = load(); out[name] = {{state: s, score: score(s), summary: view(s).summary, report: report("Ada", s)}}; }}
  catch (e) {{ out[name] = {{error: String(e)}}; }}
}}
console.log(JSON.stringify(out));
""")
    empty = {"solved": {}, "hints": {}}
    for name in ["missing", "notJson", "array", "null", "number", "wrongTypes", "hintsOnly"]:
        r = res[name]
        check(r.get("state") == empty and r.get("score") == 0 and r.get("summary", "").startswith("⭐ 0 pts"),
              f"player: load {name}: {r}")
    for name in ["solvedOnly", "badHints"]:
        r = res[name]
        check("error" not in r and r.get("score") == by_id[a1].spec["value"] and "Main route 1/10" in r.get("summary", ""),
              f"player: load {name}: {r}")
    r = res["badHints"]
    check("error" not in r and verify_report.verify(r.get("report") or "", by_id, route)[1:] == (by_id[a1].spec["value"], [])
          and "hint " not in (r.get("report") or "") and "no-such-puzzle" not in (r.get("report") or ""), f"player: report from bad hints: {r}")

    # player: the page's claimed score always equals verify_report's score (hints on solved and unsolved puzzles,
    # duplicate and out-of-range hint indices, accented name)
    hinted = [p for p in puzzles if p.spec.get("hints")]
    cost = lambda h: int(h.get("cost", 0)) if isinstance(h, dict) else 0  # noqa: E731
    mixes = {"a1a2": ids, "none": [], "a1a2b1": ids + chapters["b1"]}
    states = {k: {"solved": {i: catalog.norm(by_id[i].answers[0]) for i in v},
                  "hints": {p.id: list(range(len(p.spec["hints"]))) + [0, len(p.spec["hints"]), -1] for p in hinted}}
              for k, v in mixes.items()}
    res = run_node(FAKE_STORAGE + script + f"""
const STATES = {json.dumps(states)}, out = {{}};
for (const [k, s] of Object.entries(STATES)) out[k] = {{score: score(s), summary: view(s).summary, report: report("Jörg Müller", s)}};
console.log(JSON.stringify(out));
""")
    all_hint_cost = sum(cost(h) for p in hinted for h in p.spec["hints"])
    for k, solved_ids in mixes.items():
        r = res[k]
        want = sum(by_id[i].spec["value"] for i in set(solved_ids)) - all_hint_cost
        check(r["score"] == want and r["summary"].startswith(f"⭐ {want} pts"), f"player: page score {k}: {r['score']} != {want}")
        check(f"\nclaimed-score: {want}\n" in r["report"], f"player: claimed score {k}: {r['report'][:120]!r}")
        check(verify_report.verify(r["report"], by_id, route) == ("Jörg Müller", want, []),
              f"player: report {k} verified {verify_report.verify(r['report'], by_id, route)}")

    # player: copy fallback (AC6.3)
    res = run_node(FAKE_STORAGE + script + """
const runs = [];
const env = (clipboard, exec) => { const e = { calls: [], clipboard }; e.execCommand = c => { e.calls.push(c); return exec(); }; return e; };
const cases = {
  ok: env({ writeText: t => Promise.resolve() }, () => true),
  missing: env(undefined, () => true),
  rejects: env({ writeText: t => Promise.reject(new Error("denied")) }, () => true),
  throws: env({ writeText: t => { throw new Error("no"); } }, () => true),
  execFalse: env(undefined, () => false),
  rejectsExecFalse: env({ writeText: t => Promise.reject(new Error("denied")) }, () => false),
  execThrows: env(undefined, () => { throw new Error("nope"); }),
};
Promise.all(Object.entries(cases).map(([k, e]) => copyText("report text", e).then(m => [k, { msg: m, calls: e.calls }])))
  .then(r => console.log(JSON.stringify(Object.fromEntries(r))));
""")
    want = {"ok": ("Copied", []), "missing": ("Copied", ["copy"]), "rejects": ("Copied", ["copy"]), "throws": ("Copied", ["copy"]),
            "execFalse": ("Press Ctrl+C to copy", ["copy"]), "rejectsExecFalse": ("Press Ctrl+C to copy", ["copy"]),
            "execThrows": ("Press Ctrl+C to copy", ["copy"])}
    for k, (msg, calls) in want.items():
        check((res[k]["msg"], res[k]["calls"]) == (msg, calls), f"player: copy {k}: {res[k]}")

    # player: report UI with a minimal DOM stub
    init = {"xmas-player": "Ada", "xmas-progress": json.dumps({"solved": {a1: catalog.norm(by_id[a1].answers[0])}, "hints": {a1: [0, 99]}})}
    res = run_node(f"var INIT_STORAGE = {json.dumps(init)};\n" + FAKE_STORAGE + """
class El {
  constructor() { this.children = []; this.dataset = {}; this.classList = { add() {} }; this.value = ""; this.hidden = true; this.textContent = ""; }
  appendChild(c) { this.children.push(c); return c; }
  append(...c) { this.children.push(...c); }
  get firstChild() { return this.children[0] || (this.children[0] = new El()); }
  set innerHTML(v) { this.children = []; }
  select() { this.selected = true; }
}
const els = {}, execCalls = [];
var document = { getElementById: id => els[id] || (els[id] = new El()), createElement: () => new El(), querySelectorAll: () => [],
                 execCommand: c => (execCalls.push(c), true) };
var navigator = {};
var confirm = () => true, alert = () => { throw new Error("alert called"); };
""" + script + """
const out = { prefill: els.player.value, summary: els.score.textContent };
const statusAndReport = () => ({ status: els["report-status"].textContent, value: els.report.value, hidden: els.report.hidden });
els.player.value = "  ";
els["report-btn"].onclick(); out.emptyShow = statusAndReport();
Promise.resolve(els["copy-btn"].onclick()).then(() => {
  out.emptyCopy = statusAndReport(); out.execAfterEmpty = execCalls.length;
  out.latin = {};
  for (const n of ["Ольга", "李明", " !!! "]) { els.player.value = n; els["report-btn"].onclick(); out.latin[n] = statusAndReport(); }
  els.player.value = "Γιώργος";
  return els["copy-btn"].onclick();
}).then(() => {
  out.latinCopy = statusAndReport(); out.execAfterLatin = execCalls.length;
  els.player.value = "Ada Lovelace";
  if (els.player.oninput) els.player.oninput();
  els["report-btn"].onclick(); out.show = statusAndReport();
  out.player = localStorage.raw()["xmas-player"];
  return els["copy-btn"].onclick();
}).then(() => {
  out.copy = statusAndReport(); out.execCalls = execCalls; out.selected = !!els.report.selected;
  console.log(JSON.stringify(out));
});
""")
    check(res["prefill"] == "Ada", f"player: name not prefilled: {res['prefill']!r}")
    check(res["summary"].startswith(f"⭐ {by_id[a1].spec['value'] - hint_cost} pts"), f"player: header {res['summary']}")
    for k in ["emptyShow", "emptyCopy"]:
        check(res[k]["status"] == "Enter your name first" and res[k]["value"] == "" and res[k]["hidden"], f"player: {k} with empty name: {res[k]}")
    check(res["execAfterEmpty"] == 0, "player: copy with empty name copied something")
    latin = "Please use Latin letters or digits in your name"
    for n, r in {**res["latin"], "Γιώργος (copy)": res["latinCopy"]}.items():
        check(r["status"] == latin and r["value"] == "" and r["hidden"], f"player: name {n!r} without Latin letters: {r}")
    check(res["execAfterLatin"] == 0, "player: copy with a non-Latin name copied something")
    check(res["show"]["value"].startswith("XMAS PUZZLE REPORT v1\nteam: Ada Lovelace\n") and not res["show"]["hidden"]
          and res["show"]["status"] == "", f"player: show report: {res['show']}")
    check(verify_report.verify(res["show"]["value"], by_id, route)[1:] == (by_id[a1].spec["value"] - hint_cost, []), f"player: UI report: {res['show']}")
    check(res["player"] == "Ada Lovelace", f"player: name not remembered: {res['player']!r}")
    check(res["copy"]["status"] == "Copied" and res["execCalls"] == ["copy"] and res["selected"], f"player: copy UI: {res}")


if __name__ == "__main__":
    sys.exit(main())
