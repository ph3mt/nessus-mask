---
name: roadmap
description: Ask the pm subagent to create or update the roadmap, then get the owner's approval.
argument-hint: "[goals or changes for the roadmap]"
disable-model-invocation: true
---

# /roadmap

You are the orchestrator. The **pm** subagent writes the roadmap; the **owner** (the user)
approves it. You never approve it on the owner's behalf.

Owner input: $ARGUMENTS

1. Make sure you are on an up-to-date `main` with a clean working tree. Create the branch
   `roadmap/YYYY-MM-DD`.
2. Use the **pm** subagent in mode 0 with the owner input (or "create the first roadmap from
   the backlog and the latest reports" if it is empty).
3. Show the owner the pm's summary: milestones, the first three items, the trade-offs. Reply
   in the owner's language. Then ask with a question tool, if you have one:
   - **Approve** → change `Status: draft` to `Status: approved (<today>)` in
     `docs/roadmap.md` yourself.
   - **Change something** → send the owner's feedback to the pm (mode 0 again) and repeat
     this step.
   - **Keep as draft** → leave it as draft; `/feature` will refuse to start until it is
     approved.
4. If the owner wants to accept a known risk (a limitation the tester flagged), add it under
   "Accepted risks" with today's date, only with their explicit words.
5. Commit `roadmap: <approved|draft> YYYY-MM-DD`, push, and open a pull request with the
   summary in the body (`gh pr create`, or give the compare link if `gh` is unavailable).
   Never merge it.
