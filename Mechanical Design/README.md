# Acadia — Mechanical Design

Acadia rev-A: Raspberry Pi CM5 carrier and DIN-rail enclosure. This folder holds the mechanical design: the FreeCAD enclosure model with STEP and STL exports, drawings, labels, a mechanical BOM and the board-to-enclosure fit check. The board is in [Electrical Design](../Electrical%20Design/). [Back to overview](../README.md).

![Acadia enclosure, 3D view](images/Acadia-enclosure.png)

## Enclosure

|  |  |
|---|---|
| Overall size | 190.00 x 117.60 x 43.60 mm |
| Parts | end-plate-bottom, end-plate-top, extrusion, front-cover, pwr-plunger, sim-cover |
| Model | Acadia-Enclosure.FCStd |

## Mechanical bill of materials

| Part | Qty | Description |
|---|---|---|
| Extrusion | 1 | Finned U-channel extrusion (6.5 mm walls, 5 side fins/side, PCB guide slots with lead-in chamfers, on-axis C-channels, DIN clip pocket, reinforced … |
| FrontCover | 1 | Finned heatsink front cover (58 vertical fins, stepped CM5 thermal spreader, 2 sculpted recessed LED bezels, 19 light-pipe holes) |
| EndPlateTop | 1 | Interlocked top end plate: rabbet lips, I/O eyebrows, 6 chamfered openings, 4 x SMA D-holes, stepped flush SIM recess |
| EndPlateBottom | 1 | Interlocked bottom end plate: rabbet lips, I/O eyebrows, chamfered openings, round SW_PWR bore + shoulder, tapered SW_SVC pinhole |
| SimCover | 1 | Flush-nested nano-SIM cover (1.8 mm) with card pocket and pry notch |
| PwrPlunger | 1 | Stepped POM power button plunger with captive retention collar |
| SC_COVER_* | 8 | Cover screw M3x8 ISO 14581 flat countersunk Torx T10 |
| SC_ENDPLATE_* | 8 | End-plate screw M3x8 ISO 14581 A2 (2 with serrated washer) |
| SC_RIB1/2 | 2 | Rib screw M3x8 ISO 7380 A2 + M3 serrated washer (H1/H2, FE bond) |
| SC_DIN1/2 | 2 | DIN clip screw M4x6 ISO 7380 A2 |
| SC_SIM1/2 | 2 | SIM cover screw M2x6 (through SimCover + plate into a clinch nut) |
| Nut_SIM1/2 | 2 | M2 self-clinching nut in the 2.0 mm top plate |
| DinClip | 1 | DIN rail clip TS35 (EN 60715) for 7.5 and 15 mm rail, screw mount |
| LightPipe_status | 5 | Light pipe D3.0 x 29.3 mm, press fit, flat top |
| LightPipe_channel | 14 | Light pipe D2.0 x 29.3 mm, press fit, flat top |
| ThermalPad | 1 | Thermal pad 22 x 22 x 1.0 mm, >= 3 W/mK, Shore 00 <= 50 |
| SmaBulkhead_ANT1..4 | 4 | SMA / RP-SMA female bulkhead + U.FL pigtail (150/150/150/200 mm) |
| RatingLabel | 1 | Rating label, right side wall (polyester, UL 969) |
| FrontLabel | 1 | Front label in the 0.2 mm cover recess (polyester, 0.2 mm, UL 969) |
| RubberFeet | 4 | Rubber foot 3M SJ5302 (desk use, optional) |
| TerminalPlugs | 6 | Pluggable terminal plugs (shipped with the unit, not part of the enclosure) |

The full list is in [`Acadia-mech-bom.csv`](Acadia-mech-bom.csv).

## Board-to-enclosure fit check

11 of 11 checks pass. Results are published as reported; details and measured values are in [`fit-check.txt`](fit-check.txt).

| # | Check | Result |
|---|---|---|
| 1 | PCB and parts interference | PASS |
| 2 | PCB sits in the slots with section-6 clearances | PASS |
| 3 | every YAML connector has its end-plate opening | PASS |
| 4 | light-pipe hole at every YAML LED | PASS |
| 5 | thermal pad compression between 20 % and 40 % | PASS |
| 6 | mating plugs clear the plates and each other | PASS |
| 7 | assembly order feasible | PASS |
| 8 | PCB connectors sit behind their openings | PASS |
| 9 | IP20 | PASS |
| 10 | webs >= 1.5 mm, tool envelopes, SIM card travel | PASS |
| 11 | screw thread engagement >= 1.5 x D | PASS |

## Folder guide

| Path | Contents |
|---|---|
| `*.FCStd` | FreeCAD parametric enclosure model |
| `*.step` | Part and assembly STEP models |
| `*.stl` | Part STL meshes |
| `*mech-bom.csv` | Mechanical bill of materials |
| `render-*.png` | Enclosure renders (front, iso, exploded) |
| `drawings/` | 2D drawings of each part and the assembly (DXF/PDF/SVG) |
| `labels/` | Label and legend artwork (PDF/SVG) |
| `reference/` | The board's STEP model the enclosure was fitted against |
| `fit-check.txt` | Board-to-enclosure fit check results and assumptions |
| `images/` | Images used by this README |
| `interface.yaml` | Electrical-to-mechanical interface contract (identical to the copy in the electrical folder) |

## Drawings

- [`Acadia-assembly-instructions.pdf`](drawings/Acadia-assembly-instructions.pdf)
- [`Acadia-assembly.pdf`](drawings/Acadia-assembly.pdf)
- [`end-plate-bottom.pdf`](drawings/end-plate-bottom.pdf)
- [`end-plate-top.pdf`](drawings/end-plate-top.pdf)
- [`extrusion-profile.pdf`](drawings/extrusion-profile.pdf)
- [`extrusion.pdf`](drawings/extrusion.pdf)
- [`front-cover.pdf`](drawings/front-cover.pdf)
- [`pwr-plunger.pdf`](drawings/pwr-plunger.pdf)
- [`sim-cover.pdf`](drawings/sim-cover.pdf)

## Using this as a starting point

This is a complete reference design. To build your own product from it:

1. Open the `.FCStd` model in FreeCAD, or start from the STEP files in any CAD tool.
2. Change the enclosure to match your board: outline, openings and mounting positions.
3. Replace `reference/*.step` with your own board's STEP export from Electrical Design/3d/ and check the board against the enclosure for interference.
4. Keep `interface.yaml` identical in both folders; it is the contract between them.

The design files are native KiCad and FreeCAD projects, so they can be edited directly. The scripts that generated them are not part of this repository. Re-verify everything before you order boards or tooling.

## Changelog

### rev-A

- Initial release: schematic, routed PCB, fabrication and assembly outputs, and enclosure model.

## License

Copyright 2026 Soccentric. This source describes Open Hardware and is licensed under the CERN-OHL-P v2 (permissive). You may use, modify and distribute it, including commercially, provided the license text and notices are kept. See [LICENSE](../LICENSE) for the full text.
