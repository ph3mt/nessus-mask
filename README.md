# nessus-mask

Reversible pseudonymization for Nessus exports: share a scan with an LLM or any external
tool without exposing host names, IPs, domains or client names, then put the real values back.

> Work in progress. Built with a small team of AI agents (product manager, developer,
> tester) steered by a human owner: see [docs/agents.md](docs/agents.md).

## Why

Rewriting findings, triaging results or drafting a report with a language model is fast,
but a `.nessus` file is full of identifiers that should not leave your machine.
nessus-mask swaps them for stable tokens (`HOST_001`, `IP_001`, `DOMAIN_001`, `MAC_001`,
`CLIENT_001`), keeps the mapping on your machine, and restores the real values once the
work comes back.

## Workflow

```text
scan.nessus ──anonymize──> scan_anon.xml ──> your LLM / tool ──> scan_anon_mod.xml
     │                     scan.map.json (stays local)                │
     └──────────────────────────── restore ───────────────────────────┘
                                       │
                                scan_mod.nessus
```

1. **(Optional) merge** several scans of the same scope into one file:

   ```bash
   python3 nessus_merge.py scanA.nessus scanB.nessus -o merged.nessus
   ```

   Hosts are matched by IP, duplicate findings are kept once from the most recent scan,
   and the summary lists findings seen in only one scan, which may be fixed or simply
   not reached by the other scan.

2. **Anonymize** locally:

   ```bash
   python3 nessus_pseudo.py anonymize scan.nessus --terms terms.txt
   ```

   This writes `scan_anon.xml` (safe to share) and `scan.map.json` (the real values: keep
   it local). `terms.txt` is optional: one extra sensitive string per line, such as the
   client name, internal naming schemes or usernames.

3. **Work on the anonymized file** with whatever you like: a chat model, an agent skill,
   your own script. Keep the tokens unchanged and keep the `ReportHost` names as they are.

4. **Restore** on top of the original:

   ```bash
   python3 nessus_pseudo.py restore scan.nessus scan_anon_mod.xml scan.map.json
   ```

   This writes `scan_mod.nessus`: the original file, with the rewritten Low and above
   findings mapped back to the real hosts. Policy, host properties and informational
   findings come back exactly as they were.

## What gets masked

- `ReportHost` names, `host-ip`, `host-fqdn`, `host-rdns`, `hostname`, NetBIOS names, MAC
  addresses
- FQDNs and domains, also those found only in certificate fields of `plugin_output`
  (`DNS:`, `CN=`, `Common Name:`, `O=`, `Organization:`), skipping well-known CA and
  vendor domains
- the organisation label of each domain (`acme.example` -> `acme`) as a client term
- any IPv4 address in `plugin_output` and in item attributes
- every term listed in `--terms`

Policy is emptied and `HostProperties` are removed from the shared file. Tenable's public
text (`synopsis`, `description`, `solution`, `see_also`) is left untouched.

After anonymizing, the script searches the output for every real value it replaced and
warns if any is still there.

## Limitations

- IPv6 addresses are not masked yet.
- Free text in `plugin_output` can hold names the script cannot guess (usernames, paths,
  share names): read it and add those strings to `--terms`.
- Restore matches hosts by token: the tool you use must not rename or merge `ReportHost`
  elements.
- Masking is pseudonymization, not anonymization in the legal sense: the map file can undo
  it, so treat it as sensitive as the original scan.

## Requirements

Python 3.8+, standard library only. Works on Windows, macOS and Linux.

## License

MIT, see [LICENSE](LICENSE).
