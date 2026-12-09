# Acadia rev-A enclosure — release report

Build order: `soccentric-acadia-ME-FreeCAD.md`
Interface contract: `soccentric-acadia-interface.yaml` (schema 2, rev-A)
Model: `enclosure/Acadia-Enclosure.FCStd` (script-built, headless FreeCAD 1.0.2)
Date of the recorded run: see the artefact hashes in §6 (STEP headers carry the
export timestamp, so a re-run produces new STEP hashes with identical geometry).

---

## 1. Summary

| Item | Value |
|---|---|
| Concept | Aluminium U-channel extrusion (back wall + two side walls with PCB slots and two support ribs, cut to 113.6 mm) + screw-down front cover carrying the CM5 thermal pedestal + two 2.0 mm end plates |
| Overall size | **187.00 (X) × 117.60 (Y) × 43.60 (Z) mm** (six manufactured parts; the 1.0 mm SIM cover and the SMA nuts sit outside this envelope) |
| Extrusion cut length | 113.60 mm (from `ext_len` = 1.5 + 0.3 + 110.0 + 1.5 + 0.3) |
| Parts | 6 manufactured (`Extrusion`, `FrontCover`, `EndPlateTop`, `EndPlateBottom`, `SimCover`, `PwrPlunger`) + 21 purchased/BOM lines |
| Material / process | 6063-T5 extrusion (custom die, CNC secondary ops); 6061-T6 cover (CNC, machined pedestal); 5052-H32 2.0 mm end plates (laser + CNC); 5052 1.0 mm SIM cover; POM plunger |
| Finish | Bead blast + Type II anodise 10–15 µm: black (extrusion, end plates, SIM cover), clear (cover); all bonding faces masked |
| Mass estimate (aluminium only) | **569 g** (extrusion 303 g, cover 193 g, end plates 72 g, SIM cover 0.3 g at 2.70 g/cm³); + fasteners, bulkheads, light pipes, DIN clip ≈ 40 g |
| Ingress | IP20 (verified, check 9) |
| Mounting | TS35 DIN clip on the back (2× M4 into the 6.5 mm boss band) + 2 keyholes at X 30 / 150 |
| Rating | 12–30 V DC, 60 W, 24 V AC not supported, IP20, 0–50 °C ambient, full load derates above 25 °C |
| PCB interface | H1 (42, 37) and H2 (119, 37), M3 tapped 9 mm deep in the masked rib pads; PCB bottom datum Z = 11.0 mm |

Thermal (details in `docs/thermal.md`): external area 0.0705 m², G ≈ 0.55 W/K,
typical 9 W → ΔT = 16 K (66 °C case at 50 °C ambient); allowed internal
dissipation for a 70 °C case is 11.0 W at 50 °C, 17.6 W at 38 °C, 24.8 W at
25 °C; the 33 W EE worst case gives ΔT = 60 K and is not sustainable at any rated
ambient (software power policy must keep the load inside the curve).

## 2. Gate table (evidence in `docs/gates.md`)

| Phase | Gate | Result |
|---|---|---|
| 1 Requirements | every row of §1–§8 has an ID | pass — 63 rows (`docs/requirements.md`) |
| 2 Purchased parts | MPN + drawing, or a logged deviation | partly — DEV-14 (no vendor drawings offline), all ⚠ MPNs carried in the BOM |
| 3 Parametric skeleton | model rebuilds from an empty file | pass — `make -C enclosure model` (deleted FCStd, rebuilt in 1.0 s) |
| 4 Parts and features | every YAML opening/LED/antenna/SIM has its feature | pass — checks 3, 4, 10 |
| 5 Checks | zero interference, clearances met, assembly feasible | pass — checks 1, 2, 6, 7, 11 |
| 6 Drawings | one drawing per manufactured part | pass — 6 part sheets (PDF + SVG + DXF) + assembly + exploded instructions |
| 7 Exports | every file exists and is non-empty | pass — 47 files, `export.py` and `drawings.py` exit 0 |
| 8 Report | checklist complete | pass — this document |

## 3. Fit check

Source: `output/enclosure/fit-check.txt` (check 8 of ME §9 is that file).

| # | Check | Result | Measurement |
|---|---|---|---|
| 1 | PCB and parts interference | **PASS** | 0 common volume > 1e-3 mm³ (PCB ↔ 6 parts, and 15 part pairs) |
| 2 | PCB sits in the slots, §6 clearances | **PASS** | slot 2.050 mm, 0.175 mm per side at max board, centre 11.800, slot floor 1.00 mm from the board edge |
| 3 | Every YAML connector has its opening | **PASS** | 15 openings, void and sized cut-out + 0.6 mm (max error 0.01 mm) |
| 4 | Every YAML LED has a light-pipe hole | **PASS** | 19 LEDs, max radial error 0.01 mm |
| 5 | Thermal pad 20–40 % compression | **PASS** | 30 % (pedestal 19.80, SoC top 19.10, pad 0.70 mm) |
| 6 | Mating plugs clear plates and each other | **PASS** | 12 plugs, min gap 2.60 mm (≥1.0 required) |
| 7 | Assembly order feasible | **PASS** | slide corridor clear, all 18 screwdriver approaches clear |
| 9 | IP20 Ø12.5 mm sphere | **PASS** | 15 openings; sphere centre stays ≥6.0 mm outside the plate inner face; max travel 2.2 mm (blocked by the receptacle body 2.3 mm behind the outer face) |
| 10 | Webs, tool envelopes, SIM travel | **PASS** | smallest web 1.60 mm; 4 × Ø13 envelopes free; both SIM positions clear |
| 11 | Screw engagement ≥1.5 × D | **PASS** | 22 screws, min 4.4 mm (M2 + clinch nut), M3 ≥5.0 mm, M4 6.0 mm |

**PCB STEP used:** `output/3d/Acadia.step` (356 solids, SHA-256
`779e02881e6b0016929439bddb768900edfb8671411a45161d1f2701a8eadcfe` at the last
build). The model imports it, applies the single KiCad-STEP Y flip/Z offset and
runs checks 1–11 against the real connector bodies and the CM5 module. Check 1
reports 0 interference with all six manufactured parts; `ext_len` is 113.6 mm.

## 4. Deviations and change requests

18 deviations are logged in `docs/deviations.md`; none reduces a ME §6 clearance.
The ones that change a dimension are:

| ID | Change | Reason |
|---|---|---|
| DEV-01 | Cover screws / C-channel at X 180.4 / −0.4 instead of the wall centreline (181.0 / −1.0) | a Ø6.0 countersunk M3 head needs 3.0 mm to the cover edge; the 5.0 mm wall gives 2.5 mm |
| DEV-02 | Front outer profile edges R0.8 (rear edges R2.0 as specified) | the C-channel leaves a 1.2 mm land |
| DEV-03 | Cover-screw pitch 31.2 mm (4 per side, ≥10 mm from the ends) instead of ≈37 | 37 × 3 + 2 × 10 = 131 > 113.6 mm |
| DEV-05 | Bottom-side clearance 4.5 mm over the DIN boss band (X 82–98) | 6.5 mm back wall needed for M4 ≥1.5 × D (ISS-042) |
| DEV-06 | SIM cover screws into 2 × M2 clinch nuts | 2.0 mm 5052 tapped M2 gives 1.0 × D < 1.5 × D |
| DEV-07 | SW_PWR / SW_SVC apertures follow the YAML opening rule (4.6 × 4.6, 2.2 × 2.2) | one opening rule beats two (ISS-026/027) |
| DEV-11/13 | Pedestal centre and `ext_len` resolved from the PCB STEP | the STEP was present at the final build; pedestal and cut length rechecked |

YAML change requests: `docs/yaml-change-request.md` (YCR-01…YCR-07) — bottom-side
keep-out over the DIN band, `wall_side` 6.0 mm (or an explicit cover-screw axis),
aperture shape for switch/plunger openings, SIM-cover envelope, antenna D-hole
definition, screw-engagement rule for inserts, and the `ext_len` source of truth.

## 5. Thermal estimate and prototype test

Full analysis in `docs/thermal.md`. Summary: G ≈ 0.55 W/K (0.0705 m², h = 8
W/m²K); typical 9 W → ΔT 16 K; **EE worst case 33 W internal → ΔT 60 K (110 °C
case at 50 °C ambient), not sustainable** — allowed dissipation 11.0 W at 50 °C,
17.6 W at 38 °C, 24.8 W at 25 °C for a 70 °C case. The SoC → pedestal → cover →
extrusion chain adds ≈15 K at the 12 W CM5 maximum, of which 5–7 K is the bolted
cover joint (0.4–0.6 K/W assumed).

Prototype must prove: 60 min combined stress at 25 °C and 40 °C ambient;
case ≤ 70 °C, CM5 ≤ 80 °C (`vcgencmd measure_temp`); measured ΔT within ±25 % of
the estimate; pedestal-to-extrusion ΔT consistent with a joint ≥ 0.4 W/K at
0.8 N·m. If the joint is worse, add a compliant graphite interface or more screws
before production tooling.

## 6. Package file list (as produced by the recorded run)

`output/enclosure/` (47 files). SHA-256 truncated to 16 hex characters here; the
full digests are reproducible with `sha256sum` on the listed paths.

| File | Bytes | SHA-256 (first 16) |
|---|---|---|
| `extrusion.step` | 97227 | `22a09e0f5bdd03e0` |
| `front-cover.step` | 135672 | `d067042ddd17df11` |
| `end-plate-top.step` | 99816 | `9bd2e87c3f86a790` |
| `end-plate-bottom.step` | 71524 | `c53b0611cfb54d1f` |
| `sim-cover.step` | 26824 | `8341dba54d2ac453` |
| `pwr-plunger.step` | 6847 | `d7282e0ecb1198b1` |
| `Acadia-assembly.step` | 573900 | `07a6ea111e50a071` |
| `Acadia-mech-bom.csv` | 3650 | `da33d757510d84e3` |
| `fit-check.txt` | 3163 | `ad5a5aa0edd12d1c` |
| `drawings/extrusion.pdf` | 159104 | `75fee73d2ded2a9a` |
| `drawings/extrusion-profile.pdf` | 30968 | `a99612b0e43286bb` |
| `drawings/front-cover.pdf` | 259354 | `989e372d063d95d3` |
| `drawings/end-plate-top.pdf` | 87190 | `a10a5d8cc067be9c` |
| `drawings/end-plate-bottom.pdf` | 39994 | `543fd91846b18e40` |
| `drawings/sim-cover.pdf` | 7437 | `48ffced91b87bdb7` |
| `drawings/pwr-plunger.pdf` | 9122 | `d4e75d30c098e467` |
| `drawings/Acadia-assembly.pdf` | 163115 | `90c45fe3bd62f90e` |
| `drawings/Acadia-assembly-instructions.pdf` | 250036 | `0cba2ae6465d3627` |
| `labels/front-label.svg` | 4299 | `af994048448dd297` |
| `labels/rating-label.svg` | 1423 | `355a68f60c4e15ec` |

Also present (same conventions): 6 × `.stl` (0.05 mm deflection), 6 × `.dxf`
(TechDraw projections: 48–81 circles/arcs and 6–53 lines per part), 10 × `.svg`
drawings, 6 × label `.svg`/`.pdf`, and the source `enclosure/Acadia-Enclosure.FCStd` (134 666 bytes,
`4306fa97c1858e83…`).

Source tree:

```
enclosure/
  params.csv            159 rows: every ME §4 value + 47 derived expressions
  acadia_params.py      CSV/YAML reader, shared geometry, YAML cross-check
  generate.py           builds Acadia-Enclosure.FCStd from an empty document
  export.py             STEP/STL/BOM + the 10 executable §9 checks
  drawings.py           per-part PDF/SVG/DXF + assembly + labels
  draw_lib.py           vector SVG/PDF writer (no external converter needed)
  Makefile              model / export / drawings / all / verify / clean
  docs/                 requirements, gates, deviations, thermal, release report, YCRs
```

## 7. Done checklist (ME §13)

- [x] All six manufactured parts modelled from `params` + YAML; rebuilds with `make -C enclosure model`
- [x] Every opening/LED/antenna/SIM in the YAML has its feature; checks 3, 4, 10 pass. Checks 1 and 3 run against the YAML envelope only until `output/3d/Acadia.step` exists (REQ-012 / DEV-13)
- [x] Service access: USB-C service port and SW_SVC pinhole are on the bottom plate (outside); `J_SWD`, `J_CON`, `J_WDDIS`, `SW_CFG` and the NVMe are reachable by removing the 8 cover screws only (pedestal footprint 22 × 22 at 76.5–98.5 / 51–73 does not cover them)
- [x] NVMe swappable by removing the front cover only (no PCB removal; the cover inner face clears the tallest part, 16.0 mm, by 12.0 mm; the 22 × 22 pedestal sits only over the CM5 module)
- [x] Bonding faces masked and called out (`BondingFaces` group, 10 areas); FE path H1/H2 → ribs → back wall → end plates → cover documented
- [x] Thermal estimate with the EE worst case; the label rating matches ("0–50 °C", "24 V AC not supported", derating above 25 °C)
- [x] IP20 sphere, web, tool-envelope, SIM and screw-engagement checks (9–11) pass
- [ ] Drawings, STEP, STL, mech BOM, labels, assembly instructions packed in `Acadia-rev-A-enclosure.zip` — files exist and are listed above; the zip is made by the project-root release step (not created here, root Makefile is EE-owned)
- [ ] DFM review by the build house and a first-article/prototype fit with a real assembled PCB — **mandatory before production tooling**
- [x] PCB STEP fit check (REQ-012) — passed against `output/3d/Acadia.step`
- [ ] Purchased-part MPN confirmation (DEV-14) — pending vendor drawings

## 8. Exact commands used

```sh
cd Acadia-Hardware-Reference-Design/enclosure

# model (rebuilds from an empty document)
freecadcmd enclosure/generate.py          # or: make -C enclosure model

# exports + checks (exits 1 if any check fails)
freecadcmd enclosure/export.py            # or: make -C enclosure export

# drawings, assembly instructions, labels
freecadcmd enclosure/drawings.py          # or: make -C enclosure drawings

# everything
make -C enclosure all                     # model -> export -> drawings
```

Runtime on this machine: model 1.0 s, export 43 s (the geometric checks dominate),
drawings 1 s (hidden-line projection only).
