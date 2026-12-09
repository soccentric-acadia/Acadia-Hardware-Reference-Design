#!/usr/bin/env python3
"""Check pinout.yaml against the schematic netlist, pin by pin."""
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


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
        m = ref_re.search(line)
        if m and cur:
            nets[cur].add((m.group(1), m.group(2)))
    return nets


def main():
    netfile = os.path.join(ROOT, "output", "reports", "Acadia.net")
    if not os.path.exists(netfile):
        print("check_pinout_yaml: netlist missing; run verify_netlist.py first")
        return 1
    nets = parse_netlist(netfile)
    doc = yaml.safe_load(open(os.path.join(ROOT, "pinout.yaml")))
    problems = []
    for alias, c in doc["connectors"].items():
        for pin in c["pins"]:
            key = (c["ref"], str(pin["pin"]))
            if key not in nets.get(pin["net"], set()):
                problems.append(f"{alias} pin {pin['pin']}: {pin['net']} not in netlist")
    print(f"check_pinout_yaml: {len(doc['connectors'])} connectors, "
          f"{len(problems)} problems")
    for x in problems[:30]:
        print(" -", x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
