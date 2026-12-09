#!/usr/bin/env python3
"""Write pinout.yaml from the design intent (no TBD)."""
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402

CONNECTORS = [
    "J_PWR", "J_SER", "J_CAN", "J_DI", "J_RLY", "J_ANA", "J_FAN", "J_CON",
    "J_SWD", "J_ZBSWD", "J_QWIIC", "J_EXP", "J_SPK", "J_DPWR", "J_XUSB",
    "J_SIM", "J_SVC", "J_ETH", "J_USB3", "J_HDMI0", "J_HDMI1", "J_CAM",
    "J_DSI", "J_M2", "J_LTE", "SW_CFG", "SW_TSER", "SW_TCAN", "J_WDDIS",
    "H1", "H2", "BT1",
]


def main():
    out = {"product": "Acadia", "revision": "rev-A",
           "generated": "2026-12-08", "connectors": {}}
    for alias in CONNECTORS:
        try:
            p = design.part_by_ref(alias)
        except KeyError:
            continue
        pins = []
        # sort numeric first, then alpha pad names
        keys = sorted(p["pads"].keys(),
                      key=lambda s: (not s.isdigit(), int(s) if s.isdigit() else s))
        for pad in keys:
            pins.append({"pin": pad, "net": p["pads"][pad],
                         "mpn": p["mpn"], "footprint": p["fp"],
                         "variant": p["variant"], "dnp": p["dnp"]})
        out["connectors"][alias] = {
            "ref": p["ref"], "description": p["description"],
            "mpn": p["mpn"], "footprint": p["fp"], "pins": pins,
        }
    out["cm5"] = {sig: {"logical_pin": pin,
                         "connector": "J2" if int(pin) > 100 else "J1",
                         "pad": str(int(pin) - 100) if int(pin) > 100 else pin}
                  for sig, pin in design.CM5.items()}
    with open(os.path.join(ROOT, "pinout.yaml"), "w") as f:
        yaml.safe_dump(out, f, sort_keys=False, width=120)
    print(f"wrote pinout.yaml: {len(out['connectors'])} connectors, "
          f"{sum(len(c['pins']) for c in out['connectors'].values())} pins")


if __name__ == "__main__":
    main()
