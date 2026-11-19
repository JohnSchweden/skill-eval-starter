#!/usr/bin/env python3
"""Probe a skill's rules one at a time: which ones does the model already follow without the skill?

Usage:
  python3 declutter/scripts/probe.py path/to/skill-folder               # no skill: what the model does alone
  python3 declutter/scripts/probe.py path/to/skill-folder --with-skill  # same probes, SKILL.md loaded

Reads probes.json from the skill folder: a list of {"id", "section", "text", "q"}.
  text  a short input that contains exactly one pattern the skill's section is about
  q     a yes/no question for the judge: is the pattern still in the answer?

Each probe is sent as "<request>\\n<text>" (default request: "Make this sound less like AI:"),
--reps times, and a judge answers q for every answer. The table shows how often the pattern survived.

How to read it:
  no skill 0/3            the model already handles it: the section can leave SKILL.md
  no skill >0, skill 0/3  the section earns its tokens: keep it
  skill still >0          the rule text doesn't fix it either: rewrite it, or move it out

Same backends as eval.py: --cmd / $AGENT for the model, --judge-cmd / $JUDGE for the judge.
Prints the call count before it starts. No dependencies beyond Python 3.9+.
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MARKER = "[skill used]"
WRAP = ("You can use the skill below. Use it only if the request matches what the skill is for. "
        f"If you use it, write {MARKER} alone on the first line, then answer as the skill says. "
        f"If you don't use it, answer normally and do not write {MARKER}.\n\n<skill>\n{{skill}}\n</skill>\n\n---\n\n")
JUDGE = ("Original:\n{text}\n\nRewrite:\n{answer}\n\nQuestion about the rewrite: {q}\n"
         "Answer YES or NO on the first line, then one sentence.")


def call(cmd, prompt):
    with tempfile.TemporaryDirectory() as tmp:  # empty folder: the agent can't read the skill from disk
        r = subprocess.run(cmd, shell=True, input=prompt, capture_output=True, text=True, encoding="utf-8", cwd=tmp, timeout=600)
    if r.returncode or not r.stdout.strip():
        raise RuntimeError((r.stderr or "empty answer").strip()[:200])
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    ap.add_argument("--with-skill", action="store_true", help="load SKILL.md the way eval.py does")
    ap.add_argument("--cmd", default=os.environ.get("AGENT"), help="model under test (default $AGENT)")
    ap.add_argument("--judge-cmd", default=os.environ.get("JUDGE"), help="judge (default $JUDGE, else --cmd)")
    ap.add_argument("--request", default="Make this sound less like AI:", help="the line put before each probe text")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    if not a.cmd:
        sys.exit("set --cmd or $AGENT (see docs/backends.md)")
    judge = a.judge_cmd or a.cmd
    probes = json.loads((a.folder / "probes.json").read_text(encoding="utf-8"))
    wrap = WRAP.format(skill=(a.folder / "SKILL.md").read_text(encoding="utf-8")) if a.with_skill else ""
    stage = "skill" if a.with_skill else "no-skill"
    out = a.folder / "runs" / f"probes-{stage}-{datetime.datetime.now():%Y%m%d-%H%M%S}"
    out.mkdir(parents=True)

    def job(pk):
        p, k = pk
        try:
            ans = call(a.cmd, f"{wrap}{a.request}\n{p['text']}\nReply with only the final text.")
            ans = re.sub(r"^[*_`\s]*" + re.escape(MARKER) + r"[*_`]*\s*", "", ans)
            verdict = call(judge, JUDGE.format(text=p["text"], answer=ans, q=p["q"]))
        except Exception as e:  # one failed call shouldn't sink the run
            (out / f"{p['id']}-{k + 1}.txt").write_text(f"ERROR {e}\n", encoding="utf-8")
            return p["id"], None
        (out / f"{p['id']}-{k + 1}.txt").write_text(f"{ans}\n\n=== judge ===\n{verdict}\n", encoding="utf-8")
        return p["id"], verdict.lstrip("*`\"' ").upper().startswith("YES")

    jobs = [(p, k) for p in probes for k in range(a.reps)]
    print(f"{len(jobs)} model calls + {len(jobs)} judge calls ({stage}) ...", file=sys.stderr, flush=True)
    res = {}
    with ThreadPoolExecutor(a.workers) as pool:
        for pid, kept in pool.map(job, jobs):
            res.setdefault(pid, []).append(kept)
    print(f"{'probe':24} still there  section   ({stage}, {a.reps} runs each)")
    for p in probes:
        r = res[p["id"]]
        err = r.count(None)
        cell = f"{sum(x is True for x in r)}/{len(r) - err}" + (f" ({err} err)" if err else "")
        print(f"{p['id']:24} {cell:12} {p.get('section', '')}")
    print(f"Answers and judge reasons in {out}")


if __name__ == "__main__":
    main()
