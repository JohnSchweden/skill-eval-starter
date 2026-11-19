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

# Three of the skill's structure rules that newer models follow on their own but older ones may not.
# Inline-header lists: a bullet whose bold label is repeated as its first word ("**Speed:** Speed improved").
for m in re.finditer(r"^\s*(?:[-*+]|\d+\.)\s+\*\*([A-Za-z]+)[^*\n]*\*\*:?\s+\1\b", text, re.M | re.I):
    issues.append({"type": "inline-header", "text": m.group(0).strip(), "suggestion": "drop the bold label, start with the point"})
# Hyphenated pairs: three or more hyphenated modifiers stacked with commas ("high-quality, well-architected, future-proof").
for m in re.finditer(r"\b[a-z]+(?:-[a-z]+)+,\s+[a-z]+(?:-[a-z]+)+,\s+(?:and\s+)?[a-z]+(?:-[a-z]+)+\b", text, re.I):
    issues.append({"type": "hyphen-stack", "text": m.group(0), "suggestion": "keep the one modifier that matters"})
# Excessive structure: generic scaffolding headings, or more than 3 headings in under 300 words.
heads = re.findall(r"^#{1,6}\s+(.+)$", text, re.M)
generic = [h for h in heads if re.fullmatch(r"(?i)(overview|key points|summary|conclusion|introduction|details)\W*", h.strip())]
if generic:
    issues.append({"type": "generic-heading", "text": ", ".join(generic), "suggestion": "use headings that say something, or none"})
if len(heads) > 3 and len(text.split()) < 300:
    issues.append({"type": "too-many-headings", "text": f"{len(heads)} headings in {len(text.split())} words", "suggestion": "merge into prose"})
for i in issues:
    hint = f" (try: {i['suggestion']})" if i.get("suggestion") else ""
    print(f"- {i['type']}: \"{i['text'][:60]}\"{hint}")
sys.exit(1 if issues else 0)
