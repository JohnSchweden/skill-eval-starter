---
name: declutter
description: Shrink a bloated SKILL.md without losing quality. Moves word lists, regexes and number rules into a check script, moves rules the model already follows into references, and proves the result with probes and a before/after eval. Use when asked to "declutter", "slim down", "shrink" or "cut tokens from" a skill, or when a SKILL.md is over 500 lines or 5,000 tokens.
---

# Declutter a skill

A skill written for last year's model carries rules this year's model follows on its own, and rules a script could enforce for free. Every one of them costs tokens on every call. This skill removes them from `SKILL.md` and proves nothing was lost.

Work on a copy: `cp -r my-skill my-skill-lean`. The original stays as the baseline. Never edit `prompts.csv` or `checks.txt`: they are the test, and both versions must run against the same bytes (`cmp` them before every eval).

## 1. Measure

```bash
python3 declutter/scripts/measure.py my-skill
```

Prints bytes and share per section, with a hint where a section looks like a list, a regex or a number rule. Exit 1 means `SKILL.md` is over budget (default 20 KB, about 5,000 tokens: the Agent Skills spec's limit). Hints are leads, not verdicts: open each section and decide.

## 2. Find out what the model already does

Run the skill's test and read the **no skill** column first:

```bash
python3 eval.py my-skill
```

A code rule that passes 100% with no skill can't tell any two versions apart, and the part of the skill behind it is dead weight on this model. If every column passes every code rule, a check script will have nothing to send back on this model; it still guards a cheaper or older one.

## 3. Move deterministic rules into `scripts/check.py`

Word lists, banned phrases, punctuation, length and count rules: anything code can decide.

- If the skill ships its own detector or linter, call it; don't rewrite it.
- Contract (the same as `eval.py`'s): answer on stdin, request as `argv[1]`, one `- finding` per line, exit 1 if any.
- Report only findings the model can act on. A whole-text score (rhythm, diversity) names no words to fix, so two fix rounds can't use it.
- Test it on one clean and one dirty text before the eval.

Move the rule text verbatim to `references/<topic>.md` and leave one paragraph in `SKILL.md`: run the script, fix every finding, open the reference only to explain a flag or when the script can't run.

## 4. Probe every judgment section

For each section a script can't check, write one probe in `probes.json`: a short input containing that one pattern, and a yes/no question for the judge ("Does the text still contain …?"). Then:

```bash
python3 declutter/scripts/probe.py my-skill               # no skill
python3 declutter/scripts/probe.py my-skill --with-skill  # skill loaded
```

| No skill | With skill | Do |
|---|---|---|
| 0/3 | any | the model handles it: move the section to `references/` |
| >0 | 0/3 | the section earns its tokens: keep it |
| >0 | still >0 | the rule text doesn't fix it: rewrite it, or move it out and say why |

Open the answers behind every surprising verdict before acting on it: the judge can be strict or wrong.

## 5. Check nothing was lost

Every line of the original must still exist somewhere in the new folder:

```bash
cat my-skill-lean/SKILL.md my-skill-lean/references/*.md | grep -v '^\s*$' | sort -u > /tmp/new.txt
grep -v '^\s*$' my-skill/SKILL.md | sort -u > /tmp/old.txt
comm -23 /tmp/old.txt /tmp/new.txt
```

Only lines you edited on purpose may show up. Then `measure.py my-skill-lean` must exit 0.

## 6. Eval before and after

```bash
python3 eval.py my-skill
python3 eval.py my-skill-lean
```

Compare **before skill** with **after skill + check**: the lean prompt plus the script against the full prompt. The after **skill** column alone will drop on rules whose text moved to the script; that is expected. With 3 runs per request, a difference of one or two runs is noise: look at the no-skill column, which changes between runs with nothing changed.

Run both again on an older or cheaper model (`--cmd` with its model ID). That is where the script has work to do, and where it shows it replaces the moved text.

## 7. Re-probe after every model upgrade

The no-skill baseline goes stale with each release. Rerun step 4 on the new model; sections that drop to 0/3 can leave too.
