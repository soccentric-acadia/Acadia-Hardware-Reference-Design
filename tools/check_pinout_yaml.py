#!/usr/bin/env python3
"""Check pinout.yaml against the schematic netlist, pin by pin."""
import os
import re
import sys
import xml.etree.ElementTree as ET

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def parse_netlist(path):
    nets = {}
    root = ET.parse(path).getroot()
    for net in root.findall(".//nets/net"):
        name = net.get("name")
        nets.setdefault(name, set())
        for node in net.findall("node"):
            nets[name].add((node.get("ref"), node.get("pin")))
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
