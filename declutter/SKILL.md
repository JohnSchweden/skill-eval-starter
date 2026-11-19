---
name: declutter
description: Shrink a bloated SKILL.md without losing quality. Moves word lists, regexes and number rules into a check script, moves rules the model already follows into references, and tests the result with probes and a before/after eval. Use when asked to "declutter", "slim down", "shrink" or "cut tokens from" a skill, or when a SKILL.md is over 500 lines or 5,000 tokens.
---

# Declutter a skill

A skill written for last year's model carries rules this year's model follows on its own, and rules a script could enforce for free. Every one of them costs tokens on every call. This skill removes them from `SKILL.md` and tests that nothing was lost.

The three scripts are in this skill's `scripts/` folder; call them by their full path (written `scripts/…` below). They need Python 3.9+ and nothing else. `eval.py` and `probe.py` call the model through a CLI: pass `--cmd` and `--judge-cmd`, or set `$AGENT` and `$JUDGE`, for example:

```bash
export AGENT='claude -p --model haiku --tools "" --setting-sources "" --system-prompt "Answer the request."'
export JUDGE='claude -p --model sonnet --tools "" --setting-sources "" --system-prompt "Answer the request."'
```

Both print their call count before they start. Tell the user the count and wait for a yes before every eval or probe run.

Work on a copy: `cp -r my-skill my-skill-lean`. The original stays as the baseline.

## 0. The test

`eval.py` needs two files next to `SKILL.md`, and both versions must use the same bytes (`cmp` them before every eval):
- `prompts.csv`: `id,should_trigger,prompt`, a few requests the skill should handle and one it should stay off.
- `checks.txt`: one rule per line: `max_words N`, `max_chars N`, `must_match REGEX`, `must_not_match REGEX`, `judge QUESTION`.

If the skill has no test yet, write it with the user before changing anything, and never edit it afterwards. Include some rules the skill text does not list, so the test checks the goal and not the skill's own word list.

## 1. Measure

```bash
python3 scripts/measure.py my-skill
```

Prints bytes and share per section, with a hint where a section looks like a list, a regex or a number rule. Exit 1 means `SKILL.md` is over budget (default 20 KB, about 5,000 tokens: the Agent Skills spec's limit). Hints are leads, not verdicts: open each section and decide.

## 2. Find out what the model already does

Run the test and read the **no skill** column first:

```bash
python3 scripts/eval.py my-skill
```

A code rule that passes 100% with no skill can't tell any two versions apart, and the part of the skill behind it does nothing on this model. Use the weakest model the skill will actually run on: a rule the newest model follows may still be needed on a cheaper one.

## 3. Move deterministic rules into `scripts/check.py`

Word lists, banned phrases, punctuation, length and count rules: anything code can decide. The check lives in the skill being decluttered (`my-skill-lean/scripts/check.py`).

- If the skill ships its own detector or linter, call it; don't rewrite it.
- Contract: answer on stdin, request as `argv[1]`, one `- finding` per line, exit 1 if any. `eval.py` runs it on every answer and lets the model fix what it reports, at most twice.
- Report only findings the model can act on. A whole-text score (rhythm, diversity) names no words to fix.
- Test it on one clean and one dirty text before any eval.

Move the rule text verbatim to `references/<topic>.md` and leave one paragraph in `SKILL.md`: run the script, fix every finding, open the reference only to explain a flag or when the script can't run.

## 4. Probe every judgment section

For each section a script can't check, add one probe to `my-skill-lean/probes.json`: a short input containing that one pattern, and a yes/no question for the judge.

```json
[{"id": "false-ranges", "section": "False ranges",
  "text": "Our podcast covers everything from the Big Bang to dark matter. Episodes are 30 minutes long.",
  "q": "Does the text still contain a sweeping \"from X to Y\" range pairing unrelated extremes?"}]
```

```bash
python3 scripts/probe.py my-skill-lean               # no skill
python3 scripts/probe.py my-skill-lean --with-skill  # skill loaded
```

`--request` sets the line before each probe text (default "Make this sound less like AI:"); use a request the skill really fires on.

| No skill | With skill | Do |
|---|---|---|
| 0/3 | any | the model handles it: move the section to `references/` |
| >0 | 0/3 | the section earns its tokens: keep it |
| >0 | still >0 | the rule text doesn't fix it: rewrite it, or move it out and say why |

Probe on the weakest model the skill will run on (`--cmd`). Open the answers behind every surprising verdict before acting on it: the judge can be strict or wrong. Leave a one-line pointer in `SKILL.md` for every section you move.

## 5. Check nothing was lost

Every line of the original must still exist in the new folder:

```bash
cat my-skill-lean/SKILL.md my-skill-lean/references/*.md | grep -v '^\s*$' | sort -u > /tmp/new.txt
grep -v '^\s*$' my-skill/SKILL.md | sort -u > /tmp/old.txt
comm -23 /tmp/old.txt /tmp/new.txt
```

Only lines you edited on purpose may show up. Then `python3 scripts/measure.py my-skill-lean` must exit 0.

## 6. Eval before and after

```bash
python3 scripts/eval.py my-skill
python3 scripts/eval.py my-skill-lean
```

Compare **before skill** with **after skill + check**: the lean prompt plus the script against the full prompt. The after **skill** column alone drops on rules whose text moved to the script; that is expected. With 3 runs per request, a difference of one or two runs is noise: the no-skill column changes between runs with nothing changed. Report "no measurable loss", not "better", unless the gap holds over more runs (`--reps 5`).

Run both again on an older or cheaper model. That is where the script has work to do, and where it shows it replaces the moved text.

## 7. Re-probe after every model change

The no-skill baseline goes stale with each release, and with each switch to a cheaper model. Rerun step 4 then: sections that drop to 0/3 can leave; sections that come back to life return from `references/`.
