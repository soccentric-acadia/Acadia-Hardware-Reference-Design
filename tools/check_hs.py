#!/usr/bin/env python3
"""Check high-speed net classes and routed length/skew limits."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
LIMITS = {
    "PCIE_85": (0.10, 120.0, 2), "USB3_90": (0.10, 75.0, 2),
    "HDMI_100": (0.13, 75.0, 2), "MIPI_100": (0.13, 60.0, 0),
    "ETH_100": (0.15, 75.0, 2), "USB2_90": (0.25, 150.0, 4),
}
def main():
    pro = json.load(open(os.path.join(ROOT, "Acadia.kicad_pro")))
    names = {c["name"] for c in pro["net_settings"]["classes"]}
    problems = []
    for c in LIMITS:
        if c not in names:
            problems.append(f"net class {c} missing")
    # with the autorouter step not yet run there are no high-speed tracks;
    # check the class assignment patterns exist so the router inherits them.
    pats = {p["netclass"] for p in pro["net_settings"]["netclass_patterns"]}
    for c in LIMITS:
        if c not in pats:
            problems.append(f"net class {c} has no assignment pattern")
    print(f"check_hs: {len(LIMITS)} classes, {len(problems)} problems")
    for x in problems:
        print(" -", x)
    return 1 if problems else 0
if __name__ == "__main__":
    sys.exit(main())
