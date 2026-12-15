#!/usr/bin/env python3
"""Build the STD and FULL BOMs (CSV + XLSX) from the KiCad BOM export."""
import csv
import os
import subprocess
import sys

KICAD = os.environ.get("KICAD_CLI", "kicad-cli")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from xlsx import write_xlsx  # noqa: E402

FIELDS = ["Reference", "Value", "Footprint", "MPN", "Manufacturer",
          "Alt MPN", "Description", "Variant", "${QUANTITY}", "${DNP}"]


def main():
    outdir = os.path.join(ROOT, "output", "bom")
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, "Acadia-bom-all.csv")
    subprocess.run([KICAD, "sch", "export", "bom", "-o", base,
                    "--fields", ",".join(FIELDS),
                    "--labels", ",".join(f.replace("${", "").replace("}", "")
                                         for f in FIELDS),
                    "--group-by", "Value,MPN",
                    os.path.join(ROOT, "Acadia.kicad_sch")],
                   check=True, stdout=subprocess.DEVNULL)
    rows = list(csv.DictReader(open(base)))
    for variant, allowed, excluded in (
            ("STD", {"ALL", "STD"}, {"FULL"}),
            ("FULL", {"ALL", "FULL"}, {"STD"})):
        sel = [r for r in rows
               if r["Variant"] in allowed and r["DNP"].strip().lower() not in ("yes", "true", "1")]
        # group rows by (Value, MPN, Footprint) for the variant
        groups = {}
        for r in sel:
            key = (r["Value"], r["MPN"], r["Footprint"])
            groups.setdefault(key, []).append(r)
        out = []
        for (value, mpn, fp), rs in groups.items():
            refs = []
            for r in rs:
                refs += [x.strip() for x in r["Reference"].split(",") if x.strip()]
            out.append([" ".join(refs), value, fp, mpn, rs[0]["Manufacturer"],
                        rs[0]["Alt MPN"], rs[0]["Description"], len(refs)])
        out.sort(key=lambda x: x[0])
        header = ["References", "Value", "Footprint", "MPN", "Manufacturer",
                  "Alt MPN", "Description", "Qty"]
        csvp = os.path.join(outdir, f"Acadia-rev-A-bom-{variant}.csv")
        with open(csvp, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(out)
        write_xlsx(os.path.join(outdir, f"Acadia-rev-A-bom-{variant}.xlsx"),
                   [header] + out, sheet=f"BOM-{variant}")
        print(f"{variant}: {len(out)} lines, {sum(r[-1] for r in out)} fitted parts")
    # AVL
    with open(os.path.join(outdir, "avl.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["MPN", "Manufacturer", "Alt MPN", "Description"])
        seen = set()
        for r in rows:
            if r["MPN"] in seen:
                continue
            seen.add(r["MPN"])
            w.writerow([r["MPN"], r["Manufacturer"], r["Alt MPN"], r["Description"]])
    print("wrote avl.csv")


if __name__ == "__main__":
    main()
