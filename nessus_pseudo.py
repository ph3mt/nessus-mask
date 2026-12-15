#!/usr/bin/env python3
"""
nessus_pseudo.py - reversible pseudonymization of Nessus exports. Run it LOCALLY, before
and after you hand the scan to an LLM or any external tool.

  anonymize SCAN.nessus [--terms terms.txt]
      writes SCAN_anon.xml (share this one) and SCAN.map.json (keep it local)
  restore SCAN.nessus SCAN_anon_mod.xml SCAN.map.json
      writes SCAN_mod.nessus: the ORIGINAL file with the rewritten findings restored to real hosts

The anonymized file keeps only what findings work needs: Policy is emptied, HostProperties
are removed, host names, IPs, FQDNs, NetBIOS names, MACs, domains and any extra term
listed in terms.txt (one per line: client name, internal naming, usernames...) become
tokens such as HOST_001, IP_001, DOMAIN_001, MAC_001, CLIENT_001.

Besides HostProperties, the script also harvests names from certificate fields found in
plugin_output (DNS:, CN=, Common Name:, O=, Organization:) and derives the organisation
label of each domain (acme.example -> acme) as a CLIENT term. Child attributes of
each ReportItem (e.g. <attachment name="10.0.0.1_443_sitemap.xml">) are masked too.

Restore rebuilds on top of the original file, so Policy, HostProperties and informational
findings come back exactly as they were.

Python 3.8+, standard library only.
"""

import argparse
import copy
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

OCTET = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"
# not part of a longer dotted number such as an OID (1.3.6.1.5.5.7.1.1)
IPV4_RE = re.compile(r"(?<![\d.])" + OCTET + r"(?:\." + OCTET + r"){3}(?!\.?\d)")
IPV4_FULL = re.compile(OCTET + r"(?:\." + OCTET + r"){3}")
TOKEN_RE = re.compile(r"\b(?:HOST|IP|DOMAIN|MAC|CLIENT)_\d{3}\b")
CERT_NAME_RE = re.compile(
    r"(?:\bDNS:|\bCN=|Common Name:|\bO=|Organization:)\s*(?:\*\.)?([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
PUBLIC = {"synopsis", "description", "solution", "see_also"}  # Tenable public text, left untouched
# certificate names that belong to vendors or CAs, never to the client
PUBLIC_DOMAINS = {"vmware.com", "sectigo.com", "digicert.com", "letsencrypt.org", "globalsign.com",
                  "microsoft.com", "windows.net", "amazonaws.com", "cloudflare.com", "google.com",
                  "usertrust.com", "comodoca.com", "entrust.net", "godaddy.com"}
# labels that are never worth a CLIENT token
LABEL_STOP = {"www", "mail", "local", "localdomain", "lan", "corp", "internal", "intranet", "home",
              "dom", "domain", "example", "vsphere", "com", "net", "org", "gov", "edu", "co", "ac"}
SECOND_LEVEL = {"co", "com", "org", "net", "gov", "ac", "edu"}


class Pseudonymizer:
    def __init__(self, fwd=None):
        self.fwd = dict(fwd or {})
        self.rev = {v: k for k, v in self.fwd.items()}
        self.counters = {}
        for t in self.rev:
            kind, n = t.rsplit("_", 1)
            self.counters[kind] = max(self.counters.get(kind, 0), int(n))
        self._pat = None

    def add(self, value, kind):
        value = (value or "").strip()
        if len(value) < 3 or value in self.fwd:
            return
        self.counters[kind] = self.counters.get(kind, 0) + 1
        token = f"{kind}_{self.counters[kind]:03d}"
        self.fwd[value], self.rev[token] = token, value
        self._pat = None

    def _alt(self, k):
        esc = re.escape(k)
        if self.fwd[k].startswith("CLIENT"):
            # client terms: anywhere they stand as a separate word, also after "." or before "-"
            return r"(?<![A-Za-z0-9])(?i:" + esc + r")(?![A-Za-z0-9])"
        if "." in k or ":" in k:
            # dotted values (IP, FQDN, domain) and MACs: case-insensitive, not inside a longer dotted name
            return (r"(?<![A-Za-z0-9])(?<![A-Za-z0-9]\.)(?i:" + esc + r")"
                    r"(?![A-Za-z0-9]|\.[A-Za-z0-9])")
        # bare host names: case-sensitive, separate word
        return r"(?<![A-Za-z0-9])" + esc + r"(?![A-Za-z0-9])"

    def mask(self, text):
        if not text:
            return text
        for ip in IPV4_RE.findall(text):
            self.add(ip, "IP")
        if self._pat is None:
            keys = sorted(self.fwd, key=len, reverse=True)
            self._pat = re.compile("|".join(self._alt(k) for k in keys)) if keys else None
            self._low = {k.lower(): v for k, v in self.fwd.items()}
        if self._pat is None:
            return text
        return self._pat.sub(lambda m: self.fwd.get(m.group(0)) or self._low[m.group(0).lower()], text)

    def unmask(self, text):
        if not text:
            return text
        return TOKEN_RE.sub(lambda m: self.rev.get(m.group(0), m.group(0)), text)


def org_label(domain):
    labels = domain.lower().split(".")
    if len(labels) < 2:
        return None
    i = -2
    if labels[i] in SECOND_LEVEL and len(labels) >= 3:
        i = -3
    lab = labels[i]
    return lab if len(lab) >= 3 and lab not in LABEL_STOP else None


def is_public(name):
    n = name.lower()
    return any(n == d or n.endswith("." + d) for d in PUBLIC_DOMAINS)


def build(root, terms):
    p = Pseudonymizer()
    fqdns, domains, auto_terms = set(), set(), set()

    def add_fqdn(v):
        v = v.strip().lstrip("*.").rstrip(".")
        if not v or IPV4_FULL.fullmatch(v) or is_public(v):
            return
        if v.count(".") >= 2:
            fqdns.add(v)
            domains.add(v.split(".", 1)[1])
        elif "." in v:
            domains.add(v)

    for rh in root.iter("ReportHost"):
        props = {t.get("name"): (t.text or "").strip() for t in rh.iter("tag")}
        for key in ("host-fqdn", "host-rdns", "hostname"):
            v = props.get(key, "")
            if v and not IPV4_FULL.fullmatch(v):
                if "." in v:
                    add_fqdn(v)
                else:
                    p.add(v, "HOST")
        name = rh.get("name", "")
        if IPV4_FULL.fullmatch(name):
            p.add(name, "IP")
        elif "." in name:
            add_fqdn(name)
            p.add(name, "HOST")
        else:
            p.add(name, "HOST")
        p.add(props.get("host-ip", ""), "IP")
        p.add(props.get("netbios-name", ""), "HOST")
        for mac in props.get("mac-address", "").split():
            p.add(mac, "MAC")

    for e in root.iter("plugin_output"):  # names seen only in certificates and banners
        for v in CERT_NAME_RE.findall(e.text or ""):
            add_fqdn(v)

    for f in sorted(fqdns, key=len, reverse=True):
        p.add(f, "HOST")
        p.add(f.split(".", 1)[0], "HOST")
    for d in sorted(domains, key=len, reverse=True):
        p.add(d, "DOMAIN")
        lab = org_label(d)
        if lab:
            auto_terms.add(lab)
    for t in terms:
        p.add(t, "CLIENT")
    for t in sorted(auto_terms):
        p.add(t, "CLIENT")
    for e in root.iter("plugin_output"):  # stable numbering for stray IPs
        for ip in IPV4_RE.findall(e.text or ""):
            p.add(ip, "IP")
    return p, auto_terms


def cmd_anonymize(a):
    tree = ET.parse(a.input)
    root = tree.getroot()
    terms = []
    if a.terms:
        with open(a.terms, encoding="utf-8") as f:
            terms = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    p, auto_terms = build(root, terms)

    for pol in root.findall("Policy"):
        for child in list(pol):
            pol.remove(child)
    for rep in root.iter("Report"):
        rep.set("name", "scan")
    for rh in root.iter("ReportHost"):
        rh.set("name", p.mask(rh.get("name", "")))
        for hp in rh.findall("HostProperties"):
            rh.remove(hp)
        for item in rh.findall("ReportItem"):
            for child in item:
                for k, v in child.attrib.items():
                    child.set(k, p.mask(v))
                if child.tag not in PUBLIC and child.text:
                    child.text = p.mask(child.text)

    base = os.path.splitext(a.input)[0]
    out, mp = base + "_anon.xml", base + ".map.json"
    tree.write(out, encoding="UTF-8", xml_declaration=True)
    with open(mp, "w", encoding="utf-8") as f:
        json.dump(p.fwd, f, indent=1, ensure_ascii=False)

    # leak check on everything that was masked
    leaks = set()
    for rh in ET.parse(out).getroot().iter("ReportHost"):
        parts = [rh.get("name", "")]
        for i in rh.findall("ReportItem"):
            for c in i:
                parts.extend(c.attrib.values())
                if c.tag not in PUBLIC:
                    parts.append(c.text or "")
        low = "\n".join(parts).lower()
        for real in p.fwd:
            if re.search(r"(?<![a-z0-9])" + re.escape(real.lower()) + r"(?![a-z0-9])", low):
                leaks.add(real)
    print(f"[+] {out} (upload this)")
    print(f"[+] {mp} (keep local, contains the real values)")
    print(f"[+] {len(p.fwd)} values replaced: " + ", ".join(f"{k}={sum(v.startswith(k) for v in p.fwd.values())}"
                                                       for k in ("HOST", "IP", "DOMAIN", "MAC", "CLIENT")))
    if auto_terms:
        print("[i] client labels derived from domains: " + ", ".join(sorted(auto_terms)))
    if leaks:
        print("[!] still present in masked fields: " + ", ".join(sorted(leaks)), file=sys.stderr)
    print("[i] review plugin_output for client names, usernames or paths and add them to --terms if needed")


def cmd_restore(a):
    with open(a.map, encoding="utf-8") as f:
        p = Pseudonymizer(json.load(f))
    otree = ET.parse(a.original)
    oroot = otree.getroot()
    mroot = ET.parse(a.modified).getroot()
    mod_hosts = {rh.get("name", ""): rh for rh in mroot.iter("ReportHost")}

    restored = 0
    for rh in oroot.iter("ReportHost"):
        token = p.fwd.get(rh.get("name", ""), rh.get("name", ""))
        mrh = mod_hosts.get(token)
        if mrh is None:
            print(f"[!] host {rh.get('name')} not found in the modified file, left unchanged", file=sys.stderr)
            continue
        keep = [i for i in rh.findall("ReportItem")
                if i.get("severity", "0") == "0" or i.get("pluginFamily") == "Policy Compliance"]
        new = []
        for mi in mrh.findall("ReportItem"):
            if mi.get("severity", "0") == "0" or mi.get("pluginFamily") == "Policy Compliance":
                continue
            ni = copy.deepcopy(mi)
            for k, v in ni.attrib.items():
                ni.set(k, p.unmask(v))
            for child in ni:
                for k, v in child.attrib.items():
                    child.set(k, p.unmask(v))
                child.text = p.unmask(child.text)
            new.append(ni)
            restored += 1
        for i in rh.findall("ReportItem"):
            rh.remove(i)
        for i in new + keep:
            rh.append(i)

    out = a.output or os.path.splitext(a.original)[0] + "_mod.nessus"
    otree.write(out, encoding="UTF-8", xml_declaration=True)
    left = set()
    for e in ET.parse(out).getroot().iter():
        left.update(TOKEN_RE.findall(e.text or ""))
        for v in e.attrib.values():
            left.update(TOKEN_RE.findall(v))
    print(f"[+] {out} ({restored} findings restored)")
    if left:
        print("[!] unresolved tokens: " + ", ".join(sorted(left)), file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("anonymize")
    s.add_argument("input")
    s.add_argument("--terms", help="file with extra sensitive strings, one per line")
    s = sub.add_parser("restore")
    s.add_argument("original")
    s.add_argument("modified")
    s.add_argument("map")
    s.add_argument("-o", "--output")
    a = ap.parse_args()
    (cmd_anonymize if a.cmd == "anonymize" else cmd_restore)(a)


if __name__ == "__main__":
    main()