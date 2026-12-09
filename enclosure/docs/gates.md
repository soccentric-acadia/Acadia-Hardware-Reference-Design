# Acadia rev-A enclosure — gate log

Phase numbering follows ME build order §C. Every gate states its evidence and
whether it is closed. Evidence paths are relative to
`Acadia-Hardware-Reference-Design/`.

| Phase | Work | Gate (ME §C) | Result | Evidence |
|---|---|---|---|---|
| 1 | Read inputs, list every requirement | every row of §1–§8 has an ID | **pass** | `enclosure/docs/requirements.md` — 63 rows, REQ-001…REQ-063 |
| 2 | Purchased parts: confirm MPN + drawing | no part without a drawing or a logged deviation | **partly** (see DEV-14) | `enclosure/docs/deviations.md`; every ⚠ MPN carried forward in `output/enclosure/Acadia-mech-bom.csv` |
| 3 | Parametric skeleton (params + YAML reader) | model rebuilds from an empty file | **pass** | `freecadcmd enclosure/generate.py` → `enclosure/Acadia-Enclosure.FCStd` (deleted before the run, rebuilt in ~1.5 s) |
| 4 | Main parts, then features | every YAML opening has a cut-out; opening checker passes | **pass** | `export.py` check 3 (15/15 openings void and correctly sized/positioned), check 4 (19/19 LEDs) |
| 5 | Checks (§9) | zero interference, all clearances met, assembly feasible | **pass** | `output/enclosure/fit-check.txt` — 10 executed checks, 0 failed (check 8 *is* that file) |
| 6 | Drawings (§10) | one drawing per manufactured part, critical dimensions toleranced | **pass** | `output/enclosure/drawings/*.pdf|svg|dxf` — extrusion (2 sheets), front cover, end plate top/bottom, SIM cover, plunger, assembly, exploded instructions |
| 7 | Exports and package (§11) | every file exists and is non-empty | **pass** | `export.py` + `drawings.py` exit 0; `output/enclosure/` listed in the release report with SHA-256 |
| 8 | Report (§13) | checklist complete | **pass** | `enclosure/docs/release-report-rev-A.md` |

## Detailed check log (ME §9)

| # | Check | Result | Measurement |
|---|---|---|---|
| 1 | PCB ↔ every part, and parts ↔ parts, interference | pass | no common volume above 1e-3 mm³ for the 6 PCB pairs and the 15 part pairs |
| 2 | PCB inside the slots with §6 clearances | pass | slot 2.050 mm, 0.175 mm per side at max board, centre 11.800 (target), floor 1.00 mm from the board edge |
| 3 | Every YAML connector has its end-plate opening | pass | 15 openings, all void over cut-out + 0.30 mm per side |
| 4 | Every YAML LED has a light-pipe hole | pass | 19 holes, max radial error 0.01 mm, diameter within 0.05 mm |
| 5 | Thermal pad compressed 20–40 % | pass | pedestal bottom 19.80 mm, SoC top 19.10 mm, pad gap 0.70 mm → 30 % |
| 6 | Mating plugs clear plates and each other | pass | 12 plugs, min plug-to-plug gap 2.60 mm (requirement ≥1.0) |
| 7 | Assembly order feasible | pass | PCB slide corridor clear; H1/H2, 8 cover and 8 end-plate drivers unobstructed |
| 8 | `fit-check.txt` with every result + STEP SHA-256 | pass | `output/enclosure/fit-check.txt` |
| 9 | IP20 Ø12.5 mm sphere | pass | 15 openings, sphere centre never passes the plate inner face |
| 10 | Webs ≥1.5 mm, Ø13 tool envelopes, SIM card travel | pass | smallest web 1.60 mm; 4 envelopes clear (nearest obstruction 1.6 mm, SIM slot); both SIM positions clear by ≥0.2 mm |
| 11 | Screw engagement ≥1.5 × D | pass | 22 screws; min 4.4 mm (M2 SIM screw through a 2.0 mm plate + 2.4 mm clinch nut); M3 ≥5.0 mm; M4 6.0 mm |

## Toolchain gates

| Gate | Result | Note |
|---|---|---|
| `freecadcmd` model build, no GUI, Part primitives only | pass | `generate.py` |
| STEP AP214 per part + assembly STEP | pass | 6 parts + assembly, `Part.export` |
| STL at 0.05 mm linear deflection | pass | `MeshPart.meshFromShape(LinearDeflection=0.05)` |
| TechDraw headless PDF | **fails in 1.0.2** — `TechDraw.DrawPage` has no `exportPdf` without the GUI, and `TechDraw.writeDXFPage` writes only the template frame headless | worked around: hidden-line projections from `TechDraw.projectEx` / `TechDraw.projectToDXF`, SVG + PDF written by `draw_lib.py` (pure Python, no dependencies). Documented in `drawings.py` header. |
| DXF per part | pass | TechDraw entity stream, R12 wrapper; 48–166 LINE entities per part |
| `tools/check_openings.py` (named in phase 4) | replaced | implemented as `export.py` check 3 (model-based); no file outside `enclosure/` was created or modified |
