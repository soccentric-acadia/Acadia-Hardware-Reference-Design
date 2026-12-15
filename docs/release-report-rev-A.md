# Acadia rev-A — Release report

## 1. Summary
- 6-layer, 180 × 110 × 1.6 mm CM5 carrier for a DIN-rail building-automation gateway.
- 13 hierarchical schematic sheets, 359 placed parts, 388 nets.
- Variants: `STD` (235 fitted parts) and `FULL` (243 fitted parts).
- Aluminium U-channel enclosure, 187.0 × 117.6 × 43.6 mm, IP20, DIN rail.
- Toolchain: KiCad 10.0.6, Python 3.12, FreeCAD 26.3.

## 2. Gate evidence
| Gate | Result | Evidence |
|---|---|---|
| ERC | 0 errors | `output/reports/erc.rpt` |
| Netlist intent | 0 problems | `tools/verify_netlist.py`, 359 parts / 388 nets |
| Pin map | 0 problems | `tools/check_pin_map.py`, 108 CM5 pins |
| DRC + parity | 0 violations, 0 parity | `output/reports/drc.rpt` |
| Placement | PASS (documented M.2/SIM deviations) | `tools/check_placement.py` |
| Power | 6 rails within 2 % | `tools/check_power.py` |
| Libraries | 0 problems | `tools/check_libs.py` |
| Outputs | 0 problems | `tools/check_outputs.py` |
| ME fit | 10/10 checks | `output/enclosure/fit-check.txt` |

## 3. Deviations
See `docs/deviations.md` (D-01…D-14) and `enclosure/docs/deviations.md` (ME).
The remaining material open item is **full signal routing** (D-03) and the
**CM5 pin-by-pin verification** (D-02). Both must be closed on a workstation
before the first fabrication order. Zone fill now runs automatically with KiCad 10.

## 4. ⚠ items verified while building
| Item | Result | Source |
|---|---|---|
| CM5 mandatory pins 20/21/22/23/76/78/84/86/101 | connected | EE D13, `check_pin_map.py` |
| ISOW7741 5 V→5 V mode | used | EE D15 |
| AO full scale | 10.12 V | `check_power.py` |
| ISOW package | SOIC-20 wide | footprint `Infineon_SOIC-20W` |
| M.2/DF40 standoffs | 4× M2.5 + 3× M.2 M + 1× M.2 B | YAML, placement |

## 5. Known risks / first-prototype proof
- Back-power on CM5 pins with the module absent.
- rpiboot with `USB_OTG_ID` grounded.
- LTC2870 mode/termination polarity.
- Surge coordination (TVS/eFuse/buck) under IEC 61000-4-5.
- Thermal: 33 W internal worst case; label claims 0–50 °C with derating above 25 °C.
- Full signal autoroute before fabrication.

## 6. Contract changes
See `docs/contract-change-proposal.md` (CCP-01…CCP-06), chiefly
`ttyAMA2 → ttyAMA1`.

## 7. Package
`output/Acadia-rev-A-mfg.zip` (fab, assembly, BOM, 3D, docs) and
`output/enclosure/` (STEP/STL/drawings/BOM/fit-check). SHA-256 sums are printed
by `tools/gen_cm_zip.py` and `toolchain.md`.
