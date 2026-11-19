#!/usr/bin/env python3
"""Measure a skill: how big SKILL.md is, which sections carry the weight, and which look deterministic.

Usage:
  python3 declutter/scripts/measure.py path/to/skill-folder [--max-kb 20]

Prints one row per section (## and ###): bytes, share of SKILL.md, and a hint when the
section looks like something code could check (word lists, regexes, number thresholds).
Exits 1 if SKILL.md is over --max-kb, so "it's lean now" is checked, not claimed.

A hint is a lead, not a verdict: open the section and decide. A list of words to avoid
belongs in a script; a list of steps does not.
No dependencies beyond Python 3.9+.
"""
import argparse
import re
import sys
from pathlib import Path

BULLET = re.compile(r"^\s*([-*+]|\d+\.)\s+")
TABLE = re.compile(r"^\s*\|")
QUOTED = re.compile(r"[\"“`][^\"”`]{1,40}[\"”`]")
REGEX = re.compile(r"\\[bdsw]|\(\?i\)|\[\^?[^\]]{1,20}\]\+?|\^\S|\S\$\s")
NUMBER_RULE = re.compile(r"(\b\d+\+?\s*(words?|chars?|characters|lines?|times|tags?|items?|%)|\bat (most|least) \d+|\b(max|min)\w*\s*\d+)", re.I)


def sections(text):
    """Split on ## and ### headings; text before the first heading is 'preamble'."""
    out, title, buf = [], "(preamble)", []
    in_code = False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            in_code = not in_code
        m = None if in_code else re.match(r"^(#{2,3})\s+(.*)", line)
        if m:
            out.append((title, "".join(buf)))
            title, buf = ("  " if m.group(1) == "###" else "") + m.group(2).strip(), [line]
        else:
            buf.append(line)
    out.append((title, "".join(buf)))
    return [(t, b) for t, b in out if b.strip()]


def hints(body):
    lines = [l for l in body.splitlines() if l.strip() and not l.startswith("#")]
    if not lines:
        return []
    h = []
    listy = [l for l in lines if BULLET.match(l) or TABLE.match(l)]
    short = [l for l in listy if len(l.split()) <= 12]
    quoted = sum(len(QUOTED.findall(l)) for l in lines)
    if len(short) >= 5 and len(short) / len(lines) >= 0.5:
        h.append(f"list ({len(short)} short items)")
    if quoted >= 8:
        h.append(f"{quoted} quoted phrases")
    if any(REGEX.search(l) for l in lines):
        h.append("regex")
    n = sum(1 for l in lines if NUMBER_RULE.search(l))
    if n >= 2:
        h.append(f"{n} number rules")
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--max-kb", type=float, default=20, help="budget for SKILL.md in KB (default 20)")
    a = ap.parse_args()
    skill = a.folder / "SKILL.md"
    if not skill.is_file():
        sys.exit(f"no SKILL.md in {a.folder}")
    text = skill.read_text(encoding="utf-8")
    total = len(text.encode("utf-8"))
    print(f"{skill}: {total:,} bytes, about {total // 4:,} tokens, {text.count(chr(10)) + 1} lines")
    print(f"{'bytes':>7} {'share':>6}  section  [hint]")
    flagged = 0
    for title, body in sections(text):
        b = len(body.encode("utf-8"))
        h = hints(body)
        flagged += b if h else 0
        print(f"{b:>7,} {b / total:>6.1%}  {title[:60]}" + (f"  [{', '.join(h)}]" if h else ""))
    print(f"sections with a hint: {flagged:,} bytes ({flagged / total:.0%} of SKILL.md)")
    others = sorted(p for p in a.folder.rglob("*") if p.is_file() and p != skill and "runs" not in p.parts)
    if others:
        print("other files (load only when the skill opens or runs them): " + ", ".join(str(p.relative_to(a.folder)) for p in others[:12]) + (" …" if len(others) > 12 else ""))
    over = total > a.max_kb * 1024
    print(("OVER" if over else "ok") + f": SKILL.md is {total / 1024:.1f} KB, budget {a.max_kb:g} KB")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
