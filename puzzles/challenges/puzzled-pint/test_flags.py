"""Validate the Puzzled Pint challenge.yml files.

Run: uv run --with pyyaml python puzzles/challenges/puzzled-pint/test_flags.py

Checks every regex flag the way CTFd does (re.match + full-match comparison)
against the official answers in each set's solution/answers.md.
"""

import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent


def ctfd_regex_ok(pattern, provided, case_insensitive):
    flags = re.IGNORECASE if case_insensitive else 0
    m = re.match(pattern, provided, flags)
    return bool(m) and m.group() == provided


def load_answers(set_dir):
    answers = {}
    text = (set_dir / "solution" / "answers.md").read_text()
    for line in text.splitlines():
        m = re.match(r"\|\s*(.+?)\s*\|\s*\w+\s*\|\s*\*\*(.+?)\*\*\s*\|", line)
        if m:
            answers[m.group(1)] = m.group(2)
    return answers


def main():
    errors = []
    names = set()
    total = 0
    count = 0
    for yml in sorted(ROOT.glob("*/*/challenge.yml")):
        chal = yaml.safe_load(yml.read_text())
        set_dir = yml.parent.parent
        rel = yml.parent.relative_to(ROOT)
        count += 1
        total += chal["value"]

        if chal["name"] in names:
            errors.append(f"{rel}: duplicate name {chal['name']!r}")
        names.add(chal["name"])

        title = chal["name"].split(": ", 1)[1]
        answer = load_answers(set_dir).get(title)
        if not answer:
            errors.append(f"{rel}: no answer for {title!r} in answers.md")
            continue

        flags = chal.get("flags") or []
        if len(flags) != 1 or flags[0].get("type") != "regex":
            errors.append(f"{rel}: expected exactly one regex flag")
            continue
        flag = flags[0]
        ci = flag.get("data") == "case_insensitive"
        if not ci:
            errors.append(f"{rel}: flag is not case_insensitive")

        accept = [
            answer,
            answer.lower(),
            f"XMAS{{{answer}}}",
            answer.replace(" ", ""),
        ]
        reject = ["XMAS{wrong}", ""]
        for s in accept:
            if not ctfd_regex_ok(flag["content"], s, ci):
                errors.append(f"{rel}: should accept {s!r}")
        for s in reject:
            if ctfd_regex_ok(flag["content"], s, ci):
                errors.append(f"{rel}: should reject {s!r}")

        for f in chal.get("files") or []:
            if not (yml.parent / f).is_file():
                errors.append(f"{rel}: missing file {f}")
            if "solution" in f.lower() or not f.startswith("dist/"):
                errors.append(f"{rel}: suspicious file {f}")
        print(f"ok  {chal['value']:>4}  {chal['name']}  ->  {answer}")

    print(f"\n{count} challenges, {total} points")
    if errors:
        print("\nFAILED:")
        for e in errors:
            print("  " + e)
        sys.exit(1)
    print("All checks passed.")


if __name__ == "__main__":
    main()
