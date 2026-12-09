#!/usr/bin/env python3
"""Recompute regulator outputs from the design's feedback resistors."""
import os
import re
import sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402

# rail, top resistor alias, bottom resistor alias, reference voltage, target
RAILS = [
    ("+5V_SYS", "R_5VFB1", "R_5VFB2", 1.0, 5.10),
    ("+5V_USB", "R_5UFB1", "R_5UFB2", 1.0, 5.10),
    ("+3V3_AON", "R_AONFB1", "R_AONFB2", 0.8, 3.30),
    ("+3V3_SYS", "R_33FB1", "R_33FB2", 0.8, 3.30),
    ("+3V3_M2", "R_33M2A", "R_33M2B", 0.8, 3.30),
    ("+15V_AO", "R_15VFB1", "R_15VFB2", 0.8, 15.0),
]

def val(s):
    m = re.match(r"([0-9.]+)([kKmM]?)", s)
    v = float(m.group(1)); mult = {"": 1, "k": 1e3, "K": 1e3, "m": 1e6, "M": 1e6}[m.group(2)]
    return v * mult

def main():
    problems = []
    for rail, top, bot, vref, target in RAILS:
        try:
            rt = val(design.part_by_ref(top)["value"])
            rb = val(design.part_by_ref(bot)["value"])
        except KeyError:
            problems.append(f"{rail}: divider resistors missing")
            continue
        out = vref * (1 + rt / rb)
        if abs(out - target) / target > 0.02:
            problems.append(f"{rail}: computed {out:.3f} V, target {target:.2f} V")
        # every rail must have a test point and bulk capacitance
        has_tp = any(rail in p["pads"].values() and p["alias"].startswith("TP_")
                     for p in design.PARTS)
        has_bulk = any(rail in p["pads"].values() and
                       p["alias"].startswith("C_") and
                       any(x in p["value"] for x in ("uF", "uH"))
                       for p in design.PARTS)
        if not has_tp:
            problems.append(f"{rail}: no test point")
        if not has_bulk:
            problems.append(f"{rail}: no bulk capacitor")
    # analog output range
    ra = val(design.part_by_ref("R_AO1A")["value"])
    rb = val(design.part_by_ref("R_AO1B")["value"])
    gain = 1 + ra / rb
    ao = 2.048 * gain
    if ao < 10.0:
        problems.append(f"AO full scale {ao:.3f} V < 10.0 V")
    print(f"check_power: {len(RAILS)} rails, {len(problems)} problems")
    for x in problems:
        print(" -", x)
    return 1 if problems else 0

if __name__ == "__main__":
    sys.exit(main())
