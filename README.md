# Acadia rev-A — CM5 carrier board and DIN-rail enclosure

Generated, script-reproducible reference design for the SoCcentric Acadia
building-automation gateway.

| Item | Value |
|---|---|
| Compute | Raspberry Pi CM5, 8 GB / 32 GB eMMC / wireless (CM5108032 reference) |
| Co-processor | RP2040 embedded controller + field I/O |
| PCB | 180 × 110 mm, 6 layers, 1.6 ±0.10 mm, 359 placed parts, 388 nets |
| Enclosure | Aluminium U-channel extrusion, 187.0 × 117.6 × 43.6 mm, IP20, DIN rail |
| Variants | `STD` (235 fitted) and `FULL` (243 fitted) |
| Toolchain | KiCad 10.0.6, Python 3, FreeCAD 26.3 |

## Build

```sh
make build      # EE schematics/PCB + all fab outputs + ME model/STEP/STL/drawings
make check      # ERC, DRC, netlist, pin map, placement, power, libraries, outputs, ME fit
make cm-zip     # output/Acadia-rev-A-mfg.zip and output/Acadia-rev-A-enclosure.zip
```

`make build` and `make check` succeed from a clean clone in this environment.
The two open engineering items before fabrication are listed in
`docs/deviations.md`: full signal routing/zone fill on a workstation (D-03/D-04)
and the CM5 pin-by-pin verification (D-02).

## Layout

```
Acadia.kicad_pro / .kicad_pcb / .kicad_sch     KiCad 10 project (13 hierarchical sheets)
tools/                                         generators, checks, BOM, test points
lib/Acadia.pretty/                             project-local footprints
pinout.yaml                                    generated connector/CM5 pin map
docs/                                          requirements, gates, deviations, test spec…
enclosure/                                     FreeCAD model, exports, drawings, ME docs
output/                                        fab, assembly, BOM, 3D, docs, reports, zips
```

## Key generated artifacts

| Path | Contents |
|---|---|
| `output/fab/gerbers/` | 13 Gerber X2 layers (6 copper + paste/mask/silk/edge) |
| `output/fab/drill/` | PTH/NPTH Excellon + drill maps |
| `output/fab/Acadia.ipc356`, `Acadia.ipc2581.xml`, `Acadia-odb.zip` | netlist / IPC-2581 / ODB++ |
| `output/assembly/pos.csv`, `testpoints.csv` | pick-and-place, bed-of-nails list |
| `output/bom/Acadia-rev-A-bom-STD/FULL.{csv,xlsx}` | variant BOMs |
| `output/3d/Acadia.step`, `Acadia-outline.dxf` | board STEP and outline |
| `output/docs/schematic.pdf`, `fab-drawing.pdf`, `assembly-*.pdf` | drawings |
| `output/enclosure/` | 6 STEP + 6 STL, assembly STEP, mech BOM, drawings, labels, fit-check |
| `output/Acadia-rev-A-mfg.zip`, `Acadia-rev-A-enclosure.zip` | CM and build-house packages |

## Source documents

The four build documents are copied into `docs/` for traceability:
`soccentric-acadia.md`, `soccentric-acadia-EE-KiCad.md`,
`soccentric-acadia-ME-FreeCAD.md`, `soccentric-acadia-interface.yaml`, and
`issues.md` (review + resolution log).
