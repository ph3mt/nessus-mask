---
name: feature
description: Take the next roadmap item (or a given one) through the PM, tester and developer subagents, from spec to pull request.
argument-hint: "[roadmap item id, e.g. R-03, or empty for the next one]"
disable-model-invocation: true
---

# /feature

You are the orchestrator. You do not write specs, tests or code yourself: you delegate each
step to the right subagent, pass files between them, keep the run log, and handle git.
Talk to the owner in their language, one short line per phase.

Requested item: $ARGUMENTS

## 0. Preconditions

- Clean working tree on an up-to-date `main`. Otherwise stop and tell the owner.
- `docs/roadmap.md` exists and says `Status: approved`. Otherwise stop and tell the owner to
  run `/roadmap` first.
- If no item was given, take the first item with status `todo` in the current milestone.
  If the owner described a feature in words instead of an id, ask the pm (mode 1) whether it
  matches a roadmap item; if it does not, stop: it must go through `/roadmap` first.

## The run log

Create `docs/runs/NNN-slug.md` as soon as the spec number is known, and update it **after
every phase**, before moving on. Commit it together with each phase's commit. It is how the
owner follows the run, so write for a person, not for a machine:

```markdown
# Run NNN: Title

Roadmap item: R-nn · Branch: feature/NNN-slug · Started: <date time>

| # | Phase | Agent | Result | When |
|---|-------|-------|--------|------|
| 1 | Spec | pm | 6 functional + 3 security criteria | 15:02 |
| 2 | Acceptance tests | tester | 24 tests, all failing as expected | 15:10 |

## Notes
- One line per notable event: a disagreement, a blocking finding, a fix round, a question
  to the owner and its answer.
```

## 1. Spec (pm, mode 1)

Use the **pm** subagent with the roadmap item. If it answers `SPEC: blocked`, stop and
relay the reason. Read the spec yourself; if an open question changes the scope a lot, ask
the owner before going on.

Create the branch `feature/NNN-slug`, create the run log, commit: `spec(NNN): <title>`.

## 2. Acceptance tests (tester, phase 1)

Use the **tester** subagent in phase 1. Check that the new tests fail for the right reason.
Update the log. Commit: `test(NNN): acceptance tests`.

## 3. Implementation (developer)

Use the **developer** subagent with the spec and the acceptance test path. Then run
the lint and test commands from `CLAUDE.md` yourself to confirm its claims (on R-00, the
commands the developer just wrote there). Update the log. Commit:
`feat(NNN): <title>`.

If the developer says an acceptance test is wrong, send its argument to the **pm**: the pm
decides whether the spec changes (then the tester updates the test) or the test stands.
Record the decision in the log.

## 4. Verification (tester, phase 2)

Use the **tester** subagent in phase 2: functional and security. Update the log with both
results. Commit: `test(NNN): verification report`.

If `VERDICT: FAIL`, send the report to the **developer** (commit `fix(NNN): ...`), then back
to the **tester** phase 2. At most **two** fix rounds. After that, stop, push the branch,
and tell the owner what still fails.

## 5. Acceptance (pm, mode 2)

Use the **pm** subagent with the spec, the report, and `git diff main...HEAD`. Commit:
`docs(NNN): accepted` or `docs(NNN): rejected`.

Check the pm's verdict against the report yourself: if the report has any `[blocking]`
finding or a Security FAIL and the pm still accepted, that is a process error. Do not open
the pull request; tell the owner and quote both.

If `VERDICT: REJECTED` because of a fixable problem, run one more developer and tester round,
then the pm again. If the pm recommends an accepted risk, stop and ask the owner: only they
can add it to the roadmap's "Accepted risks" (via `/roadmap`).

## 6. Pull request

Push the branch and open a pull request against `main` (`gh pr create`; if `gh` is missing
or not logged in, give the `https://github.com/<owner>/<repo>/compare/main...<branch>` link).
Title: `NNN: <title>`. Body: roadmap item, problem, the criteria table with results, the
functional and security verdicts, the number of fix rounds, the pm verdict. Never merge.

## 7. Summary for the owner

In a few lines, in their language: the PR link, what each agent did, fix rounds, what was
added to the backlog, and the next roadmap item. Point out one moment where the agents
disagreed or caught each other's mistake: that is the most useful thing to learn from a run.
