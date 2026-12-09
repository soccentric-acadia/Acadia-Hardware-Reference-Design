#!/usr/bin/env python3
"""Verify the generated schematic netlist against tools/design.py intent."""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402


def export_netlist(path):
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                    "kicadsexpr", "-o", path, os.path.join(ROOT, "Acadia.kicad_sch")],
                   check=True, stdout=subprocess.DEVNULL)


def parse_netlist(path):
    nets = {}
    cur = None
    ref_re = re.compile(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)')
    net_re = re.compile(r'\(net \(code "[^"]+"\) \(name "([^"]+)"\)')
    for line in open(path):
        m = net_re.search(line)
        if m:
            cur = m.group(1)
            nets.setdefault(cur, set())
            continue
        m = ref_re.search(line)
        if m and cur:
            nets[cur].add((m.group(1), m.group(2)))
    return nets


def main():
    netfile = os.path.join(ROOT, "output", "reports", "Acadia.net")
    os.makedirs(os.path.dirname(netfile), exist_ok=True)
    export_netlist(netfile)
    actual = parse_netlist(netfile)
    problems = []
    for p in design.PARTS:
        for pad, net in p["pads"].items():
            if (p["ref"], str(pad)) not in actual.get(net, set()):
                problems.append(f"{p['ref']} pad {pad}: expected net {net}, "
                                f"found {[n for n, nodes in actual.items() if (p['ref'], str(pad)) in nodes]}")
    for net in design.all_nets():
        if net not in actual:
            problems.append(f"net {net} missing from netlist")
    print(f"verify_netlist: {len(design.PARTS)} parts, {len(actual)} nets, "
          f"{len(problems)} problems")
    for x in problems[:40]:
        print(" -", x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
