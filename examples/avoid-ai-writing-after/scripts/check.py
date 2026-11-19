#!/usr/bin/env python3
"""avoid-ai-writing's deterministic part: its own detector (detector/patterns.js), run on every answer.

Reads the answer on stdin. Prints one "- finding" per AI tell the detector can point at in the text,
exits 1 if there are any. Needs Node 18+ (the detector is JavaScript); everything else is stdlib.

Only span-level findings fail the answer: each one quotes the words to change, so the model can fix it.
Whole-text scores (rhythm, vocabulary diversity, punctuation spread) are skipped: two fix rounds
can't act on a score.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

DETECTOR = Path(__file__).resolve().parent.parent / "detector" / "patterns.js"
WHOLE_TEXT = {"uniformity", "low-ttr", "punct-distribution", "fnword-trigram-entropy",
              "cross-para-burstiness", "smart-punct-signature", "normalization-flag"}
# The detector flags "features" as AI vocabulary even when it means product features.
SKIP_TEXT = {"features"}
JS = ("const D=require(process.argv[1]);let t='';process.stdin.on('data',c=>t+=c)"
      ".on('end',()=>console.log(JSON.stringify(D.analyzeText(t).issues)))")

if not shutil.which("node"):
    sys.exit("check.py needs Node 18+ on PATH to run detector/patterns.js")
text = sys.stdin.read()
r = subprocess.run(["node", "-e", JS, str(DETECTOR)], input=text, capture_output=True, text=True, check=True)
issues = [i for i in json.loads(r.stdout)
          if i.get("type") not in WHOLE_TEXT and i.get("text") and i["text"].lower() not in SKIP_TEXT]
# The skill's "self-labeling significance" rule, which the detector doesn't cover:
# a line that points back at an item and calls it the clever / key / contrarian one.
LABEL = re.compile(
    r"\b(?:that|this|the (?:last|first|second|third|final|\w+th))(?: \w+){0,2} (?:is|was) the (?:real |actual )?"
    r"(?:contrarian|clever|surprising|counterintuitive|interesting|key|important|unusual|smart|brilliant|real|actual)\b"
    r"|\bhere(?:'s| is) where it gets (?:clever|interesting|good)\b", re.I)
for m in LABEL.finditer(text):
    issues.append({"type": "self-labeling", "text": m.group(0), "suggestion": "cut the label; let the content show it"})
for i in issues:
    hint = f" (try: {i['suggestion']})" if i.get("suggestion") else ""
    print(f"- {i['type']}: \"{i['text'][:60]}\"{hint}")
sys.exit(1 if issues else 0)
