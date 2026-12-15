#!/usr/bin/env python3
"""
nessus_merge.py - merge two or more Nessus exports into one file. Run LOCALLY on the
original .nessus files (real IPs), before nessus_pseudo.py anonymize.

  python3 nessus_merge.py scanA.nessus scanB.nessus [scanC.nessus ...] -o merged.nessus

Rules:
  - hosts are matched by IP (host-ip tag, or the ReportHost name when it is an IP),
    otherwise by ReportHost name; a host found in only one scan is added as is
  - findings are matched by port + protocol + pluginID; a finding found in several scans
    is kept once, taken from the scan where that host was tested most recently
    (HOST_END), so evidence and versions are the most current ones
  - findings and hosts found in only one scan are added
  - HostProperties are merged tag by tag, the most recent scan wins on conflicts
  - Policy and Preferences come from the first file

The summary lists the Low+ findings seen in only one scan: if the older scan has a finding
the newer one lacks on the same host and port, it may have been fixed in the meantime,
or the newer scan may simply not have reached it. Check those before reporting.

Python 3.8+, standard library only.
"""

import argparse
import copy
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime

IPV4 = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")
SEV = {"0": "Info", "1": "Low", "2": "Medium", "3": "High", "4": "Critical"}


def host_key(rh):
    tags = {t.get("name"): (t.text or "").strip() for t in rh.iter("tag")}
    ip = tags.get("host-ip", "")
    name = rh.get("name", "")
    if ip:
        return ip
    return name


def host_end(rh):
    for t in rh.iter("tag"):
        if t.get("name") == "HOST_END_TIMESTAMP":
            try:
                return float(t.text)
            except (TypeError, ValueError):
                pass
        if t.get("name") == "HOST_END":
            try:
                return datetime.strptime((t.text or "").strip(), "%a %b %d %H:%M:%S %Y").timestamp()
            except ValueError:
                pass
    return 0.0


def item_key(i):
    return (i.get("port", ""), i.get("protocol", ""), i.get("pluginID", ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("-o", "--output", default="merged.nessus")
    ap.add_argument("--name", default=None, help="name of the merged Report (default: merged)")
    a = ap.parse_args()
    if len(a.inputs) < 2:
        sys.exit("give at least two files")

    trees = [ET.parse(f) for f in a.inputs]
    out_tree = copy.deepcopy(trees[0])
    out_root = out_tree.getroot()
    report = out_root.find("Report")
    report.set("name", a.name or "merged")
    for rh in report.findall("ReportHost"):
        report.remove(rh)

    # collect every scan of every host: key -> list of (file index, ReportHost, end time)
    hosts, order = {}, []
    for fi, t in enumerate(trees):
        for rh in t.getroot().iter("ReportHost"):
            k = host_key(rh)
            if k not in hosts:
                hosts[k] = []
                order.append(k)
            hosts[k].append((fi, rh, host_end(rh)))

    only_one = []          # Low+ findings seen in only one scan of a host scanned several times
    stats = {"common": 0, "added_hosts": [0] * len(trees), "items_dup": 0, "items_added": 0}

    for k in order:
        scans = sorted(hosts[k], key=lambda x: (x[2], x[0]))       # oldest first, newest last
        newest = scans[-1][1]
        new_rh = ET.SubElement(report, "ReportHost", dict(newest.attrib))
        if len(scans) == 1:
            stats["added_hosts"][scans[0][0]] += 1
        else:
            stats["common"] += 1

        # HostProperties: union, newest wins
        props = {}
        for _, rh, _ in scans:
            hp = rh.find("HostProperties")
            if hp is None:
                continue
            for tag in hp.findall("tag"):
                props[tag.get("name")] = tag
        hp_out = ET.SubElement(new_rh, "HostProperties")
        for tag in props.values():
            hp_out.append(copy.deepcopy(tag))

        # ReportItems: newest scan wins on duplicates
        items, seen_in = {}, {}
        for fi, rh, _ in scans:
            for i in rh.findall("ReportItem"):
                ik = item_key(i)
                if ik in items:
                    stats["items_dup"] += 1
                items[ik] = i
                seen_in.setdefault(ik, set()).add(fi)
        for ik, i in items.items():
            new_rh.append(copy.deepcopy(i))
            stats["items_added"] += 1
            if len(scans) > 1 and len(seen_in[ik]) == 1 and i.get("severity", "0") != "0":
                only_one.append((k, i.get("port"), i.get("pluginName"), SEV.get(i.get("severity")),
                                 a.inputs[next(iter(seen_in[ik]))]))

    out_tree.write(a.output, encoding="UTF-8", xml_declaration=True)

    total_hosts = len(order)
    print(f"[+] {a.output}: {total_hosts} hosts, {stats['items_added']} findings")
    print(f"    hosts in more than one scan: {stats['common']}")
    for fi, f in enumerate(a.inputs):
        print(f"    hosts only in {f}: {stats['added_hosts'][fi]}")
    print(f"    duplicate findings merged: {stats['items_dup']}")
    sev = {}
    for rh in report.findall("ReportHost"):
        for i in rh.findall("ReportItem"):
            s = SEV.get(i.get("severity"), "?")
            sev[s] = sev.get(s, 0) + 1
    print("    by severity: " + ", ".join(f"{s}={sev.get(s, 0)}" for s in ("Critical", "High", "Medium", "Low", "Info")))
    if only_one:
        print("[!] Low+ findings seen in only one scan of a host scanned more than once (check before reporting):")
        for k, port, name, s, f in sorted(only_one):
            print(f"    {k}:{port}  {s:<8} {name}  [only in {f}]")


if __name__ == "__main__":
    main()