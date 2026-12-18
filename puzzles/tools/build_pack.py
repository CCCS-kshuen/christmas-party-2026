#!/usr/bin/env python3
"""Builds the offline puzzle pack: puzzles/dist/puzzle-pack/ (index.html + files/) and puzzle-pack.zip.

The pack needs no server, cluster or CTFd. Open index.html in a browser, or share the zip on Teams/SharePoint.
Answers are checked in the browser against salted SHA-256 hashes. The page has no teams and asks for no name while
playing: each player's progress (normalised correct answers and revealed hints) is saved in their browser under
localStorage "xmas-progress". At the end, the player types their name in the report box. The report then gets a
solve code per solved puzzle, made from the answer and that name, so it only verifies under that name. The player
sends the report to the game master, who checks it with verify_report.py.

The route (puzzles/route.yml) is embedded as ROUTE. Each puzzle carries its chapter id (or "bonus"), and the page
opens a chapter only when the previous chapter of its track is solved, the same rule as catalog.chapter_prereqs.

Run: uv run --with pyyaml,markdown python puzzles/tools/build_pack.py
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).parent))
import catalog  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "dist"
PACK = OUT / "puzzle-pack"
TITLE = "Operation Silent Night: Puzzle Pack"


def md(text: str) -> str:
    return markdown.markdown(text, extensions=["fenced_code", "tables"])


def embed(value) -> str:
    return json.dumps(value).replace("</", "<\\/")


def chapter_data(c: catalog.Chapter) -> dict:
    return {"id": c.id, "title": c.title, "html": md(c.story), "puzzles": c.puzzle_ids}


def build() -> Path:
    puzzles = catalog.load()
    route = catalog.load_route(puzzles)
    chapter_of = {i: c.id for t in route.tracks for c in t.chapters for i in c.puzzle_ids} | {i: "bonus" for i in route.bonus.puzzle_ids}
    if PACK.exists():
        shutil.rmtree(PACK)
    (PACK / "files").mkdir(parents=True)

    data = []
    for p in puzzles:
        files = []
        for f in p.spec.get("files") or []:
            src = p.path / f
            dst = PACK / "files" / p.id / Path(f).name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            files.append(dst.relative_to(PACK).as_posix())
        salt = catalog.sha256(f"salt|{p.id}")[:16]
        hints = []
        for h in p.spec.get("hints") or []:
            h = {"content": h, "cost": 0} if isinstance(h, str) else h
            hints.append({"text": h["content"], "cost": int(h.get("cost", 0))})
        data.append({
            "id": p.id,
            "name": p.name,
            "category": p.spec["category"],
            "value": int(p.spec["value"]),
            "html": md(p.spec.get("description", "")),
            "attribution": p.spec.get("attribution", ""),
            "files": files,
            "hints": hints,
            "requires": catalog.requirement_ids(p, puzzles),
            "chapter": chapter_of[p.id],
            "salt": salt,
            "hashes": sorted({catalog.sha256(f"{salt}|{catalog.norm(a)}") for a in p.answers}),
        })

    route_data = {"tracks": [{"id": t.id, "title": t.title, "chapters": [chapter_data(c) for c in t.chapters]} for t in route.tracks],
                  "bonus": chapter_data(route.bonus)}
    html = TEMPLATE.replace("__TITLE__", TITLE).replace("__DATA__", embed(data)).replace("__ROUTE__", embed(route_data))
    (PACK / "index.html").write_text(html)
    zip_path = shutil.make_archive(str(OUT / "puzzle-pack"), "zip", OUT, "puzzle-pack")
    total = sum(d["value"] for d in data)
    print(f"built {PACK}/index.html: {len(data)} puzzles, {total} points")
    print(f"zip: {zip_path}")
    return PACK


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
  :root { --red:#b3001b; --green:#0b6b3a; --gold:#d4a017; --bg:#fbf7f0; }
  body { font-family: system-ui, sans-serif; margin: 0; background: var(--bg); color: #222; }
  header { background: var(--red); color: #fff; padding: 1rem 1.5rem; display:flex; flex-wrap:wrap; gap:1rem; align-items:center; justify-content:space-between; }
  header h1 { margin: 0; font-size: 1.4rem; }
  #score { font-size: 1.2rem; font-weight: bold; }
  main { max-width: 1000px; margin: 0 auto; padding: 1rem; }
  h2 { color: var(--green); border-bottom: 2px solid var(--gold); padding-bottom: .2rem; }
  details { background: #fff; border: 1px solid #ddd; border-radius: 8px; margin: .5rem 0; padding: .5rem 1rem; }
  details.solved { border-left: 6px solid var(--green); }
  details.locked { opacity: .55; }
  summary { cursor: pointer; font-weight: 600; display:flex; justify-content:space-between; gap:1rem; }
  pre, code { background: #f2f2f2; border-radius: 4px; }
  pre { padding: .5rem; overflow-x: auto; }
  .row { display:flex; gap:.5rem; margin:.5rem 0; flex-wrap: wrap; }
  input[type=text] { flex: 1; min-width: 200px; padding: .4rem; font-size: 1rem; }
  button { background: var(--green); color:#fff; border:0; border-radius:4px; padding:.45rem .9rem; cursor:pointer; font-size: .95rem; }
  button.secondary { background: #666; }
  .msg { font-weight: 600; }
  .ok { color: var(--green); } .bad { color: var(--red); }
  .attr { font-size: .8rem; color: #666; }
  textarea { width: 100%; height: 12rem; font-family: monospace; }
  .tracks { display: grid; grid-template-columns: 1fr 1fr; gap: 1.5rem; align-items: start; }
  @media (max-width: 800px) { .tracks { grid-template-columns: 1fr; } }
  .track, .bonus { min-width: 0; }
  .chapter { background: #fff8e6; border: 1px solid #e6d7b0; border-left: 6px solid var(--gold); border-radius: 8px; margin: .8rem 0; padding: .3rem 1rem .6rem; }
  .chapter.done { border-left-color: var(--green); }
  .chapter.locked { background: #eee; border-color: #ccc; border-left-color: #999; color: #666; }
  .chapter h3 { margin: .5rem 0; color: var(--red); }
  .chapter.locked h3 { color: #666; }
  .chapter h4 { margin: 1rem 0 .2rem; color: var(--green); font-size: .95rem; }
  .story { font-style: italic; color: #444; }
  .locked-msg { margin: .3rem 0; }
</style>
</head>
<body>
<header>
  <h1>🎄 __TITLE__</h1>
  <div id="score"></div>
</header>
<main>
  <p>There are two tracks you can work on side by side: <b>Puzzles</b> and <b>Workshop Coding</b>. Each track has chapters that open in order:
  solve every puzzle in a chapter to open the next one. When both tracks are done, the <b>Bonus</b> chapter opens with all the remaining puzzles.</p>
  <p>Type your answers into the puzzles. Case, spaces and punctuation don't matter, and <code>XMAS{...}</code> is optional.
  Your score is in the header. When you're done (or time's up), type your name in the <b>Report</b> box below, click <b>Show report</b>
  or <b>Copy</b>, and send the report to the game master. Progress is saved in this browser.</p>
  <div id="board"></div>
  <h2>Report</h2>
  <div class="row"><input type="text" id="player" placeholder="Your name"><button id="report-btn">Show report</button><button class="secondary" id="copy-btn">Copy</button>
    <span id="report-status" class="msg"></span></div>
  <textarea id="report" readonly hidden></textarea>
</main>
<script>
const PUZZLES = __DATA__;
const ROUTE = __ROUTE__;

// Mirrors catalog.chapter_prereqs: a chapter opens when every puzzle of the previous chapter in its track is solved;
// bonus opens when every track puzzle is solved.
const PREREQS = {};
for (const t of ROUTE.tracks) t.chapters.forEach((c, i) => PREREQS[c.id] = i ? [...t.chapters[i - 1].puzzles] : []);
PREREQS[ROUTE.bonus.id] = ROUTE.tracks.flatMap(t => t.chapters.flatMap(c => c.puzzles));
const chapterOpen = (chapterId, solved) => PREREQS[chapterId].every(id => solved[id]);
const puzzleOpen = (p, solved) => chapterOpen(p.chapter, solved) && p.requires.every(id => solved[id]);

// Small SHA-256 (works on file:// pages, where crypto.subtle may not be available).
function sha256(ascii) {
  const bytes = new TextEncoder().encode(ascii);
  const K = [], H = [];
  let n = 2, found = 0;
  const frac = x => (x - Math.floor(x)) * 4294967296 | 0;
  while (found < 64) {
    let prime = true;
    for (let d = 2; d * d <= n; d++) if (n % d === 0) { prime = false; break; }
    if (prime) { if (found < 8) H[found] = frac(Math.pow(n, 1 / 2)); K[found++] = frac(Math.pow(n, 1 / 3)); }
    n++;
  }
  const len = bytes.length, withOne = len + 1, total = Math.ceil((withOne + 8) / 64) * 64;
  const m = new Uint8Array(total); m.set(bytes); m[len] = 0x80;
  const bits = len * 8, dv = new DataView(m.buffer);
  dv.setUint32(total - 4, bits >>> 0); dv.setUint32(total - 8, Math.floor(bits / 4294967296));
  const w = new Array(64), r = (x, s) => (x >>> s) | (x << (32 - s));
  for (let off = 0; off < total; off += 64) {
    for (let i = 0; i < 16; i++) w[i] = dv.getUint32(off + i * 4);
    for (let i = 16; i < 64; i++) {
      const s0 = r(w[i-15], 7) ^ r(w[i-15], 18) ^ (w[i-15] >>> 3), s1 = r(w[i-2], 17) ^ r(w[i-2], 19) ^ (w[i-2] >>> 10);
      w[i] = (w[i-16] + s0 + w[i-7] + s1) | 0;
    }
    let [a, b, c, d, e, f, g, h] = H;
    for (let i = 0; i < 64; i++) {
      const t1 = (h + (r(e, 6) ^ r(e, 11) ^ r(e, 25)) + ((e & f) ^ (~e & g)) + K[i] + w[i]) | 0;
      const t2 = ((r(a, 2) ^ r(a, 13) ^ r(a, 22)) + ((a & b) ^ (a & c) ^ (b & c))) | 0;
      h = g; g = f; f = e; e = (d + t1) | 0; d = c; c = b; b = a; a = (t1 + t2) | 0;
    }
    H[0] = (H[0] + a) | 0; H[1] = (H[1] + b) | 0; H[2] = (H[2] + c) | 0; H[3] = (H[3] + d) | 0;
    H[4] = (H[4] + e) | 0; H[5] = (H[5] + f) | 0; H[6] = (H[6] + g) | 0; H[7] = (H[7] + h) | 0;
  }
  return H.map(x => (x >>> 0).toString(16).padStart(8, "0")).join("");
}

function norm(text) {
  let t = text.normalize("NFKD").replace(/\p{Mn}/gu, "").trim();
  const m = t.match(/^xmas\{([\s\S]*)\}$/i);
  if (m) t = m[1];
  return t.toUpperCase().replace(/[^A-Z0-9]/g, "");
}
const solveCode = (id, answer, name) => sha256(`code|${id}|${norm(answer)}|${norm(name)}`).slice(0, 8);
const check = (p, answer) => p.hashes.includes(sha256(`${p.salt}|${norm(answer)}`));

// Progress: {solved: {puzzleId: normalised answer}, hints: {puzzleId: [hint index...]}}. Broken data loads as empty.
const PROGRESS_KEY = "xmas-progress", PLAYER_KEY = "xmas-player";
const isObject = x => !!x && typeof x === "object" && !Array.isArray(x);
const storageGet = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const storageSet = (k, v) => { try { localStorage.setItem(k, v); } catch (e) { /* storage full or disabled */ } };
function load() {
  let s = null;
  try { s = JSON.parse(storageGet(PROGRESS_KEY)); } catch (e) { /* invalid JSON */ }
  if (!isObject(s)) s = {};
  return { solved: isObject(s.solved) ? s.solved : {}, hints: isObject(s.hints) ? s.hints : {} };
}
const save = s => storageSet(PROGRESS_KEY, JSON.stringify(s));
const byId = Object.fromEntries(PUZZLES.map(p => [p.id, p]));
const hintsOf = (s, p) => {
  const list = Array.isArray(s.hints[p.id]) ? s.hints[p.id] : [];
  return [...new Set(list)].filter(i => Number.isInteger(i) && i >= 0 && i < p.hints.length);
};

function submitAnswer(p, value) {
  if (!check(p, value)) return false;
  const st = load(); st.solved[p.id] = norm(value); save(st);
  return true;
}

function score(s) {
  let pts = 0;
  for (const p of PUZZLES) {
    if (s.solved[p.id]) pts += p.value;
    for (const i of hintsOf(s, p)) pts -= p.hints[i].cost;
  }
  return pts;
}

// View model for render(). Locked chapters carry no puzzles or story, so their names never reach the page.
function view(s) {
  const chapterView = (c, lockedReason) => {
    const v = { id: c.id, title: c.title, status: "locked", count: c.puzzles.length };
    if (!chapterOpen(c.id, s.solved)) { v.lockedReason = lockedReason; return v; }
    v.status = c.puzzles.every(id => s.solved[id]) ? "done" : "open";
    v.storyHtml = c.html;
    v.puzzles = c.puzzles.map(id => byId[id]);
    return v;
  };
  const tracks = ROUTE.tracks.map(t => ({
    id: t.id, title: t.title,
    chapters: t.chapters.map((c, i) => chapterView(c, i ? `Finish "${t.chapters[i - 1].title}" to open` : "")),
  }));
  const bonus = chapterView(ROUTE.bonus, ROUTE.tracks.length === 2 ? "Finish both tracks to open" : "Finish all tracks to open");
  const main = PREREQS[ROUTE.bonus.id], done = ids => ids.filter(id => s.solved[id]).length;
  const summary = `⭐ ${score(s)} pts · Main route ${done(main)}/${main.length} · Bonus ${done(ROUTE.bonus.puzzles)}/${ROUTE.bonus.puzzles.length}`;
  return { summary, tracks, bonus };
}

const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
};

function chapterSection(c, s, open, groupByCategory) {
  const sec = el("section", "chapter " + c.status);
  const marker = { done: "✅ ", open: "▶ ", locked: "🔒 " }[c.status];
  sec.appendChild(el("h3", "", marker + c.title));
  if (c.status === "locked") {
    sec.appendChild(el("p", "locked-msg", `🔒 ${c.lockedReason} · ${c.count} puzzle${c.count === 1 ? "" : "s"}`));
    return sec;
  }
  const story = el("div", "story"); story.innerHTML = c.storyHtml; sec.appendChild(story);
  let cat = null;
  for (const p of c.puzzles) {
    if (groupByCategory && p.category !== cat) { cat = p.category; sec.appendChild(el("h4", "", cat)); }
    sec.appendChild(card(p, s, open));
  }
  return sec;
}

function render() {
  const s = load(), v = view(s), open = new Set([...document.querySelectorAll("details[open]")].map(d => d.dataset.id));
  document.getElementById("score").textContent = v.summary;
  const board = document.getElementById("board"); board.innerHTML = "";
  const grid = el("div", "tracks");
  for (const t of v.tracks) {
    const col = el("div", "track");
    col.appendChild(el("h2", "", t.title));
    for (const c of t.chapters) col.appendChild(chapterSection(c, s, open, false));
    grid.appendChild(col);
  }
  board.appendChild(grid);
  const bonus = el("div", "bonus");
  bonus.appendChild(el("h2", "", "Bonus"));
  bonus.appendChild(chapterSection(v.bonus, s, open, true));
  board.appendChild(bonus);
}

function card(p, s, open) {
  const locked = !puzzleOpen(p, s.solved);
  const d = document.createElement("details"); d.dataset.id = p.id;
  if (s.solved[p.id]) d.classList.add("solved");
  if (locked) d.classList.add("locked");
  if (open.has(p.id)) d.open = true;
  const sum = document.createElement("summary");
  sum.innerHTML = `<span>${s.solved[p.id] ? "✅ " : locked ? "🔒 " : ""}</span>`;
  sum.firstChild.append(p.name);
  const pts = document.createElement("span"); pts.textContent = `${p.value} pts`; sum.appendChild(pts);
  d.appendChild(sum);
  if (locked) {
    const m = document.createElement("p");
    m.textContent = !chapterOpen(p.chapter, s.solved) ? "Locked: finish the previous chapter first."
      : "Locked: solve " + p.requires.map(r => PUZZLES.find(x => x.id === r).name).join(", ") + " first.";
    d.appendChild(m); return d;
  }
  const body = document.createElement("div"); body.innerHTML = p.html; d.appendChild(body);
  if (p.files.length) {
    const f = document.createElement("p"); f.append("Files: ");
    p.files.forEach((path, i) => {
      const a = document.createElement("a"); a.href = path; a.target = "_blank"; a.textContent = path.split("/").pop();
      if (i) f.append(" · "); f.appendChild(a);
    });
    d.appendChild(f);
  }
  p.hints.forEach((hint, i) => {
    const row = document.createElement("div"); row.className = "row";
    if (hintsOf(s, p).includes(i)) {
      row.innerHTML = "<b>Hint:</b> "; row.append(hint.text);
    } else {
      const b = document.createElement("button"); b.className = "secondary";
      b.textContent = `Reveal hint ${i + 1} (−${hint.cost} pts)`;
      b.onclick = () => {
        if (!confirm(`Reveal this hint for ${hint.cost} points?`)) return;
        const st = load(); st.hints[p.id] = [...hintsOf(st, p), i]; save(st); render();
      };
      row.appendChild(b);
    }
    d.appendChild(row);
  });
  const row = document.createElement("div"); row.className = "row";
  const msg = document.createElement("div"); msg.className = "msg";
  if (s.solved[p.id]) {
    msg.className = "msg ok"; msg.textContent = "✅ Solved";
  } else {
    const inp = document.createElement("input"); inp.type = "text"; inp.placeholder = "Your answer";
    const btn = document.createElement("button"); btn.textContent = "Submit";
    const submit = () => {
      if (submitAnswer(p, inp.value)) render();
      else { msg.className = "msg bad"; msg.textContent = "Not quite. Try again!"; }
    };
    btn.onclick = submit; inp.onkeydown = e => { if (e.key === "Enter") submit(); };
    row.append(inp, btn);
  }
  d.appendChild(row); d.appendChild(msg);
  if (p.attribution) { const a = document.createElement("p"); a.className = "attr"; a.textContent = p.attribution; d.appendChild(a); }
  return d;
}

// The v1 report for the game master. Solve codes are made here from the stored answers and the player's name,
// so verify_report.py accepts them only under that name. Returns null if the name has no letters or digits.
function report(name, s = load()) {
  name = String(name ?? "").trim().replace(/\s+/g, " ");
  if (!norm(name)) return null;
  const lines = ["XMAS PUZZLE REPORT v1", `team: ${name}`, `claimed-score: ${score(s)}`];
  for (const p of PUZZLES) {
    if (s.solved[p.id]) lines.push(`solved ${p.id} ${solveCode(p.id, String(s.solved[p.id]), name)}`);
    for (const i of hintsOf(s, p)) lines.push(`hint ${p.id} ${i}`);
  }
  return lines.join("\n");
}

// Copies text with the async clipboard API, falling back to execCommand("copy") on the selected textarea.
// Resolves to the message to show.
function copyText(text, env) {
  const fallback = () => {
    try { return env.execCommand("copy") ? "Copied" : "Press Ctrl+C to copy"; } catch (e) { return "Press Ctrl+C to copy"; }
  };
  if (!env.clipboard || typeof env.clipboard.writeText !== "function") return Promise.resolve(fallback());
  try { return Promise.resolve(env.clipboard.writeText(text)).then(() => "Copied", fallback); }
  catch (e) { return Promise.resolve(fallback()); }
}

if (typeof document === "undefined") {
  module.exports = { sha256, norm, solveCode, check, PUZZLES, ROUTE, PREREQS, chapterOpen, puzzleOpen, view,
                     load, save, score, submitAnswer, report, copyText, hintsOf };
} else {
  const player = document.getElementById("player"), status = document.getElementById("report-status");
  player.value = storageGet(PLAYER_KEY) || "";
  player.oninput = () => storageSet(PLAYER_KEY, player.value);
  const showReport = () => {
    const t = document.getElementById("report"), text = report(player.value);
    storageSet(PLAYER_KEY, player.value);
    status.textContent = text ? "" : player.value.trim() ? "Please use Latin letters or digits in your name" : "Enter your name first";
    t.value = text || ""; t.hidden = !text;
    return text ? t : null;
  };
  document.getElementById("report-btn").onclick = () => { showReport(); };
  document.getElementById("copy-btn").onclick = () => {
    const t = showReport();
    if (!t) return Promise.resolve();
    t.select();
    return copyText(t.value, { clipboard: navigator.clipboard, execCommand: c => document.execCommand(c) })
      .then(m => { status.textContent = m; });
  };
  render();
}
</script>
</body>
</html>
"""


if __name__ == "__main__":
    build()
