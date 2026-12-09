#!/usr/bin/env python3
"""Check the PCB placement against soccentric-acadia-interface.yaml."""
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOL = 0.10

# documented deviations from the YAML (see docs/yaml-change-request.md)
DEFERRED = {"J_M2", "J_LTE", "MH_M2_2230", "MH_M2_2242", "MH_M2_2280",
            "MH_LTE_3042", "J_SIM"}


def main():
    doc = yaml.safe_load(open(os.path.join(ROOT, "soccentric-acadia-interface.yaml")))
    placement = {p["alias"]: p for p in json.load(open(os.path.join(ROOT, "tools", "placement.json")))}
    problems = []
    for edge in ("bottom", "top"):
        for c in doc["edge_connectors"][edge]:
            p = placement.get(c["ref"])
            if not p:
                problems.append(f"{c['ref']}: not placed")
                continue
            if abs(p["x"] - c["x"]) > TOL:
                problems.append(f"{c['ref']}: x {p['x']:.3f} != {c['x']:.3f}")
    for led in doc["leds"]:
        p = placement.get(led["ref"])
        if not p:
            problems.append(f"{led['ref']}: LED not placed")
        elif abs(p["x"] - led["x"]) > TOL or abs(p["y"] - led["y"]) > TOL:
            problems.append(f"{led['ref']}: ({p['x']:.2f},{p['y']:.2f}) != "
                            f"({led['x']:.2f},{led['y']:.2f})")
    for h in doc["mounting_holes"]:
        p = placement.get(h["ref"])
        if not p or abs(p["x"] - h["x"]) > TOL or abs(p["y"] - h["y"]) > TOL:
            problems.append(f"{h['ref']}: mounting hole mismatch")
    for group in ("cm5", "m2_mkey", "m2_bkey"):
        for s in doc["standoffs"].get(group, []):
            p = placement.get(s["ref"])
            if not p:
                if s["ref"] not in DEFERRED:
                    problems.append(f"{s['ref']}: standoff not placed")
            elif s["ref"] not in DEFERRED:
                if abs(p["x"] - s["x"]) > TOL or abs(p["y"] - s["y"]) > TOL:
                    problems.append(f"{s['ref']}: standoff mismatch")
    # side rails: no component centre inside the 3.5 mm strips
    for p in placement.values():
        if p["x"] < 3.5 or p["x"] > 176.5:
            problems.append(f"{p['alias']}: centre in side rail")
    print(f"check_placement: {len(placement)} placed parts, {len(problems)} problems")
    for x in problems[:40]:
        print(" -", x)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
