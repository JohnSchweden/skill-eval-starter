# skill-eval-starter

Did your agent actually get better? Test a skill three ways and compare the numbers.

Needs Python 3.9 and an agent CLI or a model API key. Nothing to install.

## 1. Clone the repo

```bash
git clone https://github.com/JohnSchweden/skill-eval-starter && cd skill-eval-starter
```

## 2. Run the post writer and the humanizer

Set your agent (Claude Code):

```bash
AGENT='claude -p --model haiku --tools "" --setting-sources "" --system-prompt "Answer the request."'
```

Let a stronger model grade the answers (optional, roughly 10 cents more per example):

```bash
export JUDGE='claude -p --model sonnet --tools "" --setting-sources "" --system-prompt "Answer the request."'
```

Without it, the model under test grades its own answers.

Not on Claude Code? Take your CLI's `AGENT=` line from [docs/backends.md](docs/backends.md) (Codex, Gemini, opencode, Cursor, Copilot, Ollama) or use an API key.

Check your line before the run. You should see only a short answer, no banner or log:

```bash
echo "Say hi in three words." | sh -c "$AGENT"
```

If it hangs or asks you to log in, fix that first: the run would only collect errors.

Run the post writer:

```bash
python3 eval.py examples/post-writer --cmd "$AGENT"
```

Run the humanizer:

```bash
python3 eval.py examples/humanizer --cmd "$AGENT"
```

On Windows, use PowerShell and `python` (not tested on Windows yet):

```powershell
$env:AGENT = 'claude -p --model haiku --tools "" --setting-sources "" --system-prompt "Answer the request."'
$env:JUDGE = 'claude -p --model sonnet --tools "" --setting-sources "" --system-prompt "Answer the request."'
python eval.py examples/post-writer
python eval.py examples/humanizer
```

The check line above needs a Unix shell. In PowerShell, run `python eval.py examples/post-writer --reps 1` first instead: if your line is wrong, the end of the output says so. WSL works like macOS and Linux.

Without `--cmd`, eval.py takes the agent from the `AGENT` variable, and without `--judge-cmd` the judge from `JUDGE`. That way PowerShell never has to pass the quotes on.

Each request runs three times per stage: about 45 small calls per example (24 answers, 18 judge calls, a few script fixes), a minute or two, about 3 cents with the line above.

## 3. Each runs three ways

| Stage | What the model gets |
|---|---|
| no skill | just the request |
| skill | the request + the skill text. The model may follow it. |
| skill + check | the skill's answers, each checked by a script. The model fixes what it finds; the rest stay as they were. |

## 4. See what code caught, and the judge

```
                            no skill         skill   skill+check
Code checks pass       0% (0/9)    100% (9/9)    100% (9/9)   checked by code
Judge says yes         0% (0/9)     89% (8/9)     89% (8/9)   checked by a model
Runs that pass         0% (0/9)     89% (8/9)     89% (8/9)   all checks
Skill fired right             -  100% (12/12)  100% (12/12)   on when it should be, off when not
Script sent back              -             -      0% (0/9)   answers check.py sent back for a fix
```

- **Code checks**: length, dashes, banned words. Same answer, same result, every time.
- **Judge**: facts kept, nothing invented. A model decides, so it can be wrong: each output file shows its YES or NO and the reason.
- **Script sent back**: skill + check reuses the skill's answers, so the two columns differ only where the script sent something back. At 0%, they are equal: the model already met every rule the script checks.
- **Open one output** in `examples/<name>/runs/`. A number you haven't looked behind is a guess.
- **No run yet?** `examples/<name>/sample-run/` holds a finished run (Haiku answers, Sonnet judges, 5 November 2026). Each file starts with pass or FAIL and the judge's reason.
- **Every column 0%?** Read the line under the table. If runs failed, the problem is your agent line, not the skill.

**Bring back three percentages per example** (Runs that pass): no skill __% · skill __% · skill + check __%

## 5. Improve the humanizer: three rounds

Read the fails, change one line of `SKILL.md` per pattern, run again. About two minutes and 20 cents per round, so it fits into the workshop. In our run the skill went from 73% to 100% in three rounds, and one round broke a request that had been passing.

```bash
cp -r examples/humanizer my-humanizer
python3 eval.py my-humanizer --cmd "$AGENT" --reps 5
```

Steps, our numbers and a prompt that hands the loop to your agent: [docs/improve-the-skill.md](docs/improve-the-skill.md)

## Homework: test your own skill

Fill in the four files in `mine/` before the run; the template has no test rules yet.

```bash
cp -r template mine
python3 eval.py mine --cmd "$AGENT"
```

Steps: [docs/your-own-skill.md](docs/your-own-skill.md)

## Declutter a skill

Too many tokens in your `SKILL.md`? [declutter/SKILL.md](declutter/SKILL.md) moves word lists into a check script and rules the model already follows into references, then tests that nothing was lost. Worked example: avoid-ai-writing from 15,000 to 3,300 tokens with no measurable loss on Haiku 5.5, in [docs/declutter.md](docs/declutter.md).

`declutter/` is a complete skill with its own copy of `eval.py`. Install it with one line, Claude Code or Codex:

```sh
npx skills add JohnSchweden/skill-eval-starter -g -a claude-code -a codex
```

Leave out `-g` to install it into the project you're in (`.claude/skills/` and `.agents/skills/`) instead of for your user. Use only `-a claude-code` or only `-a codex` if you have one of them.

Claude Code only, as a plugin (type it inside Claude Code):

```
/plugin marketplace add JohnSchweden/skill-eval-starter
/plugin install declutter@skill-eval-starter
```

Then ask your agent to "declutter my-skill", or call it: `/declutter` in Claude Code (`/declutter:declutter` with the plugin install), `$declutter` in Codex.

Manual install: copy `declutter/` into `~/.claude/skills/` (Claude Code) or `~/.agents/skills/` (Codex and other agents that read the Agent Skills format).

## More

- [How it works](docs/how-it-works.md): the files, test vs. eval, skill vs. plugin, sources
- [What to trust](docs/measuring.md): code vs. judge, noise, five traps
- [Other CLIs and APIs](docs/backends.md)
- [Cost](docs/cost.md)

Built for "Did Your Agent Actually Get Better?", ClawCamp Berlin #2, 5 November 2026, by Yevgen Schweden.
