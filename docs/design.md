# Design decisions

Owned by the human owner. The pm reads this file before writing or updating the roadmap;
agents never edit it.

Written from the existing scripts (baseline imported at repository creation) and confirmed
by the owner.

## Product

nessus-mask lets a security practitioner hand a Nessus export (`.nessus`,
NessusClientData_v2) to a language model or any external tool without exposing the
identifiers of the scanned environment, then map the result back to the real hosts.

Main flow: optional `merge` of several scans, `anonymize` (shared file + local map),
external work on the anonymized file, `restore` on top of the original file.

The tool is agnostic about what happens between anonymize and restore: it never calls a
model itself and ships no prompts or skills.

Priorities, in order: no real identifier leaves the machine; restore is lossless;
convenience.

## Ground rules

- Python 3.8+, standard library only, cross-platform (Windows, macOS, Linux).
- Runs fully offline; no network calls, ever.
- The map file and the original scan never enter the repository; `.gitignore` blocks
  `*.nessus`, `*.map.json`, anonymized outputs and `terms.txt` outside `tests/`.
- Test fixtures are synthetic: documentation IP ranges (192.0.2.0/24, 198.51.100.0/24,
  203.0.113.0/24), `.example` domains, fictional company names.
- Licence: MIT.

## Security checklist

- No real value from the map appears in the anonymized output (masked fields and
  attributes included).
- The anonymized output contains no `Policy` content and no `HostProperties`.
- Restore never writes a token into the final file without warning.
- Hostile XML (huge files, entity expansion, malformed input) is refused cleanly.
- The map file is never printed to the console.

## Milestone 0.1: baseline under test

- Package layout and CLI kept compatible with the current commands.
- Acceptance tests for anonymize, restore and merge on synthetic scans.
- CI on Windows, macOS and Linux.
- Safe XML parsing (entity expansion).

## Milestone 0.2: coverage

- IPv6 masking.
- Usernames and paths commonly found in `plugin_output` (Windows and Unix).
- A `check` command that scans an anonymized file for leftovers before sharing.

## Later

- CSV export support.
- Packaging on PyPI.
