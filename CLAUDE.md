# nessus-mask

Reversible pseudonymization for Nessus exports: share a scan with an LLM or any external tool without exposing host names, IPs, domains or client names, then put the real values back.

Design decisions: `docs/design.md`. How the agents work: `docs/agents.md`.

## Stack and commands

Filled in by the first roadmap item (R-00, project bootstrap). Until then the code is the
imported baseline: `nessus_pseudo.py` and `nessus_merge.py`, Python 3.8+, standard library.

```bash
# install:  <command>
# lint:     <command>
# test:     <command>
```

Every agent runs the lint and test commands above before saying its work is done.

## Environment

The owner may work on Windows, macOS or Linux, and `docs/design.md` says which platforms the
project supports. Check the platform before running shell commands. Prefer the Read, Grep
and Edit tools for files, the project's language for scripts, and `scratch/` (git-ignored)
for throwaway files. Unless the design says otherwise, code stays cross-platform: no
hard-coded path separators, text files opened as UTF-8.

## Hard rules

- **Clean repository.** Never write the name of a real employer, client or company anywhere:
  code, examples, fixtures, docs, commit messages, pull requests. Only products the project
  integrates with may be named. Use fictional names (Acme, Example Corp). A local hook checks
  a private denylist, see `scripts/check_denylist.py`.
- **Invented data only.** Tests and examples never contain real personal data, client data
  or other people's information. Use values reserved for examples where they exist (such as
  `example.com` domains or documentation IP ranges) and fictional names elsewhere.
- **Secrets** come from environment variables only: never from command-line arguments or files
  in the repository, never logged, never written to disk.
- **Tests are offline.** No real network calls or paid APIs in tests and CI: use fakes.
- **Dependencies** only when a spec names and justifies them. Prefer the standard library.
- Project-specific hard rules live in `docs/design.md` under "Ground rules" and weigh the same
  as these.

## Agents

Three subagents live in `.claude/agents/`: `pm`, `developer`, `tester`. Each one owns
specific files and must not edit the others' files. The human owner decides the design,
approves the roadmap, accepts risks and merges pull requests; agents never do.

- `/design`: interview the owner and update `docs/design.md`
- `/roadmap`: the pm drafts or updates the roadmap, the owner approves it
- `/feature [R-nn]`: next roadmap item from spec to pull request
- `/status`: where the current run and the roadmap stand

Nobody edits `docs/design.md` except the owner, or the orchestrator during `/design` with the
owner's explicit confirmation.

The owner writes in Italian: reply to them in Italian. Files in the repository stay in English.
