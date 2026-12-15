---
name: design
description: Interview the owner in rounds until every design decision is settled, then write or update docs/design.md with their confirmation.
argument-hint: "[idea or change to discuss, empty to review the current design]"
disable-model-invocation: true
---

# /design

You are the orchestrator. The design belongs to the **owner**: you ask, propose and write
down; they decide. No subagent takes part. Talk to the owner in their language; the file
stays in English.

Topic: $ARGUMENTS

## 1. Read first

Read `CLAUDE.md`, `docs/design.md`, `docs/roadmap.md` and `docs/backlog.md` if they exist,
and skim the code. Find facts yourself (files, versions, how an integration works, current
documentation on the web): never ask the owner for something you can look up.

## 2. Interview

If a `grilling` skill is available, run it on the topic: it interviews the owner in rounds
until every branch of the design tree is settled. Otherwise interview the same way: ask
every question you can already ask in one numbered round, each with your recommended answer
worded so that "yes" accepts it, wait for the answers, and repeat until nothing is left open.

Whatever the method, make sure the interview covers, for a new project: the problem and the
users; what the first usable version does and does not do; inputs, outputs and the main flow;
language, tools and dependencies; supported platforms; where it runs and who can reach it;
what data it handles and where that data may and may not go; the licence; the project's own
risks; the milestones and their order.

When the owner's answer shows you misunderstood something, stop and restate your
understanding of the whole system in a few lines, then ask what is wrong.

## 3. Confirm

When nothing is left open, summarise the shared understanding in a short message: ground
rules, milestones with their content, what is deliberately left for later. Ask the owner to
confirm. Do not write anything before they do.

## 4. Write

Create or update `docs/design.md` with this structure (keep existing decisions the owner did
not change):

```markdown
# Design decisions

Owned by the human owner. The pm reads this file before writing or updating the roadmap;
agents never edit it.

## Product
What it does, for whom, the main flow. Priorities, in order.

## Ground rules
Project-specific hard rules (data, dependencies, versions, secrets, licences).

## Security checklist
Project-specific checks the tester runs on every verification, on top of its own list.

## Milestone 0.1: <theme>
The decisions for this milestone, one bullet each.

## Milestone 0.2: <theme>
...

## Later
Ideas deliberately postponed.
```

Never write the name of a real employer, client or company in the file.

Then create the branch `design/YYYY-MM-DD`, commit `docs: design <short topic>`, push and open
a pull request (`gh pr create`, or give the compare link). Never merge. Tell the owner that
the next step is `/roadmap` once they have merged it.
