# Acadia rev-A — ME Build Order: FreeCAD enclosure → build-house release

| Item | Value |
|---|---|
| Org / repo | `soccentric-acadia` / `Acadia-Hardware-Reference-Design` (`enclosure/` folder, `make enclosure-model`, `make enclosure`) |
| Electronics | Acadia rev-A carrier, 180 × 110 × 1.6 mm, CM5 + RP2040 (from the EE build) |
| Industry | Building automation / IoT — DIN-rail or wall mounting in plant rooms and control cabinets |
| Feature spec | `soccentric-acadia.md` |
| Interface contract | `soccentric-acadia-interface.yaml` (geometry — single source of truth) |
| EE partner | `soccentric-acadia-EE-KiCad.md` |

## A. How to use this document (read first)

You are an autonomous mechanical-design agent. Your job is to produce a **complete, production-intent enclosure** in FreeCAD for the Acadia PCB and a **build-house release package**, without asking questions. A human will not review your intermediate work. Treat this document as the work order.

### A.1 Read in this order
1. This file, start to finish.
2. The feature spec `soccentric-acadia.md`.
3. The interface contract `soccentric-acadia-interface.yaml`. It is the **single source of truth** for the PCB outline, mounting holes, every connector (position, height, mating direction, panel cut-out), LEDs, buttons, antennas and heat sources. The EE agent places the PCB from the same file.
4. The PCB STEP from the EE build: `output/3d/Acadia.step` (origin = PCB lower-left corner, board bottom at Z = 0). If it does not exist yet, build the enclosure from the YAML alone, then re-run the fit check when the STEP appears.
5. Datasheets/drawings of every connector named in the YAML (panel cut-out drawings) and every purchased mechanical part in section 5.

### A.2 Order of authority
1. Law and safety standards (section 3).
2. Connector and purchased-part manufacturer drawings.
3. `soccentric-acadia-interface.yaml` (geometry) and this document (everything else).
4. Existing enclosure templates in the repo (`enclosure/generate.py`, `enclosure/export.py`).

### A.3 Rules you must never break
- **Every dimension lives in the `params` spreadsheet** (or is computed from it). No magic numbers inside feature definitions. Port positions are read from the interface YAML by the generator script, not typed in.
- The model is **built entirely by script** (`enclosure/generate.py`, extended) so `make enclosure-model` rebuilds it headlessly and `make enclosure` exports and fit-checks it. You cannot use the FreeCAD GUI.
- Use only Part primitives, booleans, extrusions of sketches built by script, and expressions (the same rule the existing `generate.py` follows), so the FCStd opens in stock FreeCAD 1.0.x.
- **Production-intent from the start**: design for the production process in section 1 (draft, wall thickness, radii, fastening), and make prototypes from the same model.
- Never shrink a clearance below section 6 to make a part fit. If something cannot fit, log it in `docs/deviations.md` (enclosure) with the reason and the smallest change, and tell the EE side by writing the needed YAML change in `docs/yaml-change-request.md`.
- Items marked ⚠ came from public briefs. Verify against the manufacturer drawing; correct and log in `docs/deviations.md` if wrong.

### A.4 Definition of the deliverable
1. `enclosure/generate.py` (+ helpers) builds `enclosure/Acadia-Enclosure.FCStd` with every part in section 5 as a separate labelled solid and an assembly with the PCB.
2. `enclosure/export.py` (extended) exports STEP + STL per part, the full assembly STEP, runs the fit/interference checks in section 9 and **exits non-zero** on any interference or clearance violation.
3. `enclosure/drawings.py` (new) produces 2D PDF drawings per manufactured part with TechDraw (section 10).
4. `make build` produces everything in section 11 with no manual steps.
5. `enclosure/docs/release-report-rev-A.md` (section 13).

---

## B. Toolchain
| Tool | How | Used for |
|---|---|---|
| FreeCAD 1.0.x | `make setup` builds the pinned image; `make enclosure-model` runs `freecadcmd enclosure/generate.py`; `make enclosure` runs `enclosure/export.py` | Model, export, checks |
| TechDraw (headless) | `freecadcmd enclosure/drawings.py`; create `TechDraw::DrawPage` with a template, add `DrawViewPart`/`DrawViewSection`, dimensions by script, export with `TechDrawGui`-free `TechDraw.writeDXFPage` / page PDF export ⚠ (verify which export works headless in 1.0; if PDF export needs the GUI, export DXF + SVG and convert SVG→PDF with `rsvg-convert` or `cairosvg` in a container) | Drawings |
| PyYAML | Available in the FreeCAD image or vendored | Read the interface YAML |
| Mesh / MeshPart | Bundled | STL |

---

## C. Work sequence and gates (write results to `enclosure/docs/gates.md`)

| Phase | Work | Gate |
|---|---|---|
| 1 | Read inputs; list every requirement in `enclosure/docs/requirements.md` (ID, text, source, verification) | Every row of sections 1–8 has an ID |
| 2 | Purchased parts: confirm MPN and download the drawing of every item in section 5.2 | No part without a drawing or a logged deviation |
| 3 | Parametric skeleton: `params` spreadsheet with every value in section 4; YAML reader | Model rebuilds from an empty file with `make enclosure-model` |
| 4 | Main parts (section 5.1), then features (section 7) | Every opening in the YAML has a matching cut-out; `tools/check_openings.py` (FreeCAD script) passes |
| 5 | Checks (section 9) | Zero interferences; all clearances met; assembly sequence feasible |
| 6 | Drawings (section 10) | One drawing per manufactured part, all critical dimensions toleranced |
| 7 | Exports and package (section 11) | Every file exists and is non-empty |
| 8 | Report (section 13) | Checklist complete |

---

## D. Common design rules

| Rule | Value |
|---|---|
| Connector opening clearance (machined metal) | 0.30 mm per side around the connector body or panel-cut-out drawing |
| Connector opening clearance (moulded / die-cast) | 0.50 mm per side |
| Connector opening clearance (3D-printed prototype) | 0.40 mm per side |
| Panel thickness at connector openings | Must not exceed the connector's maximum panel thickness (from its drawing); counter-bore from inside if the wall is thicker |
| Mating plug clearance | Model the mating plug (RJ45, USB-A, USB-C, HDMI, terminal plug, SMA nut) and keep ≥ 1.0 mm around it outside the enclosure |
| Light pipe hole | Light-pipe OD + 0.10 mm (press-fit pipes per their drawing) |
| Button actuator gap | 0.30 mm radial; travel ≥ switch travel + 0.2 mm |
| PCB to wall | ≥ 1.0 mm (≥ 2.0 mm to metal walls where creepage requires; see section 3) |
| Component to wall/lid | ≥ 1.0 mm in Z above the tallest component under that area (from STEP) |
| Screws | Metric, ISO 7380 / ISO 14581 / ISO 4762, stainless A2 (A4 outdoors); one drive type per product (Torx T10 preferred) |
| Threads in aluminium | Tapped M3/M4 with ≥ 1.5× D engagement, or clinch/press inserts |
| Threads in plastic | Heat-set brass inserts (prototype) and moulded-in or ultrasonic inserts (production); boss OD ≥ 2.2× insert OD |
| General tolerance | ISO 2768-mK |
| Cosmetic | Surface class A (front/visible), B (sides), C (inside) |
| Material marking (plastics) | ISO 11469 symbol moulded inside |

---

## E. Common outputs and release rules

### E.1 `make build` must produce
| Output | Path |
|---|---|
| FreeCAD source | `enclosure/Acadia-Enclosure.FCStd` (committed) |
| STEP AP214 per manufactured part | `output/enclosure/<part>.step` |
| STL per part (0.05 mm linear deflection) | `output/enclosure/<part>.stl` |
| Assembly STEP (all parts + PCB + purchased parts) | `output/enclosure/Acadia-assembly.step` |
| 2D drawing PDF per manufactured part | `output/enclosure/drawings/<part>.pdf` |
| Exploded-view and assembly-instruction PDF | `output/enclosure/drawings/Acadia-assembly-instructions.pdf` |
| Mechanical BOM CSV | `output/enclosure/Acadia-mech-bom.csv` |
| Label artwork (1:1 SVG + PDF) | `output/enclosure/labels/` |
| Fit-check report | `output/enclosure/fit-check.txt` |

### E.2 Build-house package (`Acadia-rev-A-enclosure.zip`)
```
Acadia-rev-A-enclosure/
  README-build-house.md
  step/        one STEP per manufactured part + assembly STEP
  stl/         one STL per part (prototype printing)
  drawings/    one PDF per part + assembly instructions
  bom/         mech BOM CSV (with purchased-part MPNs and suppliers)
  labels/      label artwork
  source/      Acadia-Enclosure.FCStd
```

### E.3 README-build-house.md must state
Part list with quantity per unit and order quantity `<<QTY>>`; process and material per part (alloy/temper or resin grade with UL file), finish (anodise type/colour/thickness, powder RAL, texture spec); critical dimensions and inspection plan (first-article report on every part, CMM on toleranced features); thread and insert specs; masking requirements (bonding points, gasket faces, thermal contact faces); deburr and edge-break (0.2–0.5 mm); cosmetic classes; packaging (individual bags, no scratching of class-A faces); certificate of conformance and RoHS/REACH certificates; contact placeholder `<<CONTACT>>`.

---

## F. Final report (`enclosure/docs/release-report-rev-A.md`)
1. Summary: parts, process, material, overall size, mass estimate.
2. Gate table with evidence.
3. Fit-check result against the latest PCB STEP (date and hash of the STEP used).
4. Deviations and YAML change requests.
5. Thermal estimate (section 8) and what the prototype test must prove.
6. Package file list with SHA-256 sums.

**Mandatory before release:** ask the build house for a DFM review of every part, and test-fit printed or machined prototypes with a real assembled PCB before ordering production tooling.

---

# Project-specific sections

## 1. Enclosure definition (decisions already made — do not reopen)
| Item | Decision |
|---|---|
| Concept | **Aluminium U-channel extrusion** (back wall + two side walls with PCB slots and screw ports) + **flat aluminium front cover** carrying the CM5 thermal pedestal + **two aluminium end plates** (top and bottom) carrying every connector opening |
| Why this concept | The extrusion is the heatsink; the PCB slides into the side-wall slots; the cover goes on last and compresses the CM5 thermal pad **vertically** (a closed tube would shear the pad during insertion) |
| Orientation in use | Back wall on the DIN rail / wall; extrusion axis vertical; connectors exit top and bottom; front cover faces the user |
| Size target | Outer ≈ 187 (W, X) × 118 (H, Y, incl. end plates) × 44 (D, Z) mm — computed from section 4 |
| Ingress | **IP20** (finger-safe; control cabinet / plant room). Every opening is backed by a receptacle body ≤ 2.3 mm behind the outer plate face, so a Ø12.5 mm sphere cannot pass; checked in the model (§9 check 9) (ISS-020) |
| Mounting | 35 mm DIN rail (EN 60715) clip on the back, plus two keyhole slots for wall mounting |
| Environment | **0–50 °C ambient** (enclosure limit; same number in the spec, EE §3 and on the label), 5–95 % RH non-condensing, indoor, pollution degree 2. Full sustained load derates above 25 °C (§8) |
| Production process | Extrusion: custom 6063-T5 profile, cut to length, CNC secondary ops. Cover: 6061-T6 plate, CNC. End plates: 5052-H32 2.0 mm sheet, laser-cut + CNC countersinks |
| Prototype process | All three from CNC aluminium (6061-T6) using the **same** models; optional MJF PA12 print of the whole assembly for the first fit check |
| Finish | Bead blast + **Type II anodise**, black (extrusion, end plates) and natural/clear (front cover), 10–15 µm; mask all electrical bonding faces (section 7.9) |
| Colour/marking | Front: printed polyester label (section 7.10); end plates: UV-printed white legends |

## 2. Inputs
- Interface YAML: board outline, side-rail keep-out (the PCB's 0–3.5 mm and 176.5–180 mm X strips go into the slots), mounting holes H1/H2 (FE, into rib tapped holes), every edge connector (X position, edge, nominal opening), end-plate items (antenna bulkheads, SIM slot), LEDs (light-pipe positions), heat sources, `enclosure_reference` (PCB bottom 8.0 mm above the inner back wall; inner front-cover face 29.6 mm above PCB bottom).
- PCB STEP `output/3d/Acadia.step` for exact connector bodies and the CM5 module (its SoC location sets the thermal pedestal).
- Connector panel cut-out drawings (download for every MPN in the YAML; the YAML sizes are nominal only).

## 3. Regulatory and industry requirements
| Area | Requirement | Design consequence |
|---|---|---|
| Safety | IEC/EN 62368-1 enclosure rules (ES1/PS2 circuits only); IEC 60730-1 / UL 916 for building controls | Metal enclosure, no sharp edges (edge break 0.3–0.5 mm everywhere), all metal parts bonded together and to FE |
| Ingress | IEC 60529 **IP20** | No opening lets a Ø12.5 mm sphere pass the plate: openings follow the YAML `opening_rule`, and the receptacle body sits ≤ 2.3 mm behind each opening (the 15.0 × 16.2 USB-A and 16.2 × 13.8 RJ45 openings are closed by their receptacles). All circuits are ES1, so the test finger has no hazardous part to reach |
| Earthing / EMC | FE (functional earth) on J_PWR pin 3 bonds to the enclosure via H1; connector shells return to chassis; field-cable shields (J_SER, J_CAN pin 3) go to FE through 1 nF 2 kV ∥ 1 MΩ on the PCB (EE D17), never directly to the plate | Unanodised (masked) contact faces between extrusion, cover and end plates, and at the H1/H2 rib holes; star washers on the end-plate screws at two diagonal corners |
| Radio | External antennas only; bulkheads per antenna-module grants | SMA/RP-SMA bulkheads on the top end plate at the YAML positions: two staggered rows (z 11.0 / 23.5 above PCB top), same-row pitch 14 mm, diagonal ≥ 14 mm; nut A/F 8 mm ⚠ tightened with a nut driver (Ø13 mm envelope, YAML `tool_envelope_d`); D-cut holes per bulkhead drawing, ≥ 4 mm from every plate edge (ISS-028) |
| DIN rail | EN 60715 TS35 × 7.5 and × 15 | Clip must snap onto both rail depths |
| Markings | CE, UKCA, FCC (Supplier's DoC text), "Contains FCC ID" for each radio module ⚠, WEEE bin, rating (12–30 V DC, 60 W, **"24 V AC not supported"**), IP20, 0–50 °C, serial QR, manufacturer name/address | Rating label on the right side wall (section 7.10) |
| Materials | RoHS 3, REACH | Anodise and inks RoHS-compliant; no Cr(VI) passivation (use trivalent if any conversion coat is needed) |

## 4. `params` spreadsheet (every value; derived values computed by expressions)

| Alias | Value | Description |
|---|---|---|
| `board_L` | 180.0 | PCB X |
| `board_W` | 110.0 | PCB Y |
| `board_t` | 1.6 | PCB thickness |
| `wall_back` | 3.0 | Extrusion back-wall thickness |
| `wall_side` | 5.0 | Side-wall thickness (outer face to inner face) |
| `side_gap` | 1.5 | Slot engagement: the PCB enters each side wall by this much (YAML `pcb_slot_engagement`) |
| `slot_depth` | 2.5 | Slot depth into each side wall, from the inner face (slot bottom at X = −1.0 and X = 181.0 → 1.0 mm gap to the PCB edge) |
| `slot_w` | 2.05 | Slot width in Z, finished after anodise (+0.10/−0). Board 1.6 ± 0.10 → ≥ 0.175 mm per side at max board; anodise 10–15 µm/side is inside the tolerance (ISS-043) |
| `pcb_z` | 8.0 | PCB bottom above the inner back-wall face (YAML) = rib-pad top (datum when H1/H2 are screwed) |
| `pcb_to_cover` | 29.6 | PCB bottom face to inner front-cover face (YAML `inner_front_wall_z_from_pcb_bottom`) |
| `cover_t` | 3.0 | Front cover thickness |
| `endplate_t` | 2.0 | End-plate thickness |
| `endplate_gap` | 0.3 | Gap between the furthest connector face and the end-plate inner face (absorbs overhang tolerance, plate flatness and anodise; ISS-045) |
| `rib_w` | 6.0 | Width of the two internal support ribs (X) |
| `rib_x1` | 42.0 | Rib 1 centre X (= H1) |
| `rib_x2` | 119.0 | Rib 2 centre X (= H2) |
| `rib_h` | 8.00 ±0.05 | Rib-pad height above the inner back-wall face (= `pcb_z`). Tolerance chain (ISS-044): rib pad ±0.05 and slot centre position ±0.10 (EN 755-9 + CNC) → worst 0.15 mm < the 0.175 mm slot float, so the screwed PCB rests on the rib pads without being forced against a slot face |
| `rib_pad_y` | 27.0–47.0 | Y span of each rib pad (YAML `support_ribs.pad_y1/pad_y2`); elsewhere the rib is milled down to `rib_relief_h` |
| `rib_relief_h` | 3.0 | Rib height outside the pads, so THT leads of the edge connectors and relays clear it (ISS-031) |
| `screwport_d` | 2.6 | Bore of the profile screw ports (for M3 thread-forming screws) ⚠ check screw maker's recommendation for 6063. Port depth ≥ 7 mm |
| `cover_screw_pitch` | ≈ 37 | Cover screws along each side wall: **one continuous C-channel screw port per side-wall top, 4 screws per side (8 total) at this pitch** (ISS-025) |
| `fillet_out` | 2.0 | Outer edge radius of the profile |
| `edge_break` | 0.4 | Edge break on machined edges |
| `clr_metal` | 0.30 | Opening clearance (machined) |
| `lp_d_status` | 3.0 | Light pipe Ø, status LEDs |
| `lp_d_chan` | 2.0 | Light pipe Ø, channel LEDs |
| `pedestal_xy` | 22.0 | Thermal pedestal footprint (square), centred on the CM5 SoC from the STEP |
| `pad_t` | 1.0 | Thermal pad nominal thickness |
| `pad_comp` | 0.30 | Target pad compression (30 %) |
| `din_clip_screw` | M4 | DIN clip fixing, into the back-wall boss band |
| `din_boss_t` | 6.5 | Back-wall thickness in a 16 mm wide band (full length, part of the profile) under the DIN-clip holes: M4 engagement 6.0 mm ≥ 1.5 × D (ISS-042) |
| `keyhole_d1` | 8.0 | Keyhole head opening |
| `keyhole_d2` | 4.5 | Keyhole slot width |
| **Derived** | | |
| `inner_front_z` | `wall_back + pcb_z + pcb_to_cover` (= 40.6) | Inner face of the front cover from the back-wall outer face |
| `outer_D` | `inner_front_z + cover_t` (= 43.6) | Overall depth |
| `inner_x_min` | `side_gap` (= 1.5) | Inner face of the left side wall (X); the PCB edge strip 0–1.5 sits in the slot |
| `inner_x_max` | `board_L - side_gap` (= 178.5) | Inner face of the right side wall |
| `outer_x_min` | `inner_x_min - wall_side` (= −3.5) | Left outer face |
| `outer_W` | `board_L - 2*side_gap + 2*wall_side` (= 187.0) | Overall width (outer faces at X = −3.5 and 183.5) |
| `ext_len` | Y from the bottom end-plate inner face to the top end-plate inner face: (max connector overhang at the bottom edge + `endplate_gap`) + `board_W` + (max overhang at the top edge + `endplate_gap`), computed from the STEP (≈ 113.6) | Extrusion cut length |
| `outer_H` | `ext_len + 2*endplate_t` | Overall height (≈ 117.6) |

The generator must compute `ext_len` from the PCB STEP bounding box (connector faces), never hard-code it.

## 5. Parts

### 5.1 Manufactured parts (each a separate labelled solid)
| Label | Material / process | Notes |
|---|---|---|
| `Extrusion` | 6063-T5, custom profile, cut to `ext_len`, CNC ops | Back wall with a 6.5 mm DIN boss band, side walls with PCB slots, one continuous C-channel screw port per side-wall top for the cover, 4 corner screw ports for the end plates, two internal ribs (milled to pads at H1/H2) with tapped M3 holes, DIN-clip tapped M4 holes, keyhole slots |
| `FrontCover` | 6061-T6, 3.0 mm plate, CNC | Thermal pedestal (machined from a 25 mm blank, or a separate 6061 block screwed + thermal-greased to a 3 mm plate — choose the machined-from-solid version for production), light-pipe holes, countersunk cover screws, label recess 0.2 mm deep |
| `EndPlateTop` | 5052-H32, 2.0 mm, laser + CNC | Openings for J_SER, SW_TSER, J_CAN, SW_TCAN, J_DI, J_RLY, J_SIM slot (+ SIM cover screw holes), ANT1–4 bulkheads (two rows) |
| `EndPlateBottom` | 5052-H32, 2.0 mm, laser + CNC | Openings for J_PWR, J_SVC, J_ETH, J_USB3, J_HDMI0, J_HDMI1, SW_PWR plunger, SW_SVC pinhole, J_ANA |
| `SimCover` | 5052-H32, 1.0 mm | Small cover over the SIM slot, 2× M2 screws |
| `PwrPlunger` | POM (acetal), machined or moulded | Button plunger through the bottom end plate onto SW_PWR, captive by a shoulder |

### 5.2 Purchased parts (verify MPN and download drawings)
| Item | Qty | Example MPN | Notes |
|---|---|---|---|
| DIN rail clip, TS35, screw-mount, PA/POM with spring | 1 | Phoenix Contact / Bopla / Hammond 1455DIN-class ⚠ | Two M4 screws into the back wall |
| Light pipe Ø3 × ~30 mm, press-fit | 5 | Bivar VLP-xxx-1-F (length to suit) ⚠ | Status LEDs |
| Light pipe Ø2 × ~30 mm, press-fit | 14 | Bivar VLP-xxx-2 or Lumex equivalent ⚠ | Channel LEDs |
| Thermal pad 1.0 mm, ≥ 3 W/m·K, soft (Shore 00 ≤ 50) | 1 | Bergquist GAP PAD TGP 3000 / Laird Tflex 300 ⚠ | 22 × 22 mm |
| Cover screws M3 × 8 ISO 14581 (flat countersunk, Torx T10), A2, thread-forming (DIN 7500 CE) | 8 | — | 5 mm engagement in the C-channel ≥ 1.5 × D (ISS-042) |
| End-plate screws M3 × 8 ISO 14581 A2, thread-forming | 8 | — | 6 mm engagement; 2 with serrated washers for bonding |
| Rib screws M3 × 8 ISO 7380 A2 + M3 serrated washer | 2 | — | H1/H2 (FE bonding); 8 − 1.6 PCB − 0.6 washer = 5.8 mm engagement, tapped hole 9 mm deep (rib pad + back wall) |
| DIN clip screws M4 × 6 ISO 7380 A2 | 2 | — | |
| SMA/RP-SMA bulkheads + U.FL pigtails (150 mm; 200 mm for ANT4/ZB) | 4 | per EE antenna list ⚠ | Nut + lock washer |
| Rubber feet (desk use, optional) | 4 | 3M SJ5302 | |
| Rating label (polyester, laser-printable, UL 969) | 1 | Brady B-423 or 3M 7871 ⚠ | Right side wall |
| Front label (polyester, 0.2 mm, printed, UL 969) | 1 | — | In the cover recess |
| Terminal plugs (shipped with unit) | 6 | per EE BOM | Not part of the enclosure, but modelled for clearance |

## 6. Clearances specific to Acadia
| Item | Value |
|---|---|
| PCB slot: board edge to slot bottom | 1.0 mm (X) |
| PCB slot: Z clearance | ≥ 0.175 mm each side at max board thickness (slot 2.05, board 1.6 ± 0.10) |
| Bottom-side component keep-out over ribs | The rib **pads** touch the PCB bottom along X = 39–45 and 116–122 for Y 27–47 only (H1/H2 plated pads bear on them — FE bond); elsewhere the rib is relieved 5.0 mm below the PCB. Bottom-side parts elsewhere ≤ 6.5 mm (BT1 5.5 mm) (ISS-024, ISS-031) |
| Component to front-cover inner face | ≥ 1.0 mm (tallest: stacked USB-A ≈ 16 mm vs 29.6 − 1.6 = 28.0 mm available) |
| Terminal plugs | Plug body + screwdriver access: keep the end-plate opening ≥ plug outline + 0.5 mm; allow wire exit straight out of the plate |
| All openings | **One rule (YAML `opening_rule`, ISS-026/027):** receptacle faces sit 2.3 mm behind the outer plate face, so the YAML `cutout_w/h` is the mating-plug envelope for USB-C (12.4 × 6.5) and HDMI (20.5 × 8.5, plug survey ⚠) and the receptacle panel cut-out for RJ45, USB-A and the terminal headers. Opening = YAML cut-out + `clr_metal` per side. Minimum web after clearance 1.5 mm (all YAML webs ≥ 1.6 mm) |
| RJ45 | Opening per the magjack's panel cut-out; plug latch must be reachable with a thumb |
| Antenna bulkheads | D-cut per drawing; ≥ 4 mm from any edge; nut-driver envelope Ø13 mm free of any other bulkhead, nut, plug or SIM cover |
| SIM | Model the nano-SIM as a mating part: latched position 0.5 mm proud of the plate outer face, pushed position `card_travel` (2.5 mm ⚠) further in; neither position may touch the slot edges (slot 14.0 × 2.2 + `clr_metal`) (ISS-046) |

## 7. Modelling steps (script them in this order inside `enclosure/generate.py`)
1. **Read inputs:** load the YAML; load the PCB STEP if present; compute `ext_len` and the CM5 SoC centre (from the STEP: the largest component body inside the CM5 module outline, or the YAML `heat_sources.U_CM5` if the STEP is missing).
2. **Profile sketch (X–Z plane):** back wall (thickness `wall_back`), side walls (`wall_side`) from Z = 0 to `inner_front_z`; on each side wall: PCB slot (centre Z = `wall_back + pcb_z + board_t/2`, width `slot_w`, depth `slot_depth`), **one continuous C-channel screw port along the top for the cover** (bore `screwport_d`; the 4 cover screws per side can sit anywhere along it), and two corner screw ports for the end plates; two internal ribs (width `rib_w`, height `rib_h`) at `rib_x1`, `rib_x2`; the DIN boss band (`din_boss_t`, 16 mm wide, centred in X) on the back wall; outer radius `fillet_out`. Coordinates: PCB origin is at X = 0, Y = 0 in this model; the profile spans X = −3.5 … 183.5.
3. **Extrude** the profile along +Y by `ext_len`, starting at Y = −(bottom overhang + `endplate_gap`).
4. **Extrusion secondary ops:** mill both ribs down to `rib_relief_h` outside `rib_pad_y`; tapped M3 holes in the rib pads at H1 (42, 37) and H2 (119, 37), depth 9; DIN-clip M4 tapped holes in the boss band per the clip drawing, centred in X and Y; two keyhole slots on the back face at X = 30 and X = 150, Y = mid-height; tapped/plain screw-port ends for the end plates.
5. **Front cover:** plate `outer_W` × `ext_len` × `cover_t` at Z = `inner_front_z`; 8 countersunk holes over the cover screw ports (4 per side, evenly spaced, ≥ 10 mm from the ends); **thermal pedestal** on the inner face centred on the CM5 SoC, footprint `pedestal_xy`, height = `inner_front_z` − (SoC top Z in enclosure coordinates) − `pad_t·(1 − pad_comp)`; light-pipe holes at every YAML LED (X, Y) — Ø`lp_d_status` + 0.10 for status LEDs, Ø`lp_d_chan` + 0.10 for channel LEDs; label recess 0.2 mm deep covering the LED area with a 1 mm margin.
6. **End plates:** each `outer_W` × `outer_D` × `endplate_t` with 4 countersunk corner holes onto the profile screw ports; one opening per YAML connector on that edge at its X and Z (Z = PCB-top Z in enclosure + YAML `z_center`), sized per `opening_rule` (YAML cut-out + `clr_metal`); fail the build if any web < 1.5 mm; ANT bulkhead D-holes at the YAML (x, z_center) of both rows; SIM slot with 2 × M2 tapped holes for `SimCover`; SW_PWR plunger bore + shoulder; SW_SVC pinhole Ø1.6.
7. **Plunger and SIM cover** solids.
8. **Purchased-part placeholders:** DIN clip, light pipes (cylinders of the right length), bulkheads, screws (simple solids) for the assembly and BOM.
9. **Bonding faces:** add a named face set (`Bond_*`) where anodise must be masked: rib tops around H1/H2 (⌀8 mm), end-plate contact strips (5 mm wide) on the extrusion ends and the plates, cover contact strips along the side-wall tops. Drawings call these out.
10. **Labels:** create 1:1 SVG artwork: front label (logo, "Acadia", LED legends PWR / ACT / STATUS / SYS / LTE, DI1–8, R1–4, SER, CAN next to the light-pipe holes), end-plate legends (exact YAML `label` strings, centred under each opening; "24 V DC — NO AC" beside J_PWR), rating label (text in section 3, incl. "24 V AC not supported" and "0–50 °C; full load derates above 25 °C").
11. **Assembly:** place the PCB STEP at (0, 0, `wall_back + pcb_z`) in the enclosure frame; add all parts; save the FCStd.

## 8. Thermal design
- Heat sources (YAML): CM5 6 W typ / 12 W max, 5 V bucks 0.7/2.8 W, NVMe 2/8.3 W, LTE 0.5/2.5 W (average), relays 0.8 W, isolators 0.4/2.2 W, other ≈ 1.5 W.
- Path: CM5 SoC → 1.0 mm pad → machined pedestal → 3 mm cover → extrusion **only through the 8 M3 screws and the masked contact strips along the side-wall tops** → air (natural convection + radiation; black anodise ε ≈ 0.85). The single-`h` hand estimate below assumes the whole surface is isothermal; that cover→extrusion joint is not modelled and must be measured on the prototype (or modelled in a thermal FEA) (ISS-029).
- Hand estimate (write it into `enclosure/docs/thermal.md` with your own numbers): external area ≈ 0.069 m²; h ≈ 8 W/m²·K → G ≈ 0.55 W/K.
  - Typical internal dissipation ≈ 9 W → ΔT ≈ 16 K (case ≈ 66 °C at 50 °C ambient).
  - **EE worst case (EE §6.2):** 56 W input, of which ≈ 46.6 W are electrical loads; USB-A and display power (≈ 14 W) leave the box in the cables, so the **internal worst case is ≈ 33 W** → ΔT ≈ 60 K. That is not sustainable at any rated ambient; it is an unlikely simultaneous maximum (CPU, NVMe and LTE all at peak).
  - Allowed internal dissipation for a 70 °C case limit: P = G × (70 − T_amb) → **11 W at 50 °C, 17.6 W at 38 °C, 24.8 W at 25 °C**.
- Rating to state on the label and in the manual: "0–50 °C ambient. Sustained full load derates above 25 °C (CPU/NVMe throttling)". The software power policy (EE §6.2) keeps the steady internal load inside the curve above. If you find a better heat path (machined fins on the cover outside the LED area, a thermal pad from the NVMe to the cover), add it and update the estimate.
- Prototype test (record in the report): thermocouples on the pedestal, cover centre, and CM5 (via `vcgencmd measure_temp`) at 25 °C and 40 °C ambient, 60 min stress.

## 9. Checks (`enclosure/export.py` must run all; any failure → exit 1)
1. PCB STEP vs enclosure: zero interference with every manufactured part (volume > 1e-3 mm³ = fail).
2. PCB edges sit inside the slots with the clearances in section 6.
3. Every YAML edge connector has an opening in the correct end plate whose outline contains the connector body (from the STEP) + `clr_metal`.
4. Every YAML LED has a light-pipe hole within 0.1 mm of its (X, Y).
5. Thermal pedestal compresses the pad between 20 % and 40 % at nominal tolerances (compute from STEP SoC top Z).
6. Mating-plug models (RJ45, USB-A, USB-C, HDMI, terminal plugs, SMA nuts) inserted into each opening do not collide with the end plate or each other.
7. Assembly order feasible: PCB slides into the slots with end plate removed; H1/H2 screws reachable from the front before the cover is fitted; cover screws reachable from the front; end-plate screws reachable from top/bottom.
8. Write `output/enclosure/fit-check.txt` with each check's result (1–11) and the SHA-256 of the PCB STEP used.
9. **IP20 sphere check:** a Ø12.5 mm sphere placed at each opening, moved along −(opening normal), collides with a receptacle body or plate before its centre passes the plate inner face.
10. **Webs and tools:** every web between finished openings ≥ 1.5 mm; the Ø13 nut-driver envelope of each bulkhead is free; the SIM card (latched and pushed positions) clears the slot.
11. **Screw engagement:** every screw's thread engagement ≥ 1.5 × D (M3 ≥ 4.5 mm, M4 ≥ 6.0 mm) from the screw and port/boss geometry.

## 10. Drawings (TechDraw, one PDF per manufactured part)
| Part | Views | Must show |
|---|---|---|
| Extrusion profile | Section A-A (profile, 2:1) | Every profile dimension, wall thicknesses, DIN boss band, slot width/depth tolerance (slot_w 2.05 +0.10/−0 after anodise), C-channel screw ports, rib height (8.00 ± 0.05 at the pads, 3.0 relieved), fillets; alloy/temper; extrusion tolerances per EN 755-9; the tolerance chain of `rib_h` |
| Extrusion machined | Front, back, top, side, isometric | Cut length (±0.1), tapped holes (thread, depth), DIN clip holes, keyholes, bonding-mask areas, anodise spec |
| Front cover | Top, section through pedestal, isometric | Light-pipe hole positions (±0.05 true position), hole Ø (+0.05/0), pedestal height (±0.05) and flatness (0.05), countersinks, label recess, finish |
| End plates (2) | Front, isometric | Every opening position (±0.1) and size (+0.1/0), D-cuts, countersinks, legend artwork reference, bonding-mask strips |
| SIM cover, plunger | Views + section | All dimensions |
| Assembly | Exploded isometric + front/top/side views | Balloon references to the mech BOM, screw torques (M3 into aluminium: 0.8 N·m; M4: 1.5 N·m ⚠), assembly order steps 1–8 |

## 11. Outputs
Everything in section E.1. Part names: `extrusion`, `front-cover`, `end-plate-top`, `end-plate-bottom`, `sim-cover`, `pwr-plunger`.

## 12. Build-house package specifics
- Quantities: `<<QTY>>` per order; extrusion: request die quotation (one-off tooling) plus a CNC-machined prototype quote using the same drawings.
- Inspection: first-article report on every part; CMM on the profile section (slot, ribs), pedestal height and light-pipe hole pattern.
- Finish masking per section 7.9; anodise thickness check on a witness coupon.
- Packaging: individual bags, cover class-A face protected with film.

## 13. Done checklist (`enclosure/docs/release-report-rev-A.md`)
- [ ] All six manufactured parts modelled from `params` + YAML; rebuilds with `make enclosure-model`
- [ ] Every opening/LED/antenna/SIM in the YAML has its feature; checks in section 9 all pass against the latest PCB STEP
- [ ] Service access: USB-C service port and SW_SVC pinhole reachable from outside; RP2040 Tag-Connect `J_SWD`, CM5 console `J_CON`, `J_WDDIS` and internal DIP `SW_CFG` reachable by removing the front cover only (no need to slide the PCB out)
- [ ] NVMe swappable by removing the front cover only
- [ ] Bonding faces masked and called out; FE path from J_PWR pin 3 to every metal part documented
- [ ] Thermal estimate written with the EE worst case; rating text on the label matches it ("0–50 °C", "24 V AC not supported")
- [ ] IP20 sphere, web, tool-envelope, SIM and screw-engagement checks (9–11) pass
- [ ] Drawings, STEP, STL, mech BOM, labels, assembly instructions exported by `make build` and packed in the build-house zip
