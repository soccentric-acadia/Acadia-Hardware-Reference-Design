#!/usr/bin/env python3
"""Generate all Acadia hierarchical schematic sheets."""
import os
import sys
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design  # noqa: E402
import kisch   # noqa: E402

ROOT = os.path.dirname(HERE)
ROOT_UUID = "3f5b6a3b-6f6e-4d8a-9b1c-acadia000001"


def main():
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    root = os.path.join(ROOT, "Acadia.kicad_sch")
    sheets = []
    for page, name, desc in design.SHEETS:
        fname = name + ".kicad_sch"
        parts = design.by_sheet(page)
        kisch.write_sheet(os.path.join(ROOT, fname), desc, parts, ROOT_UUID,
                          page=page, paper="A1")
        sheets.append((page, name, fname))
    kisch.write_root(root, ROOT_UUID, sheets)
    print("root:", root)


if __name__ == "__main__":
    main()
