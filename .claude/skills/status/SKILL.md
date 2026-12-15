---
name: status
description: Explain in plain words where the project and the current agent run stand.
disable-model-invocation: true
---

# /status

Explain to the owner, in their language and in plain words, where things stand. Read only:
change nothing, run no tests, call no subagent.

Look at:

- `git branch --show-current`, `git status --short`, `git log --oneline -15`
- `docs/roadmap.md`: status (draft or approved), current milestone, items and their status
- the newest file in `docs/runs/`: the phases done, the one in progress, the verdicts
- the newest spec in `docs/specs/` and report in `docs/reports/`: verdicts and `[blocking]`
  findings
- `gh pr list` if `gh` is available

Answer in this order, short:

1. **Right now**: which run is active (spec number and title) and its current phase, or
   "no run in progress".
2. **What each agent did** in that run, one line each, in non-technical words.
3. **Problems**: blocking findings, rejected verdicts, or anything waiting for the owner
   (a roadmap to approve, a pull request to merge, a question).
4. **Roadmap**: current milestone, done / total items, and the next item.
5. **Next step for the owner**: one concrete action.
