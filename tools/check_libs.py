#!/usr/bin/env python3
"""Check libraries, required fields and 3D-model coverage."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design
KFPATH = "/usr/share/kicad/footprints"
ACADIA = os.path.join(ROOT, "lib", "Acadia.pretty")
REQ = ["ref", "value", "mpn", "manufacturer", "fp", "variant"]
def main():
    problems = []
    exceptions = set()
    ef = os.path.join(ROOT, "lib", "3d-exceptions.txt")
    if os.path.exists(ef):
        exceptions = {l.strip() for l in open(ef) if l.strip() and not l.startswith("#")}
    for p in design.PARTS:
        for f in REQ:
            if not str(p.get(f, "")).strip():
                problems.append(f"{p['ref']}: empty {f}")
        fp = p["fp"]
        if fp.startswith("Acadia:"):
            path = os.path.join(ACADIA, fp.split(":", 1)[1] + ".kicad_mod")
        else:
            lib, name = fp.split(":", 1)
            path = os.path.join(KFPATH, lib + ".pretty", name + ".kicad_mod")
        if not os.path.exists(path):
            problems.append(f"{p['ref']}: footprint missing {fp}")
            continue
        mod = open(path, errors="ignore").read()
        if "(model" not in mod and fp not in exceptions:
            problems.append(f"{p['ref']}: no 3D model and no exception: {fp}")
    print(f"check_libs: {len(design.PARTS)} parts, {len(problems)} problems")
    for x in problems[:40]:
        print(" -", x)
    return 1 if problems else 0
if __name__ == "__main__":
    sys.exit(main())
