# How this project is built with agents

Every feature goes through three [Claude Code subagents](https://code.claude.com/docs/en/sub-agents)
that play a small software team, steered by a human owner. The definitions live in
`.claude/agents/`, the workflows in `.claude/skills/`.

## The team

| Role | Owns | Can write | Never touches |
|---|---|---|---|
| owner (human) | the design, priorities and the final merge | `docs/design.md`, approves the roadmap, accepts risks, merges PRs | |
| `pm` | what to build, in which order, and whether it is done | `docs/roadmap.md`, `docs/backlog.md`, `docs/specs/` | code, tests, design |
| `tester` | proof that it works **and** that it is safe | acceptance tests, `docs/reports/` | source code, specs, roadmap, design |
| `developer` | how it is built | source code, unit tests, `README.md` | specs, acceptance tests, reports, roadmap, design |

The main Claude Code session is the orchestrator: it calls each agent in turn, passes files
between them, keeps a run log and handles git. Agents talk only through files in the
repository, so every handoff is visible in the commit history.

## Commands

| Command | What it does |
|---|---|
| `/design [topic]` | interviews the owner in rounds and records the decisions in `docs/design.md` |
| `/roadmap [goals]` | the pm proposes milestones and items from the design; the owner approves |
| `/feature [R-nn]` | takes the next (or given) roadmap item from spec to pull request |
| `/status` | plain-language summary of the current run, the roadmap and the next step |

## The flow

```text
/design ───── owner decides, docs/design.md ───── owner merges
/roadmap ──── pm drafts docs/roadmap.md ───────── owner approves
                                                       │
/feature ──────────────────────────────────────────────┘
   ├─ pm ─────────── checks the item is on the approved roadmap
   │                 writes docs/specs/NNN-slug.md: functional (AC) + security (SEC) criteria
   ├─ tester ─────── writes acceptance tests from the spec only (they fail)
   ├─ developer ──── implements until all tests pass
   ├─ tester ─────── functional verification + security checklist → docs/reports/NNN-slug.md
   │      └─ FAIL? ─ back to developer (max 2 rounds)
   ├─ pm ─────────── accepts only with no blocking finding
   └─ orchestrator ─ opens a pull request ──── owner reviews and merges

every phase is logged in docs/runs/NNN-slug.md
```

## Rules that keep it honest

- **The design belongs to the owner.** The pm follows it and can only argue against it in
  writing.
- **The roadmap is the contract.** `/feature` refuses unplanned work; the only exception is a
  newly found security problem.
- **The tester writes tests before the code exists**, from the spec alone. Tests written after
  reading the implementation tend to confirm what the code does instead of what it should do.
- **Two verdicts, both required.** Functional and security results are reported separately.
- **A security finding blocks acceptance.** It cannot be parked in the backlog. Only the owner
  can accept a risk, in writing, in the roadmap's "Accepted risks" section.
- **The developer cannot edit acceptance tests.** Disagreements go to the pm, who owns the
  requirement. Nobody grades their own work.
- **The orchestrator double-checks the pm.** If the pm accepts a run whose report has a
  blocking finding, the pull request is not opened.
- **Clean repository.** No real company names anywhere, enforced by the agents' rules and by a
  private local denylist hook.
- **One commit per role** (`spec`, `test`, `feat`, `fix`, `docs`) makes each agent's
  contribution easy to audit.

## Lessons from the runs

Add one line per run where the agents disagreed or caught each other's mistake: it is the
most useful record of how the process works in practice.

## Running it

Requirements: Git (on Windows, [Git for Windows](https://git-scm.com/download/win), which gives
Claude Code a Bash shell), and the [GitHub CLI](https://cli.github.com/) so pull requests open
automatically.

```bash
git clone <this repository>
cd <folder>
git config core.hooksPath .githooks
claude
```

The git command enables the private denylist hook: put the names that must never appear in
any repository in `~/.config/progettigit/denylist.txt` (on Windows `~` is `%USERPROFILE%`),
one per line.

Then, inside Claude Code: `/design`, `/roadmap`, approve it, `/feature`, and `/status`
whenever you want to know what is going on.
