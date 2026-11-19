# Declutter: avoid-ai-writing from 15,000 to 3,250 tokens

The steps are in [declutter/SKILL.md](../declutter/SKILL.md). This page is the worked example and its numbers.

[avoid-ai-writing](https://github.com/conorbronsdon/avoid-ai-writing) by Conor Bronsdon (MIT, SKILL.md version 3.9.0, detector 3.4.0) is a thorough skill: 648 lines of patterns, word tiers, context profiles and voice profiles. It also ships its own detector, `detector/patterns.js`, which its SKILL.md mentions but never tells the model to run.

## Three versions

| Folder | SKILL.md | What changed |
|---|---|---|
| `examples/avoid-ai-writing-before` | 60,322 bytes, about 15,000 tokens, 648 lines | the original, verbatim |
| `examples/avoid-ai-writing-after` | 16,135 bytes, about 4,000 tokens, 183 lines | word lists, transitions, phrases, formatting and chatbot artifacts moved to `scripts/check.py` (runs the skill's own detector) and `references/`; modes, rhythm, severity tiers and profiles moved to `references/` |
| `examples/avoid-ai-writing-lean` | 13,051 bytes, about 3,250 tokens, 153 lines | also without the 6 sections Haiku 5.5 fixes on its own and the 2 the skill doesn't fix either (probes below) |

All three share `prompts.csv`, `checks.txt` and `scripts/check.py`, byte for byte. Every line of the original is still in each folder, in `SKILL.md` or `references/`. `check.py` needs Node 18+ for the detector; everything else is the Python standard library.

## Eval, Haiku 5.5 (Sonnet 5.5 judges), 3 runs per request

| SKILL.md | No skill | Skill | Skill + check | Fired right | Script sent back |
|---|---|---|---|---|---|
| 15,000 tokens | 22% | 44% | 44% | 12/12 | 0/9 |
| 6,750 tokens (first cut) | 56% | 33% | 33% | 11/12 | 0/8 |
| 4,000 tokens | 22% | 67% | 67% | 12/12 | 0/9 |
| 3,250 tokens | 33% | 78% | 78% | 11/12 | 0/8 |

Code checks passed 100% in every column, including no skill. Every fail is the judge's rule (no invented facts), which no word list addresses. The no-skill column moved from 22% to 56% with nothing changed, so read the ranking as noise: the claim the data supports is that 78% fewer tokens cost nothing measurable.

## Eval, Haiku 4.5 (Sonnet 5.5 judges)

| SKILL.md | Code checks: no skill | Skill | Skill + check | Script sent back |
|---|---|---|---|---|
| 15,000 tokens | 56% | 67% | **89%** | 4/9 |
| 4,000 tokens | 56% | 44% | **89%** | 5/8 |

On the older model the script has work: it sent back about half the answers, mostly for em dashes. Without its word lists the 4,000-token skill alone drops to 44%; with the script it matches the full skill plus script, and beats the full skill alone.

Same 7 clean-up requests, no skill, 3 runs each: Haiku 4.5 failed the code rules in 13 of 21 answers, Haiku 5.5 in 0 of 21. The deterministic half of the skill was written for models like 4.5.

## Probes: which sections still earn their tokens (Haiku 5.5)

One short input per pattern, "Make this sound less like AI", 3 runs, a Sonnet 5.5 judge asks whether the pattern is still there. `examples/avoid-ai-writing-lean/probes.json`, run with `declutter/scripts/probe.py`.

| Pattern | No skill | Lean skill | Decision |
|---|---|---|---|
| Copula avoidance, synonym cycling, promotional language, inline-header lists, hyphenated pairs, excessive structure | 0/3 each | – | moved: the model fixes them alone |
| Hedges and intensifiers, rule of three, false ranges, speculative gap-filling, teaser hooks, treadmill, patch vs. rewrite | 1–3/3 | 0/3 each | kept |
| "Not X, it's Y", vague endorsements, LinkedIn cadence, padded numbered lists | 3/3 | 1/3 each | kept |
| Name-dropping | 3/3 | 2/3 | moved: the fix needs facts the input lacks |
| Paragraph order, missing bridges | 3/3 | 3/3 | moved: same reason |

The model drops words and formatting on its own. It keeps shapes (contrasts, cadence, padding, hedged guesses), treating them as content. That is what is left for the prompt; word lists belong in the script.

Runs on 19 November 2026 with `claude -p` (`haiku` = claude-haiku-5-5, `sonnet` = claude-sonnet-5-5, plus claude-haiku-4-5).
