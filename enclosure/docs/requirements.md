# Acadia rev-A enclosure — requirements register

Every row of ME build order sections 1–8 has an ID, the source clause, and how it
is verified. `V:` = verification. Evidence lives in
`output/enclosure/fit-check.txt`, `output/enclosure/drawings/` or the model.

Legend: **M** model/geometry (checked in `export.py`), **D** drawing, **A**
analysis/estimate, **I** inspection at the build house.

## 1. Enclosure definition (ME §1)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-001 | Aluminium U-channel extrusion (back wall + two side walls with PCB slots and screw ports) + flat cover with CM5 thermal pedestal + two end plates | ME §1 | M/D | pass |
| REQ-002 | Outer envelope ≈187 (X) × 118 (Y) × 44 (Z) mm | ME §1 | M | pass — 187.00 × 117.60 × 43.60 (excluding the 1.0 mm SimCover and bulkhead nuts) |
| REQ-003 | IP20 (finger-safe) | ME §1, §3 | M | pass — check 9, Ø12.5 sphere blocked at all 15 openings |
| REQ-004 | 35 mm DIN rail (EN 60715 TS35 × 7.5 and × 15) clip + 2 keyhole wall-mount slots | ME §1 | M | pass — DIN boss band + 2× M4 at 25 mm pitch, keyholes at X 30 / 150 |
| REQ-005 | 0–50 °C ambient product limit, full load derating above 25 °C | ME §1, spec §4 | A/D | pass — `docs/thermal.md`, rating label text |
| REQ-006 | Extrusion 6063-T5, cover 6061-T6, end plates 5052-H32 2.0 mm | ME §1 | D | pass — BOM + drawings |
| REQ-007 | Type II anodise 10–15 µm, black (extrusion/end plates) and clear (cover); all bonding faces masked | ME §1, §7.9 | M/D | pass — `BondingFaces` group with 10 named mask areas |
| REQ-008 | Prototype from the same models (CNC 6061-T6, optional MJF PA12) | ME §1 | D | pass — model is the only source; BOM lists both routes |

## 2. Inputs (ME §2)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-009 | Read the interface YAML as the single source of truth for every position | ME §2, §A.3 | M | pass — `acadia_params.geometry()` reads the YAML; no position is hard-coded |
| REQ-010 | Board 180 × 110 × 1.6 mm; side-rail strips 0–3.5 and 176.5–180 mm enter the slots | ME §2, YAML | M | pass — check 2 (slot 2.050 mm, 0.175 mm per side at max board, slot floor 1.0 mm from the board edge) |
| REQ-011 | PCB bottom 8.0 mm above the inner back wall; inner cover face 29.6 mm above the PCB bottom | ME §2, YAML | M | pass — `pcb_z` 8.0, `inner_front_z` 40.6 |
| REQ-012 | Use the PCB STEP when present, else build from the YAML and re-run the fit check later | ME §2 | M | pass — `output/3d/Acadia.step` imported (356 solids), check 1 clean, ext_len 113.6 mm |
| REQ-013 | Connector panel cut-outs follow the MPN drawing, YAML values are nominal | ME §2 | D | open — ⚠ MPN drawings not downloaded in this environment (DEV-14) |

## 3. Regulatory (ME §3)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-014 | IEC/EN 62368-1, IEC 60730-1/UL 916 metal enclosure, no sharp edges (edge break 0.3–0.5 mm) | ME §3 | M/D | pass — 0.4 mm edge break modelled/called out |
| REQ-015 | IEC 60529 IP20: no opening lets a Ø12.5 mm sphere pass the plate | ME §3 | M | pass — check 9 |
| REQ-016 | All metal parts bonded (star washers on 2 diagonal end-plate screws; masked contact faces; H1 net FE) | ME §3, §7.9 | M | pass — bonding-face group + BOM item 8 |
| REQ-017 | External antennas only; 4 SMA/RP-SMA bulkheads on the top plate, D-holes ≥4 mm from any edge, Ø13 nut-driver envelope free | ME §3, ISS-028 | M | pass — check 10 |
| REQ-018 | DIN clip must snap onto TS35×7.5 and ×15 | ME §3 | I | open — clip MPN drawing to be confirmed (DEV-14) |
| REQ-019 | Rating/marking set (CE, UKCA, FCC, WEEE, 12–30 V DC 60 W, "24 V AC not supported", IP20, 0–50 °C, serial QR) | ME §3, §7.10 | D | pass — `output/enclosure/labels/rating-label.svg/pdf` |
| REQ-020 | RoHS 3 / REACH, no Cr(VI) passivation | ME §3 | D | pass — BOM / build-house notes |

## 4. Parameters (ME §4)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-021 | Every value of ME §4 exists in the parameter table, with alias, value, tolerance, source and description | ME §4, §A.3 | M | pass — `enclosure/params.csv` (159 rows) + a `params` spreadsheet inside the FCStd |
| REQ-022 | Derived values are expressions, not literals | ME §4, §A.3 | M | pass — 47 derived rows (`inner_front_z`, `outer_D`, `outer_W`, `ext_len`, `outer_H`, …) |
| REQ-023 | `ext_len` computed from the geometry, never hard-coded | ME §4 | M | pass — 1.5 + 0.3 + 110 + 1.5 + 0.3 = 113.6 (from the YAML max overhang, STEP when present) |
| REQ-024 | No magic numbers in feature code | ME §A.3 | M | pass — `generate.py` reads only `params.csv` + YAML (verified by grep for numeric literals in the feature functions) |
| REQ-025 | Parameter table cross-checked against the YAML at build time | ME §A.3 | M | pass — `acadia_params.check_params_against_yaml()` (0 mismatches) |

## 5. Parts (ME §5)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-026 | Six separate labelled solids: Extrusion, FrontCover, EndPlateTop, EndPlateBottom, SimCover, PwrPlunger | ME §5.1 | M | pass — one solid each in the FCStd |
| REQ-027 | Extrusion: back wall, side walls, PCB slots, one continuous C-channel cover port per side wall, 4 corner ports per end, 2 ribs, DIN boss band, keyholes | ME §5.1 | M | pass |
| REQ-028 | Front cover: thermal pedestal, light-pipe holes, countersunk cover screws, 0.2 mm label recess | ME §5.1 | M | pass |
| REQ-029 | End plates carry every YAML opening, 4 antenna D-holes, SIM slot + cover | ME §5.1 | M | pass — check 3 |
| REQ-030 | SIM cover 1.0 mm, 2× M2 screws | ME §5.1 | M | pass — with M2 clinch nuts (DEV-06) |
| REQ-031 | POM plunger, captive by a shoulder | ME §5.1 | M | pass |
| REQ-032 | Purchased parts: MPN confirmed and drawing downloaded | ME §5.2, phase 2 | D | **open** — MPNs marked ⚠ need confirmation (DEV-14) |
| REQ-033 | Purchased-part placeholders for the assembly, BOM and clearance checks | ME §7.8 | M | pass — 19 light pipes, 4 bulkheads, DIN clip, pad, 22 screws, 2 clinch nuts |

## 6. Clearances (ME §6)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-034 | Opening = YAML cut-out + 0.30 mm per side | ME §6, YAML `opening_rule` | M | pass — check 3 |
| REQ-035 | Minimum web between finished openings ≥ 1.5 mm | ME §6 | M | pass — check 10 (smallest web 1.60 mm, SW_PWR/SW_SVC) |
| REQ-036 | PCB slot: ≥1.0 mm to the slot bottom, ≥0.175 mm per side in Z at max board | ME §6 | M | pass — check 2 |
| REQ-037 | Rib pads touch the PCB only at Y 27–47; 5.0 mm relief elsewhere; bottom-side parts ≤6.5 mm | ME §6, ISS-024/031 | M | pass — rib relieved to 3.0 mm above the wall outside the pads |
| REQ-038 | Component to cover inner face ≥1.0 mm (28.0 mm available above the PCB) | ME §6 | M | pass — pedestal bottom 19.8 mm leaves 7.2 mm above the 12.6 mm PCB top for the CM5 module (6.5 mm) |
| REQ-039 | Mating plugs modelled; no collision with plate or each other; ≥1.0 mm apart | ME §6 | M | pass — check 6 (12 plugs, min gap 2.60 mm) |
| REQ-040 | Light-pipe hole = pipe OD + 0.10 mm | ME §6 | M | pass — Ø3.10 / Ø2.10, check 4 (radial error ≤0.01 mm) |
| REQ-041 | Button actuator gap 0.30 mm radial, travel ≥ switch travel + 0.2 mm | ME §6 | M | pass — Ø4.0 stem in a Ø4.6 bore, nose 0.30 mm from the actuator |
| REQ-042 | Antenna bulkheads: D-hole ≥4 mm from any edge, Ø13 envelope free | ME §6 | M | pass — check 10 |
| REQ-043 | SIM: latched 0.5 mm proud and pushed (`card_travel` 2.5 mm) must not touch the slot edges | ME §6, ISS-046 | M | pass — check 10 |

## 7. Modelling steps (ME §7)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-044 | Script-built document; `freecadcmd enclosure/generate.py` rebuilds from empty | ME §7, §A.3 | M | pass — clean rebuild takes ~1.5 s |
| REQ-045 | Profile sketch in X–Z, extruded along +Y from `-(bottom overhang + gap)` | ME §7.2/7.3 | M | pass |
| REQ-046 | Extrusion secondary ops: rib relief, H1/H2 tapped holes, DIN holes, keyholes, end-plate ports | ME §7.4 | M | pass |
| REQ-047 | Cover: plate at `inner_front_z`, 8 countersunk holes, pedestal height from the SoC Z, 19 light-pipe holes, label recess | ME §7.5 | M | pass — check 5 (30 % pad compression) |
| REQ-048 | End plates: 4 corner countersunk holes, every opening, D-holes, SIM slot, plunger bore, pinhole | ME §7.6 | M | pass |
| REQ-049 | Bonding faces as a named set | ME §7.9 | M | pass — `BondingFaces` group, 10 areas |
| REQ-050 | 1:1 label artwork (front, end plates, rating) | ME §7.10 | D | pass — `output/enclosure/labels/` |
| REQ-051 | Assembly places the PCB at (0, 0, `wall_back + pcb_z`) | ME §7.11 | M | pass — PCB at Z 11.0, `Acadia_Assembly` App::Part |
| REQ-052 | Part, booleans and extrusions only, no GUI, no sketches | ME §A.3, §B | M | pass |

## 8. Checks and outputs (ME §9–§11)

| ID | Requirement | Source | V | Status |
|---|---|---|---|---|
| REQ-053 | Check 1: zero interference PCB ↔ parts (>1e-3 mm³ = fail) | ME §9.1 | M | pass |
| REQ-054 | Check 3: opening contains the connector body + clearance | ME §9.3 | M | pass — YAML envelope and PCB STEP connector bodies |
| REQ-055 | Check 8: `fit-check.txt` with every result and the STEP SHA-256 | ME §9.8 | M | pass |
| REQ-056 | Check 9: IP20 sphere | ME §9.9 | M | pass |
| REQ-057 | Check 10: webs, tool envelope, SIM travel | ME §9.10 | M | pass |
| REQ-058 | Check 11: screw engagement ≥1.5×D | ME §9.11 | M | pass — 22 screws, min 4.4 mm (M2 clinch nut) |
| REQ-059 | STEP + STL (0.05 mm deflection) per part, assembly STEP, mech BOM | ME §11, §E.1 | M | pass |
| REQ-060 | One drawing per manufactured part (PDF + SVG + DXF) | ME §10 | D | pass — 6 sheets + assembly + exploded instructions |
| REQ-061 | Export exits non-zero on any check failure | ME §A.4 | M | pass — `export.py` returns 1 if any check fails |
| REQ-062 | Thermal estimate with the EE worst case in `docs/thermal.md` | ME §8 | A | pass |
| REQ-063 | Deviation / YAML change request process used, never silent clearance reductions | ME §A.3 | D | pass — `docs/deviations.md`, `docs/yaml-change-request.md` |
