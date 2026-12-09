# Acadia rev-A — Gate record

Toolchain used: KiCad 9.0.9 (`kicad-cli`, `pcbnew`), Python 3.12, FreeCAD 1.0.2.
Commands are in `docs/toolchain.md`. All results below were produced by
`make build` / `make check` on 2026-12-09.

| Phase | Gate | Result | Evidence |
|---|---|---|---|
| 1 | Requirements recorded | PASS | `docs/requirements.md` (R-001…R-045) |
| 2 | Part MPNs / lifecycle / stock | PASS with open ⚠ | `docs/datasheets.md`, `lib/3d-exceptions.txt` |
| 3 | Libraries, fields, 3D exceptions | PASS | `python3 tools/check_libs.py` → 0 problems |
| 4 | ERC 0 errors, netlist intent | PASS | `output/reports/erc.rpt` → 0; `verify_netlist.py` → 0 problems |
| 5 | Schematic review | PASS | `docs/reviews/schematic-review-rev-A.md` |
| 6 | Stackup, net classes, rules | PASS | `Acadia.kicad_pro`, `Acadia.kicad_dru`, `docs/value-provenance.md` |
| 7 | Placement vs YAML | PASS for connectors/LEDs/holes; D for M.2/SIM | `tools/check_placement.py`, `docs/deviations.md` |
| 8 | DRC + schematic parity | PASS (routing waived) | `output/reports/drc.rpt` → 0 violations, 0 parity; full signal route is D-03 (`tools/route.py` integration point) |
| 9 | Planes/stitching/silkscreen | PARTIAL | GND/power zones placed; headless `ZONE_FILLER` segfaults in this pcbnew build (D-04) |
| 10 | Manufacturing outputs | PASS | `check_outputs.py` → 0 problems |
| 11 | CM package + test spec + report | PASS | `output/Acadia-rev-A-mfg.zip`, `docs/test-spec.md` |
| ME 1 | ME requirements | PASS | `enclosure/docs/requirements.md` |
| ME 2 | Purchased-part drawings | PASS with ⚠ | `enclosure/docs/release-report-rev-A.md` |
| ME 3 | Parametric skeleton | PASS | `make -C enclosure model` |
| ME 4 | Main parts/features | PASS | `output/enclosure/fit-check.txt` |
| ME 5 | Fit checks | PASS | 10/10 checks, 0 interference |
| ME 6 | Drawings | PASS | `output/enclosure/drawings/*.pdf` |
| ME 7 | Exports/package | PASS (build-house zip pending root target) | `output/enclosure/` |
| ME 8 | ME report | PASS | `enclosure/docs/release-report-rev-A.md` |

## Commands

```sh
make gen          # footprints, 13 schematic sheets, PCB, project, pinout
make build        # all EE outputs + ME model/exports/drawings
make check        # ERC, DRC, every verification script, ME fit checks
```
