# Acadia rev-A — EE Build Order: KiCad design → contract-manufacturer release

| Item | Value |
|---|---|
| Org / repo | `soccentric-acadia` / `Acadia-Hardware-Reference-Design` (KiCad project at repo root, `PRODUCT := Acadia` in the Makefile) |
| Compute | Raspberry Pi **CM5** (BCM2712 + RP1), production SKU with eMMC + wireless |
| Co-processor / embedded controller | **RP2040** chip-down (the "Pico" in the org's pin-map contract) |
| What you build | 6-layer **carrier board**, 180 × 110 mm, for a DIN-rail building-automation gateway |
| Industry | Building automation / IoT (BMS, HVAC, energy monitoring) |
| Feature spec | `soccentric-acadia.md` |
| Interface contract | `soccentric-acadia-interface.yaml` (geometry — single source of truth) |
| Enclosure partner | `soccentric-acadia-ME-FreeCAD.md` |

## A. How to use this document (read first)

You are an autonomous hardware-design agent. Your job is to produce a **complete, manufacturable KiCad design** for the board defined here and a **contract-manufacturer (CM) release package**, without asking questions. A human will not review your intermediate work. Treat this document as the work order.

### A.1 Read in this order
1. This file, start to finish, before you touch anything.
2. The feature spec `soccentric-acadia.md` (same folder).
3. The interface contract `soccentric-acadia-interface.yaml` (same folder). It is the **single source of truth** for board outline, mounting holes, connector positions, LED/button/antenna positions and heat sources. The ME agent builds the enclosure from the same file.
4. The org's existing hardware and software contracts listed in section 1.4 of this file.
5. The datasheets and vendor design guides listed in the BOM (section 5). Download each one before you use the part.

### A.2 Order of authority (when two sources disagree)
1. Law and safety standards (section 3).
2. Silicon/module vendor datasheets, hardware design guides and errata.
3. The org's executable contracts (pin maps, board manifests) named in section 1.4.
4. This document.
5. Reference designs.

When a lower source disagrees with a higher one, follow the higher one and record the difference in `docs/deviations.md` (date, item, what this document said, what you did, source with document number + page/table).

### A.3 Rules you must never break
- **Never invent a pin number, footprint, land pattern or component value from memory.** Take it from the datasheet, record the source in `docs/value-provenance.md` (part, parameter, value, datasheet ID, page/table/equation), then use it.
- Items marked ⚠ in this document were written from public product briefs. **Verify each one** against the datasheet before use. If it is wrong, correct it, log it in `docs/deviations.md`, and carry on.
- If a part is obsolete, not recommended for new designs (NRND), or has no stock at two authorised distributors, use the listed alternate. If no alternate is listed, pick a part that meets every requirement in that BOM row (function, ratings, package class, temperature grade, lifecycle), log it in `docs/deviations.md`, and carry on. **Do not stop.**
- Do not remove a feature listed in the feature spec or this document to make the design easier. If something truly cannot fit, log it in `docs/deviations.md` with the reason and the smallest possible reduction.
- Do not change the org's executable contracts (section 1.4) yourself. Allocate new signals only on pins those contracts leave free, and write the proposed contract change to `docs/contract-change-proposal.md`.
- Everything must be **reproducible from scripts** in `tools/` and committed to git. Hand edits in the KiCad GUI are not possible for you, so every schematic sheet, the PCB placement, the routing steps and every output come from scripts or `kicad-cli`.
- Never commit vendor 3D models, datasheets or reference files whose licence forbids redistribution. Fetch them with a script into a git-ignored folder (as Acadia-Edge does with `tools/fetch-cm5io-reference.sh`).

### A.4 Definition of the deliverable
At the end, the repository `Acadia-Hardware-Reference-Design` contains:
1. KiCad 10 project at the repo root: `Acadia.kicad_pro`, `Acadia.kicad_sch` (+ hierarchical sheets), `Acadia.kicad_pcb`, project-local libraries in `lib/`.
2. `pinout.yaml` fully filled in (no `TBD`), `docs/datasheets.md` complete, `docs/bring-up.md` and `docs/test-spec.md` written, and the working records `docs/requirements.md`, `docs/gates.md`, `docs/deviations.md`, `docs/value-provenance.md`, `docs/contract-change-proposal.md` (or "no change"), `docs/compliance.md` and `docs/toolchain.md` complete.
3. `make build` produces every manufacturing output (section 16) with zero manual steps, and `make check` (which you add) runs ERC, DRC and every verification script with zero errors.
4. A release tag `rev-A` with `Acadia-rev-A-mfg.zip` attached (section 17).
5. A final report `docs/release-report-rev-A.md` (section H and the checklist in section 19).

---

## B. Toolchain (pinned; already set up in the repo)

| Tool | Version / how to run | Used for |
|---|---|---|
| KiCad | 10.0.6 via Docker image `kicad/kicad:10.0.6` (see repo `Makefile`). Run `make setup` once | ERC, DRC, all exports |
| `kicad-cli` | `docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp/home -v "$PWD":/work -w /work --entrypoint kicad-cli kicad/kicad:10.0.6 …` (the Makefile's `$(KICAD)`) | Exports and checks |
| KiCad Python (`pcbnew`) | Same image with `--entrypoint python3`. First check `python3 -c "import pcbnew; print(pcbnew.Version())"` works in the image ⚠ | PCB generation, placement, routing helpers, zone fills |
| Schematic generators | Copy `tools/kigen.py`, `tools/kisch.py`, `tools/verify_netlist.py`, `tools/gen_pcb.py` (pattern) from `soccentric-acadia/Acadia-Edge/tools/` into this repo's `tools/` and adapt. These write KiCad 10 schematic files from Python with deterministic UUIDs | Every schematic sheet |
| Freerouting | 2.x (Java 21) in a Docker container you add to `docker/`. Input: Specctra DSN exported with `pcbnew.ExportSpecctraDSN`; output SES imported with `pcbnew.ImportSpecctraSES` ⚠ verify API names in KiCad 10 | Routing of **non-critical** nets only (section 13) |
| FreeCAD | 26.3 headless (`make enclosure`) | Fit check against the enclosure (ME agent owns the model) |
| Python 3 | Host or container | Verification scripts in `tools/` |

Run `kicad-cli pcb export --help` and `kicad-cli sch export --help` once and record the available export formats in `docs/toolchain.md`. Use IPC-2581 and ODB++ exports if your KiCad build has them; otherwise skip them and say so in the release report.

---

## C. Work sequence and gates

Do the phases in order. A phase ends only when its gate passes. Write the gate result (command, output summary, pass/fail) into `docs/gates.md`.

| Phase | Work | Gate (must pass to continue) |
|---|---|---|
| 1 | Read everything; download datasheets; write `docs/requirements.md` (one row per requirement: ID, text, source, verification method) | Every row of the feature spec and of sections 1–19 of this file (including outputs, CM package, test spec and done checklist) has a requirement ID |
| 2 | Part verification: for every BOM row confirm MPN, lifecycle, stock at ≥ 2 authorised distributors, temperature grade, package; fill `docs/datasheets.md` | No BOM row without a verified MPN or a logged deviation |
| 3 | Libraries: symbols, footprints, 3D models in `lib/`; footprints checked against datasheet land patterns (IPC-7351 nominal) | `tools/check_libs.py` (you write it): every symbol has a footprint, every **component** footprint has a 3D model or a documented exception in `lib/3d-exceptions.txt` (test points, fiducials, mounting holes, logos, Tag-Connect pads), fetched vendor models listed in `lib/3d-fetched.txt` count as present after `make fetch-models`, every part has the required fields (section 5.2) |
| 4 | Schematic: generate every sheet in section 8 by script | `kicad-cli sch erc --exit-code-violations` returns 0 (waivers only via documented ERC exclusions); `tools/verify_netlist.py` reports 0 problems against the generators' intent; every net in section 7 present with the exact name |
| 5 | Schematic self-review against section 8 checklists and the vendor schematic checklists | `docs/reviews/schematic-review-rev-A.md` complete, no open items |
| 6 | Board setup: stackup, net classes, design rules (section 11) | Rules file committed; stackup matches section 11 |
| 7 | Placement from `soccentric-acadia-interface.yaml` + section 12 | `tools/check_placement.py` (you write it): every interface-contract item within ±0.10 mm / ±0.1° of the YAML; no courtyard overlaps; 3D STEP exported and FreeCAD fit check passes (`make enclosure` reports no interference) |
| 8 | Routing (section 13) | `kicad-cli pcb drc --exit-code-violations --schematic-parity` returns 0; `tools/check_hs.py` (you write it) confirms impedance net classes, skew and length limits of section 13 |
| 9 | Planes, stitching, silkscreen, fab notes | DRC still 0; silkscreen check (no silk on pads, all refdes readable) |
| 10 | Outputs via `make build` | Every file in section 16 exists and is non-empty; `tools/check_outputs.py` (you write it) passes |
| 11 | CM package, test spec, release report | Section 19 checklist all ticked |

---

## D. Common electrical rules (apply on every sheet)

- **Title block** on every sheet: product `Acadia`, sheet name, revision `rev-A`, date, "Designed by: LLM agent", "Reviewed by: —".
- **Net names**: every net that leaves a sheet has a global or hierarchical label with the exact name from section 7. No unnamed inter-sheet nets.
- **No floating inputs**: every unused IC input is tied per datasheet; every unused connector pin has a no-connect flag.
- **Decoupling**: per the datasheet; at minimum 100 nF X7R 0402 per power pin plus the bulk value the datasheet asks for, on the same sheet as the IC.
- **Passives**: resistors 0402 1 % thick film unless stated; capacitors X7R (≤ 10 µF) or X5R (> 10 µF) with voltage rating ≥ 2× the rail for ceramics on rails ≥ 12 V, ≥ 1.5× otherwise; derate for DC bias using the vendor's curve.
- **Protection on every external connector** (anything that leaves the enclosure): ESD (IEC 61000-4-2 ±8 kV contact, ±15 kV air), plus surge/burst protection on power and field wiring as section 3 requires.
- **Test points**: 1.0 mm round SMD pads (or through-hole where noted) on every power rail, every PG/enable, every reset, every boot strap, every debug UART line, every isolated channel, and at least one GND test point per 50 × 50 mm area. Name them `TP_<net>`.
- **Board ID**: an I²C EEPROM or resistor strap readable by software, programmed with product, revision and serial number at test (section 18).
- **Assembly variants**: optional features use the KiCad `DNP` field plus a `Variant` field (`STD`, `FULL`, or as named in section 5). The BOM export makes one file per variant.
- **Current-carrying copper**: size per IPC-2152 for ≤ 20 °C rise; write the width table into `docs/value-provenance.md`.
- **Isolation barriers**: keep creepage and clearance per section 3 on **all** layers; no copper (including planes and pours) crossing the barrier except the isolator itself.

---

## E. Common layout rules (apply everywhere)

- Solid reference plane under every controlled-impedance trace; never route a high-speed pair across a plane split or gap.
- Stitching vias within 1.0 mm of every layer-change via of a high-speed pair.
- Switch nodes, inductors and hot loops of every switching regulator on the outer layer, compact, away from MIPI, HDMI, USB 3, PCIe, Ethernet MDI, crystals and RF.
- Crystals: guard ring to GND, no traces under them on adjacent layers.
- Thermal vias under every exposed pad per the datasheet.
- Copper pour on outer layers tied to GND with stitching vias every ≤ 5 mm along the board edge and ≤ 10 mm across the board; no isolated copper islands.
- Keep ≥ 0.5 mm copper-to-board-edge (≥ 1.0 mm for planes), except connector shells that must reach the edge.
- Fiducials: three 1.0 mm global fiducials per populated side (asymmetric), plus a local pair beside every BGA or ≤ 0.5 mm pitch part.
- Silkscreen: refdes for every part, pin-1 and polarity marks, connector names and pin numbers at every external connector, board name, revision, `rev-A`, date-code box, serial-number box, and a clear area for regulatory marks (CE, UKCA, FCC, WEEE, UL file).

---

## F. Common output and release rules

### F.1 `make build` must produce (add targets to the Makefile as needed)
`make build` depends on `make fetch-models`, which runs every vendor-model/reference fetch script into the git-ignored folder first, so `make build` and `make check` succeed from a clean clone without committing non-redistributable files.

| Output | Path | Tool / command |
|---|---|---|
| Gerber X2, every copper layer incl. inner layers, paste, mask, silk, Edge.Cuts | `output/fab/gerbers/` | `kicad-cli pcb export gerbers --layers <all layers>` — **update `GERBER_LAYERS` in the Makefile to include `In1.Cu … InN.Cu`** |
| Excellon drill (PTH and NPTH separate) + drill map PDF | `output/fab/drill/` | `kicad-cli pcb export drill --excellon-separate-th --generate-map --map-format pdf` ⚠ check flag names |
| IPC-D-356 netlist | `output/fab/` | `kicad-cli pcb export ipcd356` if available ⚠; otherwise IPC-2581 carries the netlist |
| IPC-2581 and/or ODB++ | `output/fab/` | if available in KiCad 10.0.6 |
| Pick-and-place CSV (both sides, mm, board-origin = drill origin = lower-left) | `output/assembly/` | `kicad-cli pcb export pos --format csv --units mm --side both --use-drill-file-origin` |
| BOM CSV + XLSX per variant | `output/bom/` | `kicad-cli sch export bom` with fields `Reference,Value,Footprint,MPN,Manufacturer,Alt MPN,Description,${QUANTITY},${DNP}` grouped by MPN; XLSX via a Python script |
| Schematic PDF | `output/docs/` | `kicad-cli sch export pdf` |
| Fab drawing PDF | `output/docs/` | Generated from a `Fab` drawing sheet in the PCB (User.Drawings / F.Fab layers) exported with `kicad-cli pcb export pdf` |
| Assembly drawings PDF (top, bottom) | `output/docs/` | `kicad-cli pcb export pdf --layers F.Fab,Edge.Cuts` and `B.Fab,Edge.Cuts` |
| Board STEP (all parts) | `output/3d/Acadia.step` | `kicad-cli pcb export step --drill-origin --subst-models --force` |
| Board outline DXF | `output/3d/Acadia-outline.dxf` | `kicad-cli pcb export dxf --layers Edge.Cuts` |
| ERC and DRC reports (JSON + text) | `output/reports/` | `kicad-cli sch erc --format json`, `kicad-cli pcb drc --format json --schematic-parity` |

### F.2 Fab drawing content (must all be on the drawing)
Board name and revision; layer count; finished thickness and tolerance; stackup table (layer, material, thickness, copper weight); impedance table (net class, layer, target, tolerance ±10 %, reference planes); laminate (Tg ≥ 150 °C, UL 94 V-0, IPC-4101/126 or as section 11 states); surface finish (ENIG unless stated); solder mask colour and type; silkscreen colour; minimum trace/space and drill; via types and fill/cap requirements; board outline dimensions and tolerance (±0.15 mm); IPC-6012 class; electrical test 100 %; RoHS; UL marking location; date code and fab logo location; panelisation (section 17).

### F.3 CM package (`Acadia-rev-A-mfg.zip`)
```
Acadia-rev-A-mfg/
  README-CM.md                 # see F.4
  fab/        gerbers/, drill/, ipc (356 / 2581 / ODB++), fab-drawing.pdf
  assembly/   pos-top.csv, pos-bottom.csv, assembly-top.pdf, assembly-bottom.pdf
  bom/        Acadia-rev-A-bom-<variant>.csv/.xlsx, avl.csv
  3d/         Acadia.step
  docs/       schematic.pdf, test-spec.md, programming.md, bring-up.md
  programming/  images and scripts named in programming.md (with SHA-256 sums)
  compliance/ rohs-reach-requirements.md, declaration templates
```

### F.4 README-CM.md must state
Quantity per variant; IPC-A-610 class; IPC-6012 class; surface finish; stencil thickness (and step stencil if needed); special processes (conformal coating areas and keep-outs, underfill, press-fit, back-drill); panelisation request; parts consigned by us vs. sourced by CM (e.g. compute module); handling of moisture-sensitive parts (MSL); X-ray inspection of every BGA/QFN on first article; AOI 100 %; flying-probe or ICT coverage expectation; programming and functional test steps (pointer to test-spec.md); labelling (serial number label format, QR content); packaging (ESD bags, foam, carton labelling); first-article inspection report and certificate of conformance required; RoHS/REACH certificates required; contact for engineering questions (EQ) — leave a placeholder `<<CONTACT>>`.

---

## G. Verification scripts you must write (all in `tools/`, all run by `make check`)

| Script | Checks |
|---|---|
| `check_libs.py` | Every symbol has a footprint; every component footprint has a 3D model or a listed exception (`lib/3d-exceptions.txt`), fetched models per `lib/3d-fetched.txt`; required fields filled; no library outside `lib/` or the KiCad standard libraries |
| `verify_netlist.py` | Netlist equals the generators' intent (adapted from Acadia-Edge) |
| `check_pin_map.py` | Every signal in the org's executable pin-map contract lands on the stated SoC pin, and no contract pin is used for anything else. If the repo already has `tools/check_pin_map.py`, extend it under that name; otherwise create it under that name (one name everywhere) |
| `check_pinout_yaml.py` | `pinout.yaml` matches the netlist pin by pin for every connector |
| `check_placement.py` | PCB matches `soccentric-acadia-interface.yaml` (positions, rotations, sides, heights) |
| `check_hs.py` | Each high-speed net is in the right net class; intra-pair skew and max length per section 13; via count limits |
| `check_power.py` | Every regulator's computed output (from feedback resistors in the netlist) is within 1 % of target; every rail has a test point and bulk capacitance per section 6 |
| `check_outputs.py` | Every output in F.1 exists, Gerber layer count equals stackup layer count, drill files present, BOM has no empty MPN, pos file has every fitted part |

---

## H. Final report (`docs/release-report-rev-A.md`)
1. Summary: what was built, variants, board size, layer count.
2. Gate table (all phases) with pass evidence.
3. Every deviation (link to `docs/deviations.md`).
4. Every ⚠ item: verified value and source.
5. Known risks and what the first prototype build must prove (from section 18).
6. Contract change proposal summary (if any).
7. File list of the CM zip with SHA-256 sums.

**Mandatory before sending to the CM:** request the CM's DFM/DFA review and answer their engineering questions (EQs) before production. A qualified electrical engineer should also review the rev-A package; this agent's gates catch rule violations but cannot guarantee first-pass success on high-speed or safety circuits.

---

# Project-specific sections

## 1. Product definition

### 1.1 What it is
A DIN-rail (or wall) mounted gateway for building plant rooms and risers. A CM5 runs Linux (Acadia-OS) with the BMS/edge software; an RP2040 runs real-time field I/O and is the board's always-on embedded controller (power sequencing, button, CM5 supervision, status LED). Field wiring arrives on pluggable right-angle terminals on the top and bottom edges; computer ports (Ethernet, USB, HDMI, service USB-C) are on the bottom edge.

### 1.2 Assembly variants
| Variant | Fitted | Not fitted (DNP) |
|---|---|---|
| `STD` (default production) | Everything in this document except the FULL-only items; `R_EXPCS` (SPI0 CE1 → `J_EXP` pin 8) fitted | PoE PD module + its rectifiers and `U_IN2`/`Q_IN2`; LTE module (socket and SIM holder **are** fitted); TPM + its reset FET; audio amp + speaker header; I²S mic; fan |
| `FULL` (reference/demo) | Everything, including PoE PD module, TPM, audio amp, mic | `R_EXPCS` (CE1 belongs to the TPM, ISS-051); fan (fit by hand when needed) |

Each optional part carries `Variant=FULL` (or `Variant=STD` for `R_EXPCS`) in its symbol fields; `make build` exports one BOM per variant.

### 1.3 Decisions already made (do not reopen)
| # | Decision | Reason |
|---|---|---|
| D1 | Board 180 × 110 mm, 6 layers, 1.6 ± 0.10 mm, PCB parallel to the DIN/back face, connectors on the top and bottom edges | Fits a custom aluminium extrusion enclosure; the 180 mm edges carry all field terminals and ports |
| D2 | Power input **12–30 V DC** (24 V DC nominal, SELV / Class 2). 24 V AC is **not** supported | Keeps every converter within 36 V parts after the eFuse's over-voltage cut-off; 24 V AC sites use a DIN 24 V DC PSU |
| D3 | The org's pin-map contract `pin-map/board_rev_a.json` (contract 1.0) is obeyed for every pin function; the only change is the Pico-link device name (D4). New signals only on GPIOs it leaves free | HAL, Configuration and OS consume that contract and CI checks it (`tools/check_pin_map.py`) |
| D4 | The Pico link stays on **GPIO0/1**, which are RP1 **UART1** (CM5 DS Table 1): `dtoverlay=uart1-pi5` ⚠, device **`/dev/ttyAMA1`**, and `force_eeprom_read=0` in `config.txt` (GPIO0/1 are the HAT-ID bus at boot, CM5 DS §2.6.2). The contract's `ttyAMA2` cannot land on GPIO0/1, and UART2's own pins GPIO4/5 are taken → `docs/contract-change-proposal.md` entry `pico_link: ttyAMA2 → ttyAMA1` (ISS-004) | Only legal pin pair; the RP2040 keeps its real-time I/O role |
| D5 | CAN is **classic CAN via MCP2515** on SPI0 CE0 (contract and board manifest say `fd: false`). CAN FD is a rev-B contract change | Changing the controller breaks the contract and the driver |
| D6 | RS-485 and RS-232 share **one** isolated port on UART0 (`/dev/ttyAMA0`), selected by software (board manifest: modes `rs232`, `rs485`). Transceiver **ADI LTC2870** (single-pin RS-232/RS-485 select, integrated switchable 120 Ω termination, built-in fail-safe) ⚠; SP339E only as a last-time-buy alternate with its own sheet variant (ISS-006, ISS-062) | Contract and board manifest; one GPIO selects the mode; SP339E is under a 2026 discontinuation notice |
| D7 | RTC = the **CM5 on-module RTC** (I²C1 0x52) with **BT1 CR2032 on CM5 `VBAT`** (primary cell, `rtc_bbat_vchg` charging disabled). No external RTC (ISS-009) | The RV-3028 sits at the same address on the same bus; the contract's `has_rtc: true` is met by the module |
| D8 | Reuse the Raspberry Pi **CM5 IO Board rev 2** KiCad reference (RP-008099) for the CM5 footprint and the HDMI, Ethernet, USB 3, PCIe/M.2, MIPI and CM5 power-pin circuits, exactly as Acadia-Edge did (`tools/fetch-cm5io-reference.sh`, `tools/strip_reference.py`) | Proven layout and pin mapping |
| D9 | RP2040 embedded-controller patterns from Acadia-Edge (`docs/05-embedded-controller.md`): FET-isolated CM5 control lines, no back-powering, W25Q32JVSS flash, 12 MHz ABM8 crystal | Proven, documented, firmware exists for the pattern |
| D10 | `+5V_SYS` is **fail-on**: if the EC is in reset or blank, +5V_SYS turns on and the CM5 boots | A building gateway must come back after a power cut even if the EC firmware is missing; the EC can still force it off |
| D11 | Enclosure is aluminium (custom extrusion + end plates) and acts as the heatsink; all antennas are external | Metal box blocks on-module antennas |
| D12 | **Every part that has a signal into a CM5 pin is powered from `+3V3_CM5` or sits behind an Ioff buffer powered from `+3V3_CM5`** (table in §6.3). `+3V3_CM5` budget ≤ 150 mA ⚠ (check the CM5 DS output limit) | CM5 DS §4.2.1: no voltage on any CM5 pin while the module is off (ISS-008) |
| D13 | `GPIO_VREF` (pin 78) → `+3V3_CM5`; `USB_OTG_ID` (pin 101) → GND (fixed host); `EEPROM_nWP` (pin 20) → SW_CFG pole 2 (ON = GND = boot EEPROM write-protected; production default ON) (ISS-001/002/003) | Mandatory CM5 pins |
| D14 | Two 5 V rails: `+5V_SYS` (LM61495, 10 A, fail-on) for the CM5, 3.3 V bucks, field and isolators; `+5V_USB` (LM61460, 6 A) for USB-A VBUS, HDMI 5 V, display, fan and audio. On PoE (`POE_PRESENT`) `+5V_USB` is switched off **in hardware** (ISS-053/054) | Restores ≥ 30 % margin on each buck; PoE 25.5 W cannot carry the USB loads |
| D15 | Isolators `ISOW7741` run in the recommended **5 V → 5 V** mode (VDD from `+5V_SYS`, 110 mA); `TXU0304` fixed-direction translators (VCCA = `+3V3_CM5`, VCCB = `+5V_SYS`, Ioff both sides) sit between each isolator and the 3.3 V logic (ISS-005, ISS-008) | 3.3 V → 5 V is not a recommended ISOW mode; ISOW side-1 logic levels follow VDD |
| D16 | Analog outputs: MCP4728 on `+3V3_AON` with its **internal 2.048 V reference (gain ×1)**, OPA2192 non-inverting gain ≈ 4.94 (40.2 kΩ / 10.2 kΩ) → 10.1 V full scale (ISS-007) | Reaches 10 V with the 3.3 V EC bus unchanged; reference accuracy independent of the AON rail |
| D17 | Field-cable shields (`SER_SHLD`, `CAN_SHLD`) go to **FE** through 1 nF 2 kV ∥ 1 MΩ at the terminal, never to the isolated ground (ISS-023) | Keeps the shield outside the isolation barrier; one topology in EE, YAML and ME |
| D18 | External watchdog **TI TPS3431** supervises the RP2040 (kick from RP2040 GPIO29, WDO → RP2040 RUN, disable jumper `J_WDDIS`); the EC supervises Linux (heartbeat over the Pico link; 3 missed beats → GLOBAL_EN power-cycle); BCM2712 watchdog enabled in Linux (ISS-019) | Spec "hardware watchdog with GPIO kick" with no CM5 GPIO left |
| D19 | Fan: GPIO12 is the **only** PWM driver (74LVC1G07 open-drain buffer, `+3V3_CM5`-powered), tach on GPIO13 with a 10 kΩ pull-up to `+3V3_CM5`, fan supply from a TPS22918 switch enabled by `+3V3_CM5` (fan stops when the CM5 is off); the CM5's dedicated `Fan_PWM`/`Fan_Tacho` pins are NC (ISS-010) | CM5 DS §2.11 |
| D20 | Board is shipped **1-up, no panel**; X edges routed smooth (ISS-037) | X edges slide in the enclosure slots |

### 1.4 Org contracts you must obey
| File | What it fixes |
|---|---|
| `soccentric-acadia/Acadia-Hardware-Reference-Design/pin-map/board_rev_a.json` | Every CM5 GPIO already allocated (section 7.1 reproduces it) |
| `soccentric-acadia/Acadia-Configuration/board-manifests/acadia.json` | Peripheral names and capabilities: `ttyAMA0` RS-485/RS-232, Pico link (`ttyAMA2` → `ttyAMA1` by proposal, D4), `can0` classic CAN, `has_rtc: true` |
| `soccentric-acadia/Acadia-HAL/src/platform_rpi5.h` | CM5 constants the software already assumes |
| `soccentric-acadia/Acadia-Hardware-Reference-Design/tools/check_pin_map.py` | The repo's pin-map checker. Extend it (keep the name `check_pin_map.py` everywhere, ISS-057); it must pass after your work with the D4 proposal applied |
| Repo `Makefile`, `enclosure/`, `pinout.yaml` schema | Build system and file formats you extend, not replace |

### 1.5 Reuse sources (copy, then adapt)
| Source | Take |
|---|---|
| `soccentric-acadia/Acadia-Edge/tools/` | `fetch-cm5io-reference.sh`, `strip_reference.py`, `kigen.py`, `kisch.py`, `verify_netlist.py`, `gen_pcb.py`, `gen_ec_rp2040.py` (pattern for the EC sheet) |
| `soccentric-acadia/Acadia-Edge/docs/02,03,04,05,07,08` | Parts already proven for CM5 power, USB, M.2, EC; stackup and routing rules; bring-up steps |
| CM5 IO Board rev 2 reference | CM5 footprint `Raspberry-Pi-5-Compute-Module`, HDMI/Ethernet/USB3/M.2/MIPI sheets, footprints and 3D models (git-ignored, fetched by `make fetch-models`) |

### 1.6 Feature reductions against the spec (copy into `docs/deviations.md`)
| Spec item | Rev-A | Reason |
|---|---|---|
| CM5 JTAG header | Omitted; RP2040 SWD (`J_SWD`) is the board's debug port | BCM2712 JTAG is only on module test points TP48–TP52 (CM5 DS App. A) (ISS-015) |
| 40-pin Pi header | Omitted; `J_EXP` 2×8 + `J_QWIIC` | All 28 RP1 GPIOs are used by the contract and board functions (ISS-012) |
| Audio codec, line out, 3.5 mm | Speaker amp + I²S mic, FULL only | No free I²S pins for a codec control bus; building gateways need alarm tones, not line audio (ISS-016) |
| LoRaWAN SX1302 | Not on board; USB concentrator on USB-A / `J_XUSB` | No mPCIe slot or antenna position left (ISS-013) |
| microSD | Not brought out | SDIO exists only on CM5 Lite (ISS-014) |
| Supercap RTC hold-up | CR2032 only | Supercap gives days, CR2032 gives years (ISS-017) |

---

## 2. Mandatory baseline (every SoCcentric board)
| Requirement | Implementation on Acadia |
|---|---|
| Production parts only | CM5 **with eMMC and wireless**, reference SKU **CM5108032** (8 GB / 32 GB / wireless); the board must work with every eMMC+wireless SKU. No Lite SKU. All ICs active, industrial temperature grade where offered |
| JTAG / SWD | RP2040: SWD on Tag-Connect **TC2050-IDC-NL** footprint (`J_SWD`) **and** to CM5 GPIO16 (SWCLK) / GPIO4 (SWDIO) through an Ioff bus switch so Linux can flash it with OpenOCD. nRF52840 radio: Tag-Connect TC2030-IDC-NL footprint (`J_ZBSWD`). CM5: no JTAG reachable from the carrier (§1.6) |
| Programming interface | CM5 eMMC: **rpiboot** over the service USB-C (`J_SVC`) with SW_SVC held at power-on (or EC-asserted nRPIBOOT). Boot EEPROM: `rpi-eeprom` with SW_CFG pole 2 OFF, then back ON. RP2040: SWD, or ROM USB bootloader through the on-board USB hub (CM5 asserts `PICO_BOOTSEL` then pulses `PICO_RESET`). nRF52840: SWD or USB DFU |
| Debug UART (terminal) | `J_SVC` USB-C → USB2422 2-port hub → **CP2102N** → CM5 dedicated debug UART (`/dev/ttyAMA10`, CM5 DS §2.8) through an Ioff buffer. Also on `J_CON`, 3-pin JST-SH BM03B-SRSS-TB, Raspberry Pi debug-connector pinout |
| NVMe | M.2 M-key, PCIe Gen 2 x1 (reference circuit), standoffs for 2230 / 2242 / 2280 at the YAML `standoffs.m2_mkey` positions, NVMe boot (`BOOT_ORDER=0xf416` documented in bring-up) |
| eMMC | On the CM5 (16–64 GB depending on SKU) |

---

## 3. Regulatory, safety and industry requirements

| Area | Requirement | Design consequence |
|---|---|---|
| Electrical safety | IEC/EN 62368-1 (ICT/AV) as the primary standard; IEC/EN 60730-1 + UL 916 (energy management equipment) for building-control listing | All circuits are **SELV/ES1**. Power input from a Class 2 / LPS / PS2 24 V DC supply. Relay contacts rated and labelled **SELV only (≤ 30 V DC / 24 V AC, 3 A)** — mains switching is forbidden on this board |
| EMC emissions | EN 55032 / CISPR 32 **Class B**; FCC Part 15 Subpart B Class B; ICES-003 | Spread-spectrum not available on CM5 — rely on layout: solid planes, filtered I/O, ferrites on field lines entering the enclosure, chassis bonding of connector shells |
| EMC immunity | EN 55035 **and** EN 61000-6-2 (industrial) — building automation HBES/BACS: EN IEC 63044-5-2 / -5-3 ⚠ | ESD ±8 kV contact / ±15 kV air on every external connector; EFT ±2 kV on power and ±1 kV on field signal lines; surge IEC 61000-4-5 ±1 kV line-to-earth on 24 V input and field lines (TVS + series R); conducted RF 10 V |
| Radio | RED 2014/53/EU (EN 300 328, EN 301 893, EN 301 489-1/-17/-52), FCC Part 15C/E, ISED | Use only pre-certified radios (CM5 wireless, LTE M.2 module, 802.15.4 module). Antenna type and max gain must match each module's grant; record antenna gain limits in `docs/compliance.md` |
| Cybersecurity | EN 18031-1 (RED delegated act, mandatory for internet-connected radio equipment), IEC 62443-4-2 component requirements; EU Cyber Resilience Act readiness | TPM 2.0 footprint (fitted in FULL), secure boot capable CM5, boot-EEPROM write-protect (SW_CFG pole 2), unique per-device credentials provisioned at test (section 18), debug interfaces documented and lockable |
| Isolation | RS-485/RS-232 and CAN ports isolated (functional, ≥ 2.5 kV rms rated parts); DI inputs isolated (IEC 61131-2) | PCB creepage ≥ **3.0 mm** and clearance ≥ **2.0 mm** across every isolation barrier on all layers (functional isolation, pollution degree 2, ≤ 60 V working). No plane under isolators. Two separate isolated grounds: `GND_ISO_SER`, `GND_ISO_CAN`; DI field grounds `COMA`, `COMB`. Cable shields go to FE (D17), never to an isolated ground. ISOW7741 secondary-side 4 mm copper keep-out per DS |
| Digital inputs | IEC 61131-2 Type 1/3, 24 V | ISO1212 current-limited inputs (section 8.11) |
| Materials | RoHS 3 (EU 2015/863), REACH SVHC, WEEE marking, conflict-minerals declaration | Lead-free parts and finish; silkscreen WEEE bin area |
| Flammability | PCB laminate UL 94 V-0 | Fab drawing |
| Environment | Operating **0–50 °C ambient** (enclosure limit, fanless; the CM5 itself is rated −20…+85 °C, CM5 DS §4.4), storage −40 to 85 °C, 5–95 % RH non-condensing | Industrial-grade (−40 to 85 °C) ICs where available; electrolytics ≥ 105 °C, prefer polymer. Full sustained load derates above 25 °C (ME §8) |
| Protocols (software, for awareness) | BACnet/IP + MS/TP (BTL), Modbus RTU/TCP, KNX/IP, MQTT, OPC UA, Zigbee 3.0 / Thread / Matter | Hardware provides RS-485 (MS/TP, Modbus RTU), Ethernet, 802.15.4 radio |

---

## 4. Architecture

```mermaid
flowchart LR
  subgraph PWRIN[Power input]
    J_PWR[24 V DC terminal] --> TVS1[TVS SMDJ33CA 3 kW] --> CMC[CM choke] --> IDEAL1[LM74700 + FET<br/>reverse block]
    POE[PoE PD module 12 V<br/>FULL only] --> IDEAL2[LM74700 + FET]
    IDEAL1 --> EFUSE[TPS16630 eFuse<br/>OVP 33 V, ILIM 6 A]
    IDEAL2 --> EFUSE
    EFUSE --> SHUNT[INA226 shunt] --> VIN[VIN_SYS 12–33 V]
  end
  VIN --> B5[LM61495 5.1 V / 10 A<br/>+5V_SYS fail-on]
  VIN --> B5U[LM61460 5.1 V / 6 A<br/>+5V_USB, off on PoE]
  VIN --> AON[LMR36006 3.3 V<br/>+3V3_AON always on]
  B5 --> M2PWR[AP3441 3.3 V<br/>+3V3_M2, PCIE_PWR_EN]
  B5 --> SYS33[AP3441 3.3 V<br/>+3V3_SYS]
  B5 --> RLY5[TPS22918<br/>+5V_FIELD, PWR_EN]
  RLY5 --> BOOST[TPS61040 15 V<br/>+15V_AO]
  B5 --> ISOP[ISOW7741 x2 VDD]
  B5U --> USBV[USB-A VBUS, HDMI 5 V, display, fan switch, MAX98357A]
  AON --> EC[RP2040 EC + I/O] --- WDT[TPS3431 watchdog]
  B5 --> CM5((CM5))
  CM5 -- 3V3 out --> V3CM5[+3V3_CM5: GPIO_VREF, MCP2515, TPM, EEPROM, Ioff buffers]
  CM5 -- PCIe --> NVME[M.2 M-key NVMe]
  CM5 -- USB3-0/1 --> USBA[Stacked USB-A 3.0]
  CM5 -- HDMI0/1 --> HDMI[2x HDMI]
  CM5 -- GbE --> RJ45[RJ45 magjack + PoE taps]
  CM5 -- MIPI0/1 --> FPC[DSI + CSI FPC]
  CM5 -- USB2 host, OTG_ID=GND --> SW[TS3USB221A]
  SW -- default --> HUB[USB2514B hub] --> LTE[M.2 B-key LTE] & ZB[802.15.4 module] & ECUSB[RP2040 USB] & XUSB[Internal USB header]
  SW -- rpiboot --> SVCHUB[USB2422 hub] --> SVC[USB-C service]
  SVCHUB --> CP[CP2102N] --> DBGU[CM5 debug UART ttyAMA10]
  CM5 -- UART1 GPIO0/1 ttyAMA1 --> BUF1[Ioff buffer] --> EC
  CM5 -- UART0 + MODE/DE --> TX1[TXU0304] --> ISO1[ISOW7741 #2] --> XCVR[LTC2870 RS-485/232]
  CM5 -- SPI0 CE0 --> MCP[MCP2515] --> TX2[TXU0304] --> ISO2[ISOW7741 #1] --> TCAN[TCAN1044V CAN]
  CM5 -- SPI0 CE1 --> TPM[SLB9672 TPM FULL]
  CM5 -- I2C1 --> RTC[CM5 RTC 0x52 on module] & EE[24C32 board ID] & QW[Qwiic]
  CM5 -- I2S --> AMP[MAX98357A FULL]
  EC --> DI[4x ISO1212 = 8 DI]
  EC --> RLY[TPL7407L + 4 relays]
  EC -- SPI1 --> ADC[ADS8688 AI]
  EC -- I2C --> DAC[MCP4728 + OPA2192 AO] & OW[DS2484 1-Wire] & INA[INA226 VIN] & TMP[TMP1075] & EXP[2x TCA9534]
```

---

## 5. Bill of materials

### 5.1 Parts (verify every MPN — section A.3 and phase 2)
Columns: designator prefix, function, MPN (primary), alternate, package, qty, variant, key requirement. **Passives (R, C, ferrites, small-signal FETs 2N7002) are derived at capture** from the datasheet equations and listed in the generated BOM; every IC, crystal, inductor, connector, switch and protection part is listed here (ISS-049).

| Ref | Function | Primary MPN | Alternate | Package | Qty | Var | Key requirement |
|---|---|---|---|---|---|---|---|
| U_CM5 | Compute module (consigned or CM-sourced) | Raspberry Pi CM5108032 (8 GB / 32 GB eMMC / wireless) | any CM5 eMMC + wireless SKU | module | 1 | ALL | Not Lite |
| J1, J2 | CM5 sockets | Hirose DF40C-100DS-0.4V(51) (1.5 mm stack) | none — taller stacks break the 6.5 mm height budget (ISS-039) | SMD | 2 | ALL | From reference; confirm intermating with the CM5's module-side connector with both manufacturers ⚠ |
| U_EC | Embedded controller + field I/O MCU | Raspberry Pi RP2040 | — | QFN-56 | 1 | ALL | |
| U_ECF | EC QSPI flash | Winbond W25Q32JVSSIQ | W25Q16JVSSIQ | SOIC-8 208 mil | 1 | ALL | Acadia-Edge D18 |
| Y_EC | 12 MHz crystal | Abracon ABM8-272-T3 | — | 3.2×2.5 | 1 | ALL | 15 pF load per RP2040 HW design guide |
| U_WDT | External watchdog | TI TPS3431SDRBR ⚠ | TI TPS3431-Q1 equivalent | SON-8 | 1 | ALL | Timeout ≈ 1.6 s (CWD per DS), WDI from RP2040 GPIO29, WDO open-drain → EC_RUN; disable input to `J_WDDIS` |
| U_IN1, U_IN2 | Ideal-diode controller (24 V input, PoE OR) | TI LM74700QDBVRQ1 | TI LM74701QDRRRQ1 ⚠ | SOT-23-6 | 2 | ALL / FULL | |
| Q_IN1, Q_IN2 | Reverse-block N-MOSFET | TI CSD18543Q3A (60 V) ⚠ | Nexperia PSMN9R8-60YS ⚠ | SON 3×3 / LFPAK56 | 2 | ALL / FULL | V_DS ≥ 60 V, R_DS(on) ≤ 12 mΩ |
| U_EFU | eFuse: OVP, ILIM, inrush | TI TPS16630RGER ⚠ (one orderable MPN, auto-retry variant per DS) | none pre-approved; A.3 rule (integrated FET, ≥ 60 V, ≥ 6 A, OVP) (ISS-040) | VQFN-24 | 1 | ALL | OVP 33 V, ILIM 6.0 A, dV/dt soft start |
| D_TVS1 | Input TVS | Littelfuse SMDJ33CA (3 kW) | Vishay 3.0SMCJ33CA | SMC | 1 | ALL | Bidirectional, VRWM 33 V, V_C ≤ 53.3 V at I_PP (§6.4 study) |
| L_CMC | Input common-mode choke | Würth WE-CMB series part rated ≥ 8 A ⚠ (select per A.3) | TDK ACM series ≥ 8 A ⚠ | SMD | 1 | ALL | I_R ≥ 8 A, Z_CM ≥ 500 Ω at 1 MHz, ≥ 40 V |
| U_5V | +5V_SYS buck, 5.1 V / 10 A | TI LM61495RPHR ⚠ | — | QFN | 1 | ALL | V_IN max ≥ 36 V |
| L_5V | +5V_SYS inductor | per LM61495 DS calculation (≈ 2.2–3.3 µH, I_sat ≥ 14 A) | Coilcraft XAL1060 ⚠ | 10×10 | 1 | ALL | Compute from DS equations |
| U_5VUSB | +5V_USB buck, 5.1 V / 6 A | TI LM61460AASQRJRRQ1 ⚠ | TI LMQ61460 ⚠ | QFN | 1 | ALL | EN = fail-on divider AND NOT `POE_PRESENT` (§6.1) |
| L_5VUSB | +5V_USB inductor | per LM61460 DS (≈ 3.3 µH, I_sat ≥ 9 A) | Coilcraft XAL7070 ⚠ | 7×7 | 1 | ALL | |
| U_AON | Always-on 3.3 V buck | TI LMR36006FSC3RNXR (fixed 3.3 V) ⚠ | TI LMR38010FDDAR ⚠ | per DS | 1 | ALL | V_IN max ≥ 60 V, 600 mA |
| U_M2PWR | M.2 3.3 V buck | Diodes AP3441SHE-7B (reference) + Bourns SRP5030CC-2R2M | — | per ref | 1 | ALL | Reference circuit, enabled by CM5 PCIE_PWR_EN |
| U_33SYS | System 3.3 V buck | Diodes AP3441SHE-7B + SRP5030CC-2R2M | — | per ref | 1 | ALL | EN = PG of 5 V rail |
| U_FLD | +5V_FIELD load switch | TI TPS22918DBVR | TPS22965 | SOT-23-6 | 1 | ALL | EN from CM5 GPIO17 PWR_EN (default off) |
| U_FANSW | Fan 5 V switch | TI TPS22918DBVR | — | SOT-23-6 | 1 | ALL | IN = +5V_USB, EN = +3V3_CM5 (D19) |
| U_FANBUF | Fan PWM open-drain buffer | TI SN74LVC1G07DCKR | — | SC-70 | 1 | ALL | VCC = +3V3_CM5, output 5 V tolerant |
| U_15V | +15 V boost for analog out | TI TPS61040DBVR | — | SOT-23-5 | 1 | ALL | EN = PWR_EN, ≥ 40 mA at 15 V |
| L_15V, D_15V | Boost inductor + Schottky | Würth 744031100 (10 µH) ⚠ ; Onsemi MBR0540T1G | per TPS61040 DS | SMD | 1+1 | ALL | Per TPS61040 DS equations |
| U_VMON | Input power monitor | TI INA226AIDGSR | INA219 | VSSOP-10 | 1 | ALL | I²C 0x40 on EC bus; shunt 5 mΩ 1 % 2 W, between eFuse output and VIN_SYS bulk |
| U_TEMP | Board temperature | TI TMP1075DGKR | — | VSSOP-8 | 1 | ALL | I²C 0x48 on EC bus |
| U_EXP1, U_EXP2 | I²C GPIO expanders (EC bus) | TI TCA9534PWR | NXP PCA9534PW | TSSOP-16 | 2 | ALL | 0x20, 0x21 |
| U_HUB | USB 2.0 4-port hub (host side) | Microchip USB2514B-I/M2 | USB2514BI-AEZG ⚠ | QFN-36 | 1 | ALL | |
| Y_HUB | Hub crystal 24 MHz | Abracon ABM8-24.000MHZ-B2-T ⚠ | — | 3.2×2.5 | 1 | ALL | Load per USB2514B DS |
| U_SVCHUB | USB 2.0 2-port hub (service port, bus-powered) | Microchip USB2422T/MJ ⚠ | USB2512B | QFN-24 | 1 | ALL | + its own 3.3 V LDO (TI TLV75533PDBVR) from service VBUS |
| Y_SVCHUB | Service hub crystal 24 MHz | Abracon ABM8-24.000MHZ-B2-T ⚠ | — | 3.2×2.5 | 1 | ALL | Load per USB2422 DS |
| U_USBSW | USB 2.0 2:1 switch (CM5 OTG: hub ↔ service) | TI TS3USB221ARSER | — | UQFN-10 | 1 | ALL | Powered from +3V3_CM5 |
| U_SELG | Service-select logic | TI SN74LVC1G00DCKR | — | SC-70 | 1 | ALL | SEL = NAND(nRPIBOOT, nSVC_FORCE), +3V3_CM5 |
| U_UART | USB-UART bridge (console) | Silicon Labs CP2102N-A02-GQFN24 | CP2102N-A02-GQFN28 | QFN-24 | 1 | ALL | Bus-powered from service VBUS |
| U_DBGBUF | Ioff buffer CM5 console ↔ CP2102N | TI SN74LVC2G125DCUR | — | VSSOP-8 | 1 | ALL | Powered from +3V3_CM5 |
| U_PICOBUF | Ioff buffer RP2040 TX → CM5 GPIO1 | TI SN74LVC1G125DCKR | — | SC-70 | 1 | ALL | Powered from +3V3_CM5; OE tied enabled |
| U_SWDSW | Ioff bus switch CM5 GPIO4/16 ↔ RP2040 SWD | TI SN74CB3T3306DCUR ⚠ | — | VSSOP-8 | 1 | ALL | VCC = +3V3_CM5; isolates both lines when the CM5 is off |
| U_XL1, U_XL2 | 3 fwd + 1 rev translators between 3.3 V logic and the ISOW7741 side 1 (5 V) | TI TXU0304QPWRQ1 ⚠ (3 A→B, 1 B→A) | — | TSSOP-14 | 2 | ALL | VCCA = +3V3_CM5, VCCB = +5V_SYS, Ioff both sides (D15) |
| U_EE | Board-ID EEPROM | Microchip AT24C32E-SSHM-T | ST M24C32-RMN6TP | SOIC-8 | 1 | ALL | I²C 0x50, VCC = +3V3_CM5, WP = CM5 GPIO6, HAT EEPROM format |
| BT1 | RTC backup cell holder | Keystone 3034 (CR2032) | MPD BU2032SM-HD-G ⚠ | THT, bottom | 1 | ALL | CM5 VBAT only; height ≤ 6.5 mm |
| U_CAN | CAN controller (classic) | Microchip MCP2515T-I/ML | MCP2515-I/ST | QFN-20 | 1 | ALL | VDD = +3V3_CM5, + 16 MHz crystal (overlay `oscillator=16000000`) |
| Y_CAN | 16 MHz crystal | Abracon ABM8-16.000MHZ-B2-T ⚠ | — | 3.2×2.5 | 1 | ALL | Load per MCP2515 DS |
| U_ISO1, U_ISO2 | Isolator with integrated DC/DC, 3 fwd + 1 rev | TI ISOW7741DFMR ⚠ | Analog Devices ADuM5401 (different pinout, own footprint) ⚠ | **SOIC-20 wide (DFM0020), 12.83 × 7.5 mm, 1.27 mm** (ISS-041) | 2 | ALL | 5 V → 5 V, 110 mA; ferrites VISOOUT↔VISOIN and GND2↔GISOIN per DS |
| FB_ISO | Isolator output ferrites | Murata BLM18KG601SN1D ⚠ | per ISOW774x DS | 0603 | 4 | ALL | 2 per isolator |
| U_CANX | CAN transceiver (isolated side) | TI TCAN1044VDRBRQ1 ⚠ | NXP TJA1044GT/3 | SON-8 / SO-8 | 1 | ALL | STB pin (active high = standby), V_IO = 5 V iso |
| U_SERX | Multiprotocol RS-232/RS-485 transceiver (isolated side) | Analog Devices LTC2870IFE#PBF ⚠ | MaxLinear SP339EER1-L (PDN 2026, last-time-buy, needs the MODE1:MODE0 inverter variant sheet) | TSSOP-28 | 1 | ALL | Single RS-232/RS-485 select pin, integrated switchable 120 Ω, fail-safe, charge-pump caps per DS |
| U_SERINV | (SP339E variant only) MODE inverter | TI SN74LVC1G04DCKR | — | SC-70 | 1 | DNP | MODE0 = SER_MODE, MODE1 = NOT SER_MODE |
| D_SER, D_CAN | Line TVS | Nexperia PESD15VS2UT (±15 V) ⚠ / NXP PESD2CAN ⚠ | Semtech SM712 (RS-485 only) | SOT-23 | 1+1 | ALL | Must withstand RS-232 ±15 V on the shared lines |
| C_SHx | Shield-to-FE RC | 1 nF 2 kV X7R 1206 + 1 MΩ 1206 ≥ 200 V | — | 1206 | 2+2 | ALL | One pair per shield pin (D17) |
| U_DI1–U_DI4 | Dual isolated 24 V digital input | TI ISO1212DBQR | — | SSOP-16 | 4 | ALL | IEC 61131-2 Type 1/3 |
| U_DILED | DI LED driver (logic side) | TI SN74LVC244APWR | — | TSSOP-20 | 1 | ALL | Buffers ISO1212 OUT → LED_DI1–8 (logic side, +3V3_AON) |
| U_RLYD | Relay driver | TI TPL7407LPWR | ULN2003A | TSSOP-16 | 1 | ALL | Internal flyback diodes |
| K1–K4 | Relays, 5 V coil | Omron G6D-1A-ASI DC5 ⚠ | Panasonic APAN3105 ⚠ | THT slim | 4 | ALL | Contact rating used: 3 A @ 30 V DC / 24 V AC |
| U_ADC | 8-ch 16-bit ADC (AI) | TI ADS8688IDBT | ADS8684 (4-ch) | TSSOP-38 | 1 | ALL | Unipolar ranges 0–10.24 V and 0–5.12 V |
| Q_AIx | 4–20 mA shunt switch (×4) | Diodes DMN2041L-7 ⚠ | — | SOT-23 | 4 | ALL | R_DS(on) ≤ 50 mΩ, from TCA9534 #1 |
| R_SHx | 4–20 mA shunt (×4) | 249 Ω 0.1 % 25 ppm 0.25 W | — | 1206 | 4 | ALL | |
| U_DAC | 4-ch 12-bit DAC | Microchip MCP4728-E/UN | — | MSOP-10 | 1 | ALL | I²C 0x60, internal 2.048 V reference, gain ×1 (D16) |
| U_AOAMP | AO output amplifier | TI OPA2192IDR | OPA2171AIDR | SOIC-8 | 1 | ALL | 36 V, RRIO, gain ≈ 4.94 (40.2 k / 10.2 k 0.1 %) |
| U_OW | 1-Wire master | Analog Devices DS2484R+T | DS2482-100 | SOT-23-6 | 1 | ALL | I²C 0x18 |
| U_TPM | TPM 2.0 (SPI) | Infineon SLB9672VU20FW1610XTMA1 ⚠ | SLB9670VQ20FW785XTMA1 | VQFN-32 | 1 | FULL | SPI0 CE1, VDD = +3V3_CM5, reset via EC FET, PIRQ to TP (polling driver) |
| U_AMP | I²S mono amp | Analog Devices MAX98357AETE+T | — | TQFN-16 | 1 | FULL | VDD = +5V_USB |
| MK1 | I²S MEMS mic | TDK InvenSense ICS-43434 (EOL ⚠, ISS-061) | Knowles SPH0645LM4H-1 ⚠ (I²S, own footprint as alternate land pattern) | LGA | 1 | FULL (DNP default) | VDD = +3V3_CM5; `I2S_DIN` 100 kΩ pull-down when DNP |
| U_ZB | 802.15.4 radio module (USB, U.FL) | Raytac MDBT50Q-U1MV2 (nRF52840, u.FL) ⚠ | Nordic nRF52840 module with U.FL, pre-certified | module | 1 | ALL | FCC/CE pre-certified |
| J_ZBSWD | Radio SWD | Tag-Connect TC2030-IDC-NL footprint | — | footprint | 1 | ALL | |
| J_LTE | M.2 B-key 3042 socket | TE 2199230-4 ⚠ | per reference library | SMD | 1 | ALL | + standoff at YAML `standoffs.m2_bkey` |
| U_LTE | LTE Cat 4 M.2 module | Quectel EM05-G ⚠ | Quectel EM060K-GL (Cat 6) ⚠ | M.2 3042 | 1 | FULL | Pre-certified, USB 2.0 |
| J_SIM | Nano-SIM push-push holder | Molex 1040310811 ⚠ | Amphenol C707 10M006 512 2 ⚠ | SMD | 1 | ALL | + TPD4E1U06 ESD; card travel from the drawing → YAML `card_travel` |
| PoE | PoE PD module, IEEE 802.3at, 12 V out isolated, ≥ 25 W | Silvertel Ag5300 ⚠ | any 802.3at PD module 12 V ≥ 25 W, pre-certified | THT module | 1 | FULL | + 2 bridge rectifiers on magjack centre taps |
| D_POEBR1, D_POEBR2 | PoE bridge rectifiers | Diodes HD06-T ⚠ (or per module app note) | — | MiniDIP | 2 | FULL | ≥ 100 V, ≥ 1 A |
| J_ETH | GbE magjack | TRJG0926HENL (reference) | — | THT | 1 | ALL | Centre taps brought out (PoE) |
| J_USB3 | Stacked dual USB-A 3.0 | reference part (CM5 IO Board J12) | Würth 692122030100 ×2 (single) ⚠ | THT | 1 | ALL | |
| U_USBP1, U_USBP2 | USB-A VBUS switches | TI TPS2065CDBVR (1 A) | AP22653W6-7 | SOT-23-5 | 2 | ALL | IN = +5V_USB |
| J_HDMI0/1 | HDMI type A | reference parts | — | SMD/THT | 2 | ALL | Reference HDMI circuit incl. ESD and 5 V switch (from +5V_USB) |
| J_M2 | M.2 M-key socket | MTCONN MTSSD03-67MSW337 (reference) | — | SMD | 1 | ALL | + 3 standoffs at YAML `standoffs.m2_mkey` |
| C_PCIERX | PCIe RX AC-coupling caps | 220 nF X7R 0201/0402 | — | 0402 | 2 | ALL | On PCIe_RX± near `J_M2` (CM5 has TX caps on module; ISS-036) |
| J_CAM, J_DSI | 22-pin 0.5 mm FPC | Hirose FH12-22S-0.5SH(55) | — | SMD | 2 | ALL | Pi 5 pinout |
| J_SVC | USB-C receptacle (USB 2.0) | GCT USB4105-GF-A | — | SMD/THT | 1 | ALL | 5.1 kΩ Rd on CC1/CC2 |
| J_PWR | 3-pos 5.08 mm **right-angle** header | Phoenix Contact MSTBA 2,5/3-G-5,08 (1757255) | Würth 691322310003 ⚠ | THT | 1 | ALL | Plug MSTB 2,5/3-ST-5,08 shipped. MSTBA = angled (verified, RS/Phoenix); do **not** use MSTBVA (vertical) (ISS-038) |
| J_SER, J_CAN | 4-pos 3.5 mm right-angle headers | Phoenix Contact MC 1,5/4-G-3,5 ⚠ | Würth 691321100004 ⚠ | THT | 2 | ALL | Plug FK-MC 0,5/4-ST-3,5. MC = angled; MCV = vertical, not used |
| J_DI | 10-pos 3.5 mm right-angle header | Phoenix Contact MC 1,5/10-G-3,5 ⚠ | — | THT | 1 | ALL | |
| J_RLY | 8-pos 3.81 mm right-angle header | Phoenix Contact MC 1,5/8-G-3,81 ⚠ | — | THT | 1 | ALL | |
| J_ANA | 12-pos 3.5 mm right-angle header | Phoenix Contact MC 1,5/12-G-3,5 ⚠ | — | THT | 1 | ALL | |
| SW_TSER, SW_TCAN | 2-pos side-actuated DIP (one per isolated domain) | C&K TDA02H0SK1 ⚠ | Würth 418121270802 ⚠ | SMD | 2 | ALL | Each switch wholly inside its own domain |
| SW_CFG | 2-pos DIP (internal): 1 = force USB service mode, 2 = CM5 `EEPROM_nWP` | C&K TDA02H0SB1 ⚠ | — | SMD | 1 | ALL | Pole 2 ON = write-protected (production default) |
| SW_PWR, SW_SVC | Right-angle tactile | C&K PTS645VL58-2 LFS ⚠ | — | THT | 2 | ALL | |
| J_WDDIS | Watchdog-disable jumper | 2-pin 2.54 mm header + shunt (shunt not fitted in production) | — | THT | 1 | ALL | |
| J_FAN | Fan header | JST BM04B-SRSS-TB | — | SMD | 1 | ALL (fan DNP) | |
| J_SPK | Speaker header | JST S2B-PH-SM4-TB | — | SMD | 1 | FULL | |
| J_DPWR | Display 5 V header | 2-pin 2.54 mm | — | THT | 1 | ALL | Touch Display 2 power lead, +5V_USB via 1 A PTC |
| J_XUSB | Internal USB 2.0 header | JST SM04B-GHS-TB | — | SMD | 1 | ALL | Hub port 4 |
| J_QWIIC | Qwiic/STEMMA QT | JST SM04B-SRSS-TB | — | SMD | 1 | ALL | I²C1, +3V3_CM5 via 100 mA PTC |
| J_EXP | Internal expansion 2×8 | 2.54 mm box header | — | THT | 1 | ALL | |
| J_SWD | RP2040 SWD | Tag-Connect TC2050-IDC-NL footprint | — | footprint | 1 | ALL | (ISS-032: split from the console) |
| J_CON | CM5 console | JST BM03B-SRSS-TB | — | SMD | 1 | ALL | Raspberry Pi debug-connector pinout |
| LED_* | Indicator LEDs, 19 in total | green 0603 Würth 150060GS75000 ×11; yellow 0603 Würth 150060YS75000 ×7; RGB common-anode PLCC4 Würth 150141M173100 ×1 ⚠ | — | 0603 / PLCC4 | 19 | ALL | Under light pipes (YAML) (ISS-021/022) |
| D_SS1, D_SS2 | USB 3 SuperSpeed ESD (one per USB-A port) | TI TPD4EUSB30DQAR (reference) | — | USON-10 | 2 | ALL | |
| D_U2A1, D_U2A2 | USB-A USB 2.0 pair ESD | TI TPD2EUSB30DRTR (reference) | — | SOT-3 | 2 | ALL | |
| D_HDMI0, D_HDMI1 | HDMI ESD | the CM5 IO Board reference part (record MPN from the stripped sheet) ⚠ | — | per ref | 2 | ALL | |
| D_SVC | USB-C service ESD (D±, CC, VBUS) | TI TPD4E05U06DQAR | — | USON-10 | 1 | ALL | |
| D_SIM | SIM ESD | TI TPD4E1U06DBVR | — | SOT-23-6 | 1 | ALL | |
| D_XUSB | Internal USB header ESD | TI TPD2EUSB30DRTR | — | SOT-3 | 1 | ALL | |
| D_SL1–D_SL6 | Single-line ESD: SW_PWR, SW_SVC, OW_DQ, OW_3V3, J_CON TX/RX | TI TPD1E10B06DPYR | — | 0402 | 6 | ALL | |

### 5.2 Required symbol fields
`Reference`, `Value`, `Footprint`, `Datasheet` (URL), `MPN`, `Manufacturer`, `Alt MPN`, `Description`, `Variant` (`ALL`/`STD`/`FULL`), `DNP`, `LCSC` (if the CM uses LCSC), `Rating` (voltage/power/tolerance for passives).

---

## 6. Power design

### 6.1 Rails
| Net | Source | Voltage | Max current | Enable / sequencing | Loads |
|---|---|---|---|---|---|
| `VIN_RAW` | J_PWR after TVS and CMC | 12–30 V | 6 A | — | Ideal diode 1 |
| `VIN_POE` | PoE module 12 V (FULL) | 12 V | 2.1 A | module | Ideal diode 2 |
| `VIN_SYS` | eFuse output → INA226 shunt (in series, after the eFuse) → bulk | 12–33 V (OVP 33 V) | 6 A (ILIM) | always | 5 V bucks ×2, AON buck |
| `+5V_SYS` | LM61495 | 5.10 V ±2 % | 10 A | **Fail-on**: EN pulled up (to VIN via divider per DS UVLO calc, UVLO rising ≈ 10.5 V); EC can pull EN low through `EC_5V_OFF` N-FET | CM5 VIN (all pins), AP3441 ×2, +5V_FIELD switch, ISOW7741 ×2 VDD, TXU0304 VCCB |
| `+5V_USB` | LM61460 | 5.10 V ±2 % | 6 A | EN = same fail-on divider, pulled low by an N-FET when `POE_PRESENT` is high **or** `EC_5V_OFF` is high (hardware load-shed, D14) | USB-A VBUS switches ×2, HDMI 5 V ×2, J_DPWR, fan switch, MAX98357A, J_XUSB |
| `+3V3_AON` | LMR36006 | 3.30 V ±2 % | 0.6 A | always (from VIN_SYS) | RP2040, flash, crystal, TPS3431, EC I²C devices (INA226, TMP1075, TCA9534 ×2, MCP4728, DS2484), ISO1212 logic side, SN74LVC244A, status RGB LED, 1-Wire supply (via 100 mA PTC) |
| `+3V3_SYS` | AP3441 #2 | 3.30 V ±3 % | 3 A | EN = `PG_5V` | USB2514B, LTE M.2 (with 470 µF bulk), ZB module, ADS8688 DVDD, logic not connected to CM5 pins |
| `+3V3_M2` | AP3441 #1 (reference circuit) | 3.30 V | 3 A | EN = CM5 `PCIE_PWR_EN` | M.2 M-key |
| `+3V3_CM5` | CM5 3.3 V output pins 84/86 | 3.3 V | ≤ 150 mA used ⚠ | CM5 | `GPIO_VREF` (pin 78), I²C1 1k8 pull-ups, AT24C32E, MCP2515, TPM (FULL), ICS-43434 (FULL), TS3USB221A, SN74LVC1G00, SN74LVC2G125, SN74LVC1G125, SN74CB3T3306, SN74LVC1G07, TXU0304 VCCA ×2, J_QWIIC (100 mA PTC), J_EXP pin 1 (50 mA PTC), fan-switch EN, `CM5_RUN_PG` sense |
| `+5V_FIELD` | TPS22918 from +5V_SYS | 5.0 V | 0.5 A | EN = CM5 GPIO17 `PWR_EN` (contract: default low) | Relay coils via TPL7407L COM, TPS61040 input |
| `+5V_FAN` | TPS22918 from +5V_USB | 5.0 V | 0.5 A | EN = `+3V3_CM5` | J_FAN pin 2 |
| `+15V_AO` | TPS61040 | 15.0 V | 40 mA | EN = `PWR_EN` | OPA2192 supply |
| `+5V_ISO_SER` / `GND_ISO_SER` | ISOW7741 #2 isolated output (5 V → 5 V mode) | 5.0 V | 110 mA (DS Table 9-2) | with +5V_SYS | LTC2870, SW_TSER pull-ups |
| `+5V_ISO_CAN` / `GND_ISO_CAN` | ISOW7741 #1 isolated output (5 V → 5 V mode) | 5.0 V | 110 mA | with +5V_SYS | TCAN1044V VCC + VIO |
| `AVDD_5V` | +5V_SYS via ferrite (600 Ω @ 100 MHz) + 10 µF + 100 nF | 5.0 V | 20 mA | with +5V_SYS | ADS8688 AVDD |
| `VBAT_RTC` | BT1 | 3.0 V | µA | always | CM5 VBAT (pin 76) only |

Compute every feedback divider, soft-start capacitor, UVLO divider, ILIM resistor, OVP divider, inductor and capacitor value from the datasheet equations; record each in `docs/value-provenance.md`; `tools/check_power.py` re-computes them from the netlist.

### 6.2 Power budget (design to "Max")
| Load | Rail | Typ W | Max W | Dissipated inside the box |
|---|---|---:|---:|---|
| CM5 | +5V_SYS | 5.0 | 12.0 | yes |
| NVMe (via AP3441, 90 %) | +5V_SYS | 2.2 | 9.2 | yes |
| LTE + other +3V3_SYS loads (via AP3441, 90 %) | +5V_SYS | 1.3 | 9.0 (LTE 2 A pulses; 2.8 average) | yes |
| Relays ×4 + AO | +5V_SYS via +5V_FIELD | 0.3 | 1.5 | yes |
| ISOW7741 ×2 (≈ 50 % efficient at 110 mA) | +5V_SYS | 0.4 | 2.2 | yes |
| **+5V_SYS subtotal** | | **9.2** | **33.9 → 6.6 A of 10 A (66 %)** | |
| USB-A ×2 (0.9 A each) | +5V_USB | 0 | 9.2 | no (in the device) |
| HDMI 5 V ×2, display header, fan, audio | +5V_USB | 0 | 7.0 | mostly no |
| **+5V_USB subtotal** | | **0** | **16.2 → 3.2 A of 6 A (53 %)** | |
| EC + EC I²C devices + DI logic | +3V3_AON | 0.2 | 0.5 | yes |
| Conversion losses of the two 5 V bucks + AON (~90 %) | — | 1.0 | 5.6 | yes |
| **Total input** | VIN | **~10.4** | **~56.2** | **≈ 33 W worst case inside the box** |

Input current at 12 V and full simultaneous load: 56.2 W / 12 V ≈ 4.7 A, inside the 6.0 A eFuse limit. Required supply: **24 V DC, ≥ 60 W, Class 2** (state on the label and in the manual). On PoE (25.5 W at the PD, FULL), `POE_PRESENT` switches `+5V_USB` off in hardware, leaving ≤ 33.9 W of +5V_SYS loads: software must also keep NVMe and LTE under 18 W combined on PoE (EC reports `POWER_SOURCE=POE`), and the PoE module's own UVLO/hiccup behaviour is recorded in `docs/compliance.md` (ISS-054).

### 6.3 Sequencing and back-power rules
```
VIN applied ─► eFuse soft-start (dV/dt ≈ 1 V/ms) ─► VIN_SYS
            ─► +3V3_AON up ─► RP2040 boots (EC), TPS3431 starts (EC must kick within 1.6 s)
            ─► +5V_SYS and +5V_USB up (fail-on; EC may hold them off by asserting EC_5V_OFF within 1 ms of boot)
            ─► PG_5V ─► +3V3_SYS (AP3441 #2 EN) ─► CM5 boots (GLOBAL_EN released unless EC_CM5_OFF asserted)
            ─► +3V3_CM5 up ─► GPIO bank, I²C1/SPI0 slaves, Ioff buffers, fan switch enabled
            ─► CM5 asserts PCIE_PWR_EN ─► +3V3_M2
            ─► Linux sets GPIO17 PWR_EN ─► +5V_FIELD, +15V_AO (relays and AO stay safe-off until software is ready)
Power-off: EC pulses PWR_BUT ─► Linux halts ─► CM5 3V3 drops (CM5_RUN_PG low; fan stops) ─► EC asserts EC_5V_OFF
```
Rule: **no voltage on any CM5 pin while `+3V3_CM5` is off** (CM5 DS §4.2.1, §3.1). Every net into a CM5 pin is in this table; `tools/verify_netlist.py` checks that each driver's supply is the one listed (ISS-008):

| CM5 pin(s) | Driven by | Driver supply / isolation |
|---|---|---|
| GPIO1 (Pico RX) | RP2040 TX (always on) | SN74LVC1G125 powered from +3V3_CM5 (Ioff) |
| GPIO4, GPIO16 (SWD) | RP2040 SWD pull-ups | SN74CB3T3306 bus switch powered from +3V3_CM5 (open when off) |
| GPIO2/3 (I²C1) | pull-ups, AT24C32E, J_QWIIC | all on +3V3_CM5 |
| GPIO9 (SPI0 MISO) | MCP2515, TPM, J_EXP | MCP2515/TPM on +3V3_CM5; J_EXP 3V3 pin is +3V3_CM5 |
| GPIO13 (FAN_TACH) | fan open-collector tach | pull-up to +3V3_CM5 only |
| GPIO15 (SER_RXD) | ISOW7741 #2 reverse channel | TXU0304 B→A channel, VCCA = +3V3_CM5 (Ioff) |
| GPIO20 (I2S_DIN) | ICS-43434 (FULL) | mic on +3V3_CM5; 100 kΩ pull-down when DNP |
| GPIO25 (CAN_INT) | MCP2515 INT | pull-up to +3V3_CM5 |
| CM5 debug UART RX | CP2102N (service VBUS) | SN74LVC2G125 on +3V3_CM5 (Ioff) |
| GLOBAL_EN, PWR_BUT, nRPIBOOT, EEPROM_nWP | EC FETs / SW_CFG / SW_SVC | open-drain to GND only, no pull-up to another rail |
| USB2 D± | USB2514B (+3V3_SYS) through TS3USB221A | TS3USB221A on +3V3_CM5 (switch off = high-Z) |

The RP2040 firmware keeps every line to `+3V3_SYS`-powered parts at input/high-Z until `PG_5V` is high (Acadia-Edge docs/05 §1). Put 33 Ω series resistors on RP2040→ADS8688 SPI lines.

### 6.4 Protection checklist (all must be on the schematic)
- [ ] Bidirectional TVS SMDJ33CA at J_PWR; reverse polarity blocked by LM74700 + FET; eFuse OVP 33 V, ILIM 6 A, fault output to EC (`EFUSE_FLT_N` → TCA9534 #2 P6)
- [ ] **Coordinated surge study** in `docs/compliance.md` (ISS-055): IEC 61000-4-5 ±1 kV line-to-earth (42 Ω) and ±0.5 kV line-to-line (2 Ω) at J_PWR → TVS peak current and V_C (SMDJ33CA ≤ 53.3 V at I_PP) ≤ the abs-max of every part upstream of the eFuse output (LM74700 65 V, Q_IN 60 V, TPS16630 abs max per DS ⚠); eFuse OVP response time vs the 8/20 µs and 1.2/50 µs waveforms; nothing downstream (LM61495/LM61460 36 V, LMR36006 60 V) sees more than OVP + overshoot. If any margin is < 10 %, change the TVS (lower V_C) and re-run
- [ ] Common-mode choke L_CMC + 2.2 nF 2 kV from V− to FE (chassis) at J_PWR; FE pin bonded to the enclosure via H1
- [ ] Bulk: ≥ 100 µF (polymer, 50 V) on VIN_SYS after the eFuse; ≤ 10 µF before the eFuse
- [ ] ≥ 220 µF total on +5V_SYS near the CM5 connectors (reference values), ≥ 220 µF on +5V_USB at the USB-A switches, 470 µF on the LTE 3.3 V pin group
- [ ] Every rail has a test point and its PG (where available) goes to the EC or a TP
- [ ] **GND ↔ FE bonding:** H1 and H2 are plated holes on net `FE`; each connects to board GND through 1 MΩ (1206, ≥ 200 V) ∥ 10 nF 2 kV X7R (1206 HV) placed within 5 mm of the hole. J_PWR pin 3 (FE) routes as a ≥ 1.5 mm trace / pour to H1. Connector shells (RJ45, USB, HDMI) go to GND through their normal pins and to FE through the same 1 MΩ ∥ 10 nF network at the bottom-edge pour
- [ ] **Shields (D17):** `SER_SHLD` and `CAN_SHLD` each go to `FE` through 1 nF 2 kV ∥ 1 MΩ placed at the terminal; the FE side of both networks is an `FE_TOP` trace (≥ 1.0 mm, L6) that leaves the isolated zones through the 3.0 mm gap between the SER and CAN domains and runs to H1. The isolated grounds `GND_ISO_SER`, `GND_ISO_CAN`, `COMA`, `COMB` have no connection to FE or GND. The 1 nF 2 kV caps are the only parts bridging a domain boundary besides the isolators, and keep 3.0 mm creepage pad-to-pad

---

## 7. Signal allocation

### 7.1 CM5 GPIO (RP1) — contract pins marked **C**, new pins marked **N** (go into `docs/contract-change-proposal.md`)
| GPIO | Net | Dir | C/N | Connects to | Notes |
|---|---|---|---|---|---|
| 0 | `PICO_UART_TX` | O | C (device name changed, D4) | RP2040 GPIO1 (UART0 RX) via 1 kΩ | UART1, `/dev/ttyAMA1`, 115200, `dtoverlay=uart1-pi5` ⚠, `force_eeprom_read=0` |
| 1 | `PICO_UART_RX` | I | C | ← SN74LVC1G125 (+3V3_CM5) ← RP2040 GPIO0 (UART0 TX) via 1 kΩ | Ioff isolation (§6.3) |
| 2 | `I2C1_SDA` | I/O | C | CM5 on-module RTC (0x52), AT24C32E (0x50), J_QWIIC, J_EXP | 1.8 kΩ pull-up to +3V3_CM5 (contract: external 1k8) |
| 3 | `I2C1_SCL` | O | C | same | 1.8 kΩ pull-up |
| 4 | `PICO_SWDIO` | I/O | N | SN74CB3T3306 → RP2040 SWDIO via 100 Ω | OpenOCD `linuxgpiod` |
| 5 | `LED_STATUS` | O | C | LED_STAT via N-FET (2N7002) | active high |
| 6 | `EEPROM_WP` | strap | C (reserved) | AT24C32E WP + 10 kΩ pull-up to +3V3_CM5 | Carrier board-ID EEPROM write-protected by default; only the production-test script drives it low. Not the CM5 boot EEPROM (that is `EEPROM_nWP`, D13) |
| 7 | `SPI0_CE1` | O | C (reserved CE1; TPM is a new consumer → proposal entry, ISS-052) | TPM CS (FULL) **or** J_EXP pin 8 via `R_EXPCS` (STD only) | Never both fitted (ISS-051); `check_pin_map.py` sees the unchanged CE1 function |
| 8 | `SPI0_CE0` | O | C | MCP2515 CS | 1 MHz mode 0 (contract) |
| 9 | `SPI0_MISO` | I | C | MCP2515, TPM, J_EXP | |
| 10 | `SPI0_MOSI` | O | C | same | |
| 11 | `SPI0_SCLK` | O | C | same | |
| 12 | `FAN_PWM` | O | C | SN74LVC1G07 (open-drain) → J_FAN pin 4 | 25 kHz, `cooling_fan` maps; the only PWM driver (D19) |
| 13 | `FAN_TACH` | I | C | J_FAN pin 3 via 1 kΩ, 10 kΩ pull-up to +3V3_CM5 | |
| 14 | `SER_TXD` | O | C | TXU0304 #2 A1 → ISOW7741 #2 IN1 → LTC2870 DI (RS-485) / T1IN (RS-232) per DS ⚠ | `/dev/ttyAMA0` |
| 15 | `SER_RXD` | I | C | ← TXU0304 #2 A4 ← ISOW7741 #2 OUT4 (rev) ← LTC2870 RO / R1OUT | |
| 16 | `PICO_SWCLK` | O | N | SN74CB3T3306 → RP2040 SWCLK via 100 Ω | |
| 17 | `PWR_EN` | O | C | TPS22918 EN, TPS61040 EN; 100 kΩ pull-down | default low = field power off |
| 18 | `I2S_BCLK` | O | N | MAX98357A BCLK, ICS-43434 SCK | FULL |
| 19 | `I2S_LRCLK` | O | N | MAX98357A LRCLK, ICS-43434 WS | FULL |
| 20 | `I2S_DIN` | I | N | ICS-43434 SD; 100 kΩ pull-down to GND (always fitted) | no floating input in STD (ISS-016) |
| 21 | `I2S_DOUT` | O | N | MAX98357A DIN | FULL |
| 22 | `PICO_RESET` | O | C | RP2040 RUN via N-FET (open drain), RUN 10 kΩ pull-up to +3V3_AON | active low, default high (released) |
| 23 | `SER_MODE` | O | N | TXU0304 #2 A2 → ISOW7741 #2 IN2 → LTC2870 RS-232/RS-485 select pin ⚠ | One bit selects the mode (table below); 100 kΩ pull-down → RS-485 at reset |
| 24 | `SER_DE` | O | N | TXU0304 #2 A3 → ISOW7741 #2 IN3 → LTC2870 driver enable (RS-485) | RS-485 direction; ignored in RS-232 mode |
| 25 | `CAN_INT` | I | N | MCP2515 INT (open drain), 10 kΩ pull-up to +3V3_CM5 | `mcp2515-can0` overlay default `interrupt=25` |
| 26 | `PICO_BOOTSEL` | O | N | N-FET pulling RP2040 QSPI_SS low (BOOTSEL) | High = boot RP2040 into ROM USB bootloader on next reset |
| 27 | `CAN_STANDBY` | O | C | TXU0304 #1 A3 → ISOW7741 #1 IN3 → TCAN1044V STB | active high = standby (contract), default low |

**Serial mode table (ISS-069)** — copy into sheet 8.10 as a text note:

| `SER_MODE` | LTC2870 (primary) ⚠ | SP339E alternate (MODE1:MODE0 via U_SERINV) | SW_TSER pole 1 (TERM) | SW_TSER pole 2 (SLOW) |
|---|---|---|---|---|
| 0 (reset default) | RS-485 half duplex, DE = `SER_DE` | `10` = RS-485 half duplex | ON = internal 120 Ω across A/B | ON = slew-limited (≤ 250 kbit/s) |
| 1 | RS-232, TXD/RXD on terminals 1/2 | `01` = RS-232 | ignored (termination pin forced off in RS-232 by firmware note) | ON = slew-limited |
| — | — | `00` loopback, `11` RS-485/422 full duplex: not reachable (single bit + inverter) | | |
No external 120 Ω, no external bias resistors, no CMC on the serial lines (internal termination and fail-safe, ISS-006). The transceiver's enable/shutdown pins are strapped to "enabled" with 10 kΩ to `+5V_ISO_SER`; termination-enable and slew pins come from SW_TSER (each with a 100 kΩ pull-down, switch to `+5V_ISO_SER`).

Other CM5 signals (names per CM5 datasheet / reference symbol):
| CM5 signal | Use |
|---|---|
| `VIN` (all pins), `GND` (all pins) | +5V_SYS, GND — wide pours, every pin connected |
| `GPIO_VREF` (pin 78) | **+3V3_CM5** (pins 84/86), 100 nF at the pin, `TP_GPIO_VREF` (ISS-001) |
| `USB_OTG_ID` (pin 101) | **GND** (fixed host role) (ISS-002) |
| `EEPROM_nWP` (pin 20) | SW_CFG pole 2 to GND (ON = write-protected); no external pull-up (internal pull-up on the module) (ISS-003) |
| `GLOBAL_EN` (`PMIC_ENABLE` in the reference symbol) | EC `EC_CM5_OFF` via 2N7002 (high = CM5 held off) |
| `PWR_BUT` | EC `EC_PWR_BUT` via 2N7002 |
| `nRPIBOOT` | SW_SVC to GND **and** EC `EC_RPIBOOT` via 2N7002; also input to U_SELG |
| `CM5 3.3 V output` (pins 84/86) | `+3V3_CM5`; EC senses it as `CM5_RUN_PG` (10 kΩ / 100 kΩ, as Acadia-Edge) |
| `VBAT` (pin 76) | `VBAT_RTC` from BT1 CR2032; CM5 battery charging **disabled** (no `rtc_bbat_vchg`) |
| `PCIe` set, `PCIE_PWR_EN` | Reference M.2 circuit; external 220 nF on **PCIe_RX±** near `J_M2`; TX caps are on the module (ISS-036) |
| `USB3-0`, `USB3-1` | Stacked USB-A lower/upper (reference circuit, ESD) |
| `USB2 OTG` (D±) | TS3USB221A common port (host via `USB_OTG_ID` = GND; rpiboot uses the same pair in device mode during boot, before the OS) |
| `ETH` MDI 0–3, LEDs | Reference magjack circuit; centre taps to PoE rectifiers (FULL) |
| `HDMI0`, `HDMI1` | Reference HDMI circuits (keep everything the reference has: ESD, 5 V switch from +5V_USB, HPD/CEC/DDC) |
| `MIPI0` | J_DSI (reference DISP connector circuit) |
| `MIPI1` | J_CAM (reference CAM connector circuit) |
| `Fan_PWM` / `Fan_Tacho` (dedicated CM5 pins) | **NC** with no-connect flags (D19) |
| `LED_nACT`, `LED_nPWR` | LED_ACT (front pipe); LED_nPWR to TP |
| Dedicated debug UART (CM5 DS §2.8) | U_DBGBUF → CP2102N, and `J_CON` |
| `SD` / `SDIO` pins | NC (eMMC SKU) with no-connect flags |
| BCM2712 JTAG | not on the connectors (module TP48–TP52) — nothing to route |
| Wi-Fi/BT | Module U.FL → 150 mm pigtail → RP-SMA bulkhead (ANT1) |

### 7.2 RP2040 (EC + field I/O)
| GPIO | Net | Dir | Notes |
|---|---|---|---|
| 0 | `PICO_UART_TX_EC` | O | UART0 TX → 1 kΩ → SN74LVC1G125 → CM5 GPIO1 |
| 1 | `PICO_UART_RX_EC` | I | UART0 RX ← 1 kΩ ← CM5 GPIO0 |
| 2–9 | `DI1`…`DI8` | I | ISO1212 OUT pins (logic side on +3V3_AON); same nets feed SN74LVC244A → LED_DI1–8 |
| 10 | `ADC_SCLK` | O | SPI1 SCK, 33 Ω |
| 11 | `ADC_MOSI` | O | SPI1 TX, 33 Ω |
| 12 | `ADC_MISO` | I | SPI1 RX |
| 13 | `ADC_CS_N` | O | SPI1 CSn, 33 Ω, 10 kΩ pull-up to +3V3_SYS (ADS8688 DVDD rail) |
| 14 | `EC_SDA` | I/O | I2C1 SDA, 2.2 kΩ pull-up to +3V3_AON |
| 15 | `EC_SCL` | O | I2C1 SCL, 2.2 kΩ pull-up to +3V3_AON |
| 16–19 | `RLY1_DRV`…`RLY4_DRV` | O | TPL7407L inputs; 100 kΩ pull-downs (relays off by default) |
| 20 | `EC_5V_OFF` | O | High = N-FETs pull LM61495 EN and LM61460 EN low (both 5 V rails off). 100 kΩ pull-down (fail-on) |
| 21 | `PG_5V` | I | LM61495 PGOOD (open drain, 10 kΩ pull-up to +3V3_AON) |
| 22 | `EC_CM5_OFF` | O | High = CM5 GLOBAL_EN pulled low. 100 kΩ gate pull-down |
| 23 | `EC_PWR_BUT` | O | High pulse = CM5 PWR_BUT pressed |
| 24 | `EC_RPIBOOT` | O | High = CM5 nRPIBOOT pulled low |
| 25 | `BTN_PWR_N` | I | SW_PWR to GND, 10 kΩ pull-up to +3V3_AON, 100 nF, TVS |
| 26 / ADC0 | `VIN_SENSE` | AI | VIN_SYS via 100 kΩ / 10 kΩ (33 V → 3.0 V), 100 nF |
| 27 / ADC1 | `NTC_BOARD` | AI | 10 kΩ NTC (B 3435) to GND, 10 kΩ pull-up to ADC_VREF |
| 28 / ADC2 | `CM5_RUN_PG` | I | CM5 3.3 V via 10 kΩ / 100 kΩ |
| 29 / ADC3 | `EC_WDI` | O | TPS3431 WDI (kick ≥ every 0.8 s) (D18) |
| USB D± | `EC_USB_DP/DM` | — | 27 Ω series → USB2514B port 3 |
| SWD | `EC_SWDIO`, `EC_SWCLK` | — | `J_SWD` Tag-Connect + SN74CB3T3306 → CM5 GPIO4/16 (100 Ω) |
| RUN | `EC_RUN` | — | 10 kΩ pull-up, 100 nF; pulled low by the `PICO_RESET` FET, `J_SWD` nRESET and TPS3431 WDO (all open-drain) |
| QSPI_SS | `EC_QSPI_SS` | — | BOOTSEL: from `PICO_BOOTSEL` FET (1 kΩ series), plus TP |

### 7.3 I²C address map
| Bus | Device | 7-bit address | Power |
|---|---|---|---|
| CM5 I2C1 (GPIO2/3) | CM5 on-module RTC | 0x52 | module (VBAT backup) |
| CM5 I2C1 | AT24C32E (carrier board ID, HAT EEPROM format, ISS-056) | 0x50 | +3V3_CM5 |
| CM5 I2C1 | `J_QWIIC` / `J_EXP` external devices | any except 0x50/0x52 (documented) | +3V3_CM5 |
| CM5 internal (FPC buses) | per reference (camera/display) | — | — |
| EC I2C1 (RP2040 GPIO14/15) | INA226 | 0x40 | +3V3_AON |
| EC I2C1 | TMP1075 | 0x48 | +3V3_AON |
| EC I2C1 | MCP4728 | 0x60 | +3V3_AON |
| EC I2C1 | DS2484 | 0x18 | +3V3_AON |
| EC I2C1 | TCA9534 #1 | 0x20 | +3V3_AON |
| EC I2C1 | TCA9534 #2 | 0x21 | +3V3_AON |

### 7.4 TCA9534 expander pins (EC bus)
| Expander | Pin | Net | Use |
|---|---|---|---|
| #1 (0x20) | P0–P3 | `AI1_MA`…`AI4_MA` | Gate of Q_AIx: 1 = 249 Ω shunt in (4–20 mA), 0 = voltage input |
| #1 | P4 | `ADC_RST_PD_N` | ADS8688 RST/PD |
| #1 | P5 | `LTE_RESET` | Drives 2N7002 that pulls M.2 `RESET#` low |
| #1 | P6 | `LTE_WDIS` | Drives 2N7002 that pulls M.2 `W_DISABLE1#` low |
| #1 | P7 | `ZB_RESET` | Drives 2N7002 that pulls radio module RESET low |
| #2 (0x21) | P0–P2 | `SYS_LED_R/G/B` | Common-anode RGB LED_SYS (Würth 150141M173100), sinks, 330 Ω / 220 Ω / 220 Ω to +3V3_AON |
| #2 | P3 | `POE_PRESENT` | PoE module power-good / VIN_POE comparator (input; also drives the +5V_USB load-shed FET) |
| #2 | P4 | `FIELD_PWR_GOOD` | +5V_FIELD present (input, via divider) |
| #2 | P5 | `ISO_FLT_N` | ISOW7741 #1/#2 fault/power-good outputs, wired-OR open-drain per DS ⚠ (input) |
| #2 | P6 | `EFUSE_FLT_N` | eFuse fault (input) |
| #2 | P7 | `TPM_RST` | Drives 2N7002 that pulls TPM `RST#` low (TPM RST# 10 kΩ pull-up to +3V3_CM5) (ISS-050); TPM `PIRQ#` → 10 kΩ pull-up + TP, Linux `tpm_tis_spi` in polling mode |

### 7.5 USB topology
| Upstream | Port | Device |
|---|---|---|
| CM5 USB3-0 | — | J_USB3 lower (SS + USB 2.0) |
| CM5 USB3-1 | — | J_USB3 upper (SS + USB 2.0) |
| CM5 USB2 (host, `USB_OTG_ID` = GND) | TS3USB221A port B0 (SEL = 0) | USB2514B upstream |
| | TS3USB221A port B1 (SEL = 1) | USB2422 downstream port 2 → service laptop (rpiboot during boot) |
| USB2514B | 1 | M.2 B-key LTE (`USB_D±`) |
| USB2514B | 2 | 802.15.4 module USB |
| USB2514B | 3 | RP2040 USB |
| USB2514B | 4 | J_XUSB internal header (also the LoRaWAN USB-concentrator option) |
| J_SVC (service laptop) | USB2422 upstream | |
| USB2422 | 1 | CP2102N (console) |
| USB2422 | 2 | TS3USB221A B1 |

`U_SELG`: SEL = NAND(`nRPIBOOT`, `nSVC_FORCE`) where `nSVC_FORCE` is SW_CFG pole 1 to GND with 10 kΩ pull-up to +3V3_CM5. U_SELG and TS3USB221A run from `+3V3_CM5`; SEL has a 100 kΩ pull-down so the hub path is default. Note: with `USB_OTG_ID` grounded the CM5 OS is a USB host; rpiboot is a boot-ROM function that runs before the OS and uses the device role regardless (verify in bring-up step 6 ⚠; if the boot ROM honours `USB_OTG_ID`, drive `USB_OTG_ID` from SEL through a 2N7002 instead and log it).

### 7.6 Net name list (exact)
Every net in tables 6.1, 6.3, 7.1–7.5 with exactly those names, plus reference-design nets kept with their reference names. `tools/verify_netlist.py` must check that each listed name exists, connects the listed pins, and that every driver of a CM5 pin is powered as §6.3 states.

---

## 8. Schematic sheets (generate each by script; hierarchical, root = `Acadia.kicad_sch`)

Start: run `tools/fetch-cm5io-reference.sh`, then an adapted `tools/strip_reference.py` that **keeps** HDMI (both), Ethernet + PoE centre-tap nets, USB 3 (stacked USB-A J12 + U6), M.2, both MIPI connectors and CM5 power pins (including `GPIO_VREF` → 3V3 and `USB_OTG_ID` → GND as in the reference), and **removes**: microSD (J7, U18, R13, C5), the 40-pin header J8, the reference 5 V input, the reference USB 2.0 OTG USB-C (replaced by sheet 8.7), the reference fan circuit (replaced per D19), the reference RTC battery circuit (replaced by BT1) and the reference GPIO-only parts. Verify pin by pin as Acadia-Edge did (0 mismatches on kept pins).

| # | Sheet file | Content | Checklist (all must be true) |
|---|---|---|---|
| 8.1 | `CM5_HighSpeed.kicad_sch` (reference, kept) | HDMI0/1, USB3-0/1 + J12 stacked USB-A + VBUS switches (IN = +5V_USB), MIPI0/1 FPCs | Reference nets untouched except the 5 V source; HDMI 5 V switch present; ESD parts present with refdes per §5.1 |
| 8.2 | `PCIe-M2.kicad_sch` (reference, kept) | M.2 M-key, AP3441 #1, PCIE_PWR_EN, `C_PCIERX` | Standoffs at YAML positions; **220 nF on PCIe_RX± near the socket** (TX caps on the module) |
| 8.3 | `CM5_GPIO.kicad_sch` (reference, modified) | CM5 connector B side signals; GPIO labels per table 7.1; Ethernet magjack + centre taps (`ETH_CT1..4`); `GPIO_VREF`, `USB_OTG_ID`, `EEPROM_nWP`, `VBAT`, Fan pins NC | Every GPIO in 7.1 has the listed net; `GPIO_VREF` = +3V3_CM5 with TP; `USB_OTG_ID` = GND; `EEPROM_nWP` to SW_CFG pole 2; unused CM5 pins no-connect |
| 8.4 | `Power_In.kicad_sch` (new) | J_PWR, SMDJ33CA, L_CMC, LM74700 ×2 (+ PoE OR), TPS16630 eFuse, INA226 + shunt (after the eFuse), VIN_SYS bulk | OVP = 33 V ± 3 %, ILIM = 6.0 A ± 10 % (from DS equations); FE bonding; PoE input via DNP; surge study values on the sheet as a note |
| 8.5 | `Power_Rails.kicad_sch` (new) | LM61495 +5V_SYS (fail-on EN, `EC_5V_OFF` FET, PGOOD), LM61460 +5V_USB (same EN + `POE_PRESENT` load-shed FET), LMR36006 +3V3_AON, AP3441 #2 +3V3_SYS (EN = PG_5V), TPS22918 +5V_FIELD, TPS22918 +5V_FAN, TPS61040 +15V_AO, AVDD_5V filter | Every value computed and logged; UVLO rising ≈ 10.5 V; test points on every rail |
| 8.6 | `EC_RP2040.kicad_sch` (new, from Acadia-Edge pattern) | RP2040, W25Q32JVSS, 12 MHz crystal, 1.1 V core regulator caps, `J_SWD` Tag-Connect, TPS3431 + `J_WDDIS`, FETs to GLOBAL_EN / PWR_BUT / nRPIBOOT / RUN / BOOTSEL, SN74LVC1G125 + SN74CB3T3306 (CM5 side), BTN_PWR_N, VIN_SENSE, NTC, CM5_RUN_PG, TMP1075, TCA9534 ×2, LED_SYS RGB | RP2040 HW design guide checklist; no RP2040 pin reaches a CM5 pin except through the Ioff parts or FETs listed in §6.3 |
| 8.7 | `USB_Service.kicad_sch` (new) | J_SVC USB-C (Rd 5.1 kΩ), TPD4E05U06, USB2422 + 24 MHz crystal + TLV75533 (bus-powered), CP2102N (bus-powered), SN74LVC2G125 Ioff buffer (VCC = +3V3_CM5), TS3USB221A, SN74LVC1G00, SW_CFG (both poles), SW_SVC, `J_CON` | With the board unpowered the service port still enumerates CP2102N; no back-power into CM5 (buffer Ioff) |
| 8.8 | `USB_Hub.kicad_sch` (new) | USB2514B + 24 MHz crystal + strap resistors (self-powered, per-port power not switched or ganged, per DS), J_XUSB + ESD | Strap values from DS; 90 Ω pairs labelled |
| 8.9 | `Wireless.kicad_sch` (new) | M.2 B-key 3042 (USB 2.0, SIM, `FULL_CARD_POWER_OFF#` pulled up to +3V3_SYS, `RESET#`/`W_DISABLE1#` via FETs, LED#1 → LED_LTE), J_SIM + TPD4E1U06, 470 µF bulk, 802.15.4 module + `J_ZBSWD` + RESET FET | M.2 B-key pin map per PCI-SIG M.2 spec (WWAN-USB 3042); antennas only via U.FL |
| 8.10 | `Fieldbus.kicad_sch` (new) | MCP2515 (+3V3_CM5) + 16 MHz crystal + INT; TXU0304 #1 + ISOW7741 #1 (VDD +5V_SYS, ferrites VISOOUT↔VISOIN and GND2↔GISOIN, 10 µF/1 µF/10 nF per rail per DS) + TCAN1044V + split termination (2 × 60.4 Ω + 4.7 nF via SW_TCAN pole 1) + TVS + optional CMC (DNP) → J_CAN; TXU0304 #2 + ISOW7741 #2 (same support parts) + LTC2870 (charge-pump caps, enable straps, SW_TSER poles) + TVS → J_SER; shield RC networks to `FE_TOP`; activity LEDs LED_SER, LED_CAN (logic side, from the 3.3 V side of the TXU0304s through a diode-OR + N-FET); ISOW EN pins and fault outputs per DS ⚠ (fault → `ISO_FLT_N`) | Two separate isolated grounds; creepage 3.0 mm marked with a PCB keep-out; ISOW 4 mm secondary-side copper keep-out (DS layout section); serial mode table (§7.1) as a text note; no external 120 Ω or bias on the serial lines |
| 8.11 | `Field_IO.kicad_sch` (new) | 4 × ISO1212 (8 DI, COMA/COMB, input resistors per DS for Type 1/3), SN74LVC244A + LED_DI1–8 (logic side), TPL7407L + K1–K4 + LED_R1–4 + contact RC snubber (DNP), J_DI, J_RLY | DI threshold and current per IEC 61131-2 Type 1/3 table in the ISO1212 DS; relay contact track width for 3 A; ≥ 3 mm contact-to-logic spacing |
| 8.12 | `Analog_IO.kicad_sch` (new) | ADS8688 (AI1–4 on CH0–3; CH4/5 = AO1/AO2 readback via divider; CH6 = +5V_SYS/2; CH7 = +3V3_SYS/2), input protection per channel (1 kΩ series, ±12 V TVS, Q_AIx + 249 Ω shunt), MCP4728 (internal 2.048 V ref, gain ×1) + OPA2192 (gain 1 + 40.2 k/10.2 k ≈ 4.94, 47 Ω + TVS output protection), DS2484 + 1-Wire ESD + 100 mA PTC, J_ANA | AI: 0–10 V and 4–20 mA modes; AO 0–10.1 V into ≥ 1 kΩ (≥ 10.0 V at DAC code 4095 is a gate in `check_power.py`); ADS8688 REF decoupling per DS |
| 8.13 | `System.kicad_sch` (new) | AT24C32E, BT1 → CM5 VBAT, TPM SLB9672 (FULL, +3V3_CM5, RST FET, PIRQ TP), MAX98357A + J_SPK (FULL), ICS-43434 (DNP) + I2S_DIN pull-down, SN74LVC1G07 + J_FAN, J_DPWR, J_EXP + `R_EXPCS`, J_QWIIC, status LEDs LED_PWR / LED_ACT / LED_STAT / LED_LTE, mounting holes H1/H2 on net FE with the GND↔FE RC networks of 6.4, CM5/M.2 standoffs on GND | Every LED at the YAML position later; EEPROM WP strap as 7.1; `R_EXPCS` and `U_TPM` never both fitted (variant check in `check_outputs.py`) |

For each new sheet, write the generator `tools/gen_<sheet>.py` following `gen_ec_rp2040.py`: an explicit **intent table** (part, pin, net) that `verify_netlist.py` checks.

---

## 9. Connector pinouts (fill `pinout.yaml` with exactly this, plus every pin of every other connector)

| Ref | Pin | Signal | Notes |
|---|---|---|---|
| J_PWR | 1 | `VIN_RAW` (+) | 12–30 V DC |
| | 2 | `GND` (−) | |
| | 3 | `FE` | Functional earth → enclosure |
| J_SER | 1 | `SER_A_TXD` | RS-485 A / RS-232 TXD (out) |
| | 2 | `SER_B_RXD` | RS-485 B / RS-232 RXD (in) |
| | 3 | `SER_SHLD` | Cable shield → 1 nF 2 kV ∥ 1 MΩ → `FE` (D17) |
| | 4 | `GND_ISO_SER` | |
| J_CAN | 1 | `CAN_H` | |
| | 2 | `CAN_L` | |
| | 3 | `CAN_SHLD` | 1 nF 2 kV ∥ 1 MΩ → `FE` (D17) |
| | 4 | `GND_ISO_CAN` | |
| J_DI | 1–4 | `DI1_IN`…`DI4_IN` | 24 V inputs |
| | 5 | `COMA` | Field ground for DI1–4 |
| | 6–9 | `DI5_IN`…`DI8_IN` | |
| | 10 | `COMB` | Field ground for DI5–8 |
| J_RLY | 1,2 | `R1_NO`, `R1_COM` | SELV only, 3 A |
| | 3,4 | `R2_NO`, `R2_COM` | |
| | 5,6 | `R3_NO`, `R3_COM` | |
| | 7,8 | `R4_NO`, `R4_COM` | |
| J_ANA | 1 | `AI1` | 0–10 V / 4–20 mA |
| | 2 | `AI2` | |
| | 3 | `AGND` | |
| | 4 | `AI3` | |
| | 5 | `AI4` | |
| | 6 | `AGND` | |
| | 7 | `AO1` | 0–10 V |
| | 8 | `AO2` | |
| | 9 | `AGND` | |
| | 10 | `OW_DQ` | 1-Wire data |
| | 11 | `OW_3V3` | 3.3 V, 100 mA PTC |
| | 12 | `OW_GND` | |
| J_FAN | 1–4 | GND, `+5V_FAN`, `FAN_TACH`, `FAN_PWM_OD` | Raspberry Pi 5 fan pinout ⚠ (verify against the Pi 5 fan connector) |
| J_CON (JST-SH 3) | 1 / 2 / 3 | `CM5_DBG_TX` / GND / `CM5_DBG_RX` per the Raspberry Pi debug-connector spec ⚠ | CM5 console (ISS-032) |
| J_SWD (TC2050) | 1–10 | Tag-Connect ARM Cortex 10-pin mapping: VTref = +3V3_AON, SWDIO, SWCLK, nRESET = EC_RUN, GND | RP2040 (ISS-032) |
| J_ZBSWD (TC2030) | 1–6 | VTref, SWDIO, nRESET, SWCLK, GND, NC per Tag-Connect | nRF52840 |
| J_QWIIC (SH 4) | 1–4 | GND, +3V3_CM5 (100 mA PTC), `I2C1_SDA`, `I2C1_SCL` | SparkFun Qwiic pinout |
| J_EXP (2×8) | 1/2 | +3V3_CM5 (50 mA PTC) / +5V_SYS (500 mA PTC) | |
| | 3/4 | `I2C1_SDA` / GND | |
| | 5/6 | `I2C1_SCL` / GND | |
| | 7/8 | `SPI0_SCLK` / `SPI0_CE1_EXP` | via `R_EXPCS` (STD only) |
| | 9/10 | `SPI0_MOSI` / GND | |
| | 11/12 | `SPI0_MISO` / GND | |
| | 13/14 | `EC_SDA` / `EC_SCL` | EC bus (AON) via 100 Ω |
| | 15/16 | GND / GND | |
| J_SPK | 1/2 | `SPK+` / `SPK−` | MAX98357A output (BTL, do not ground either side) |
| J_DPWR | 1/2 | +5V_USB (via 1 A PTC) / GND | |
| J_XUSB (GH 4) | 1–4 | +5V_USB (500 mA PTC), D−, D+, GND | |
| J_WDDIS | 1/2 | TPS3431 disable input / its active level per DS ⚠ | Shunt fitted = watchdog off |
| SW_CFG | 1 | `nSVC_FORCE` to GND | ON = force USB service path |
| | 2 | CM5 `EEPROM_nWP` to GND | ON = boot EEPROM write-protected (default) |

---

## 10. Mechanical interface
Use `soccentric-acadia-interface.yaml` (schema 2) for: board outline and thickness tolerance; **side rails** (no parts or courtyards within 3.5 mm of X = 0 / 180; outer-layer copper ≥ 1.7 mm and inner-layer copper ≥ 2.0 mm from the X edges; Y edges keep the normal 0.5 mm / 1.0 mm planes rule) — encode as a `side_rail` custom rule in `Acadia.kicad_dru` (ISS-030); the two **bottom-side rib pads** (X 38.5–45.5 and 115.5–122.5, Y 27–47 only, `except` H1/H2: the plated FE pads bear on the bare rib); `bottom_side_max_component_height` 6.5 mm; mounting holes; **standoffs** (CM5 ×4, M.2 M-key 2230/2242/2280, M.2 B-key 3042 — all on GND); every edge connector's X position (centre line) and edge; internal part positions; LEDs; heat sources and keep-outs (incl. the relay-zone `min_distance_to_logic: 3.0`). Edge connectors overhang the board edge by the amount their datasheet footprint defines, never more than 1.5 mm. `tools/check_placement.py` reads the YAML and fails if anything differs by more than 0.10 mm or 0.1°, if a footprint-derived standoff differs from the YAML, or if a logic part is within 3.0 mm of the relay zone.

---

## 11. Stackup, net classes, design rules

### 11.1 Stackup (6 layers, 1.6 mm ±10 %; use the CM's controlled-impedance stackup and calculator — JLCPCB JLC06161H-3313 class or the CM's equivalent ⚠)
| Layer | Name | Use | Copper |
|---|---|---|---|
| L1 | F.Cu | Components, high-speed breakout, short critical routes | 1 oz finished |
| L2 | In1.Cu | **GND** solid | 0.5 oz |
| L3 | In2.Cu | High-speed stripline (PCIe, USB 3, Ethernet), slow signals | 0.5 oz |
| L4 | In3.Cu | Power pours (+5V_SYS, VIN_SYS, +3V3_*), slow signals | 0.5 oz |
| L5 | In4.Cu | **GND** solid | 0.5 oz |
| L6 | B.Cu | Slow signals, bottom parts, test points | 1 oz finished |

Material: FR-4, Tg ≥ 170 °C (IPC-4101/126), UL 94 V-0. Finish ENIG. Mask green, silk white.

### 11.2 Net classes (fill widths/gaps from the CM's impedance calculator for the chosen stackup; record in `docs/value-provenance.md`)
| Class | Nets | Target | Layers |
|---|---|---|---|
| `PCIE_85` | PCIe TX/RX/REFCLK pairs | 85 Ω diff ±10 % | L1, L3 |
| `USB3_90` | USB3 SS pairs | 90 Ω diff | L1, L3 |
| `USB2_90` | every USB 2.0 D± pair | 90 Ω diff | L1, L3, L6 |
| `HDMI_100` | HDMI TMDS pairs | 100 Ω diff | L1, L3 |
| `MIPI_100` | DSI/CSI lanes + clock | 100 Ω diff | L1 |
| `ETH_100` | MDI pairs | 100 Ω diff | L1, L3 |
| `SE_50` | crystals, SPI > 10 MHz, RF U.FL feeds (if any trace) | 50 Ω SE | any |
| `PWR_HI` | VIN_*, VIN_SYS, +5V_SYS, +5V_USB | width for 10 A (+5V_SYS) / 6 A (VIN, +5V_USB) per IPC-2152 (pours on L4 + L1/L6) | L1, L4, L6 |
| `PWR_3V3` | +3V3_*, `GPIO_VREF` | width for 3 A (`+3V3_CM5`/`GPIO_VREF`: 0.3 mm, 150 mA) | L4 + outer |
| `RLY_3A` | relay contact nets | ≥ 1.5 mm on 1 oz outer | L1/L6 |
| `ISO` | all nets in isolated domains | clearance to non-domain copper ≥ 2.0 mm, creepage ≥ 3.0 mm (slot if needed); FE_TOP is a separate domain with the same rule | any |
| `Default` | everything else | 0.15 mm / 0.15 mm (0.10 mm only inside CM5 and fine-pitch breakouts) | any |

### 11.3 DRC rules (commit as `Acadia.kicad_dru`)
Minimum track 0.09 mm (CM5/QFN breakout only), default 0.15 mm; minimum clearance 0.09 / 0.15 mm likewise; via 0.3 mm drill / 0.6 mm pad (0.25/0.45 only in the CM5 breakout if the fab allows); annular ring ≥ 0.13 mm; hole-to-hole ≥ 0.5 mm; copper-to-edge ≥ 0.5 mm (planes 1.0 mm) on the Y edges; **`side_rail` rule on the X edges: outer copper ≥ 1.7 mm, inner copper ≥ 2.0 mm, courtyards ≥ 3.5 mm** (YAML `side_rail_keepout`); silk-to-pad ≥ 0.15 mm; courtyard overlap = error; custom rules for `ISO` clearance (2.0 mm), for `RLY_3A` to logic (3.0 mm) and for the ISOW7741 secondary-side keep-out.

---

## 12. Placement plan (positions from the YAML are fixed; the rest follows these zones)
The zones below are disjoint (ISS-033). "Ports" = each bottom-edge connector's courtyard plus 3 mm for its ESD/filters; nothing else goes there.

| Zone (PCB coordinates) | Contents |
|---|---|
| Ports, bottom edge (per connector, Y 0 to courtyard + 3 mm) | J_PWR, J_SVC, J_ETH, J_USB3, J_HDMI0/1, SW_PWR, SW_SVC, J_ANA and their ESD/filters (reference relative placement for HDMI, USB 3, Ethernet) |
| X 3.5–37, Y 14–40 | Power input and rails: TVS, CMC, LM74700 ×2, eFuse, INA226, LM61495 + inductor (≈ 14, 26), LM61460 + inductor (≈ 30, 26), LMR36006, AP3441 #2, TPS22918 ×2, TPS61040 (switch nodes on L1, away from HDMI at X ≥ 76) |
| X 3.5–58, Y 42–83 (minus the H1 keep-out) | RP2040 EC + flash + crystal, TPS3431 + J_WDDIS, TCA9534 ×2, TMP1075, USB2514B + crystal, USB2422 + crystal, CP2102N, TS3USB221A, Ioff buffers, MCP2515 + crystal, TXU0304 ×2, EEPROM, BT1 (bottom side), J_SWD, J_CON, SW_CFG, J_QWIIC, J_EXP |
| X 60–115, Y 42–82 | CM5 (YAML) — nothing taller than the module inside the thermal-block keep-out |
| X 115.5–119.5, Y 50–82 | J_FAN, SN74LVC1G07 |
| Y 83–86, X 3.5–132 | Channel LED row at Y = 84 (YAML) and SN74LVC244A; logic only |
| X 3.5–30.3, Y 86–110 | SER: ISOW7741 #2 (straddling Y 88–92), LTC2870, TVS, SW_TSER, shield RC (isolated part Y ≥ 92) |
| X 30.3–58.5, Y 86–110 | CAN: ISOW7741 #1, TCAN1044V, TVS, SW_TCAN, split termination, shield RC (isolated part Y ≥ 92) |
| X 58.5–97.6, Y 86–110 | ISO1212 ×4 (field side Y ≥ 92), DI resistors |
| X 97.6–132, Y 87–110 | K1–K4 (2 × 2, long axis along X), TPL7407L at the zone's logic edge with ≥ 3 mm to the contacts, J_RLY |
| X 132–150, Y 9–40 | Analog: ADS8688, MCP4728, OPA2192, DS2484, shunts, protection; single star point to GND at the ADS8688 AGND |
| X 117–131, Y 24–40 | U_ZB (YAML (124, 31)) with a GND via fence; its U.FL pigtail routes along the board top away from the analog zone (ISS-033) |
| X 95–116, Y 16–40 | Status LEDs (YAML, Y = 22), J_DSI (106, 35), MAX98357A + J_SPK |
| X 120–150, Y 41–87 | M.2 B-key LTE (card +Y, standoff (135, 86)), 470 µF bulk |
| X 133–150, Y 92–110 | J_SIM at the top edge (x = 140) |
| X 151–176.5, Y 13–103 | M.2 M-key NVMe (card +Y, standoffs y 49 / 61 / 99), AP3441 #1 near the socket |

Rules: keep the analog section's ground return separate from relay and power-stage currents (single star point to GND at ADS8688 AGND); keep crystals within 5 mm of their ICs; decoupling within 1 mm of pins (bottom side allowed for 0402, outside the rib pads); keep 8 mm between U_ZB (and its RF feed) and any analog input trace.

---

## 13. Routing plan (in this order)

1. **Reference block reuse (script):** for HDMI0/1, USB3-0/1, Ethernet MDI, PCIe and MIPI, copy the reference CM5 IO Board's tracks and vias from the CM5 connector fan-out to their first component (ESD/AC caps), transformed to the new CM5 position (same relative geometry). Write `tools/route_reuse.py` using pcbnew: select reference tracks by net, apply the rigid transform, rename nets to the new netlist names, check DRC locally.
2. **Critical routes (scripted, length-matched):** from the reused fan-out to the connectors, using the net classes in 11.2, on L1/L3 with GND reference L2/L5. Limits:

| Interface | Intra-pair skew | Max length | Max vias per line | Other |
|---|---|---|---|---|
| PCIe Gen2 (CM5 → M.2) | ≤ 0.10 mm (CM5 DS §2.3.1) | 120 mm | 2 | TX AC caps are on the CM5 module; **220 nF on RX± placed near `J_M2`** (CM5 DS §2.3); REFCLK also length-matched |
| USB 3 (CM5 → J_USB3) | ≤ 0.10 mm (CM5 DS §2.4.1) | 75 mm | 2 | ESD at the connector, then the CM5 |
| HDMI TMDS | ≤ 0.13 mm intra, ≤ 1.0 mm pair-to-pair | 75 mm | 2 | ESD at the connector |
| MIPI DSI/CSI | ≤ 0.13 mm intra, ≤ 1.0 mm lane-to-clock | 60 mm | 0 (L1 only) | unbroken L2 GND |
| Ethernet MDI | ≤ 0.15 mm intra (CM5 DS §2.2.1) | 75 mm | 2 | 3 mm clear of others under the magjack; no planes under the magjack's isolated side |
| USB 2.0 (all) | ≤ 0.25 mm | 150 mm | 4 | |
| Isolated fieldbus | — | — | — | Never cross the isolation slot except through the isolator (and the shield RC caps to FE_TOP) |

3. **Power:** VIN_SYS, +5V_SYS and +5V_USB as pours (L4 + L1/L6 islands) with ≥ 12 vias (0.3 mm) per 10 A transition; +3V3 rails as pours on L4; ground planes L2/L5 unbroken under all high-speed routes.
4. **Everything else:** export DSN, run Freerouting with the critical nets **locked/fixed**, import SES, then run DRC. Repeat with adjusted costs until DRC = 0 unconnected. Reject any autorouted track inside the isolation zones that belongs to another domain.
5. **Stitching:** `tools/stitch.py` adds GND stitching vias (grid 5 mm along edges, 10 mm inside, and within 1 mm of every high-speed layer change).
6. Zone fill (`pcbnew.ZONE_FILLER`), DRC with schematic parity, `tools/check_hs.py`.

---

## 14. Silkscreen and fabrication notes
- Top silk: "Acadia rev-A", "SoCcentric", date-code box, serial box (QR 8 × 8 mm area), CE/UKCA/FCC/WEEE area 20 × 8 mm, connector names and pin-1 for every connector, terminal pin labels mirroring the end-plate legends (J_DI "DI1…COMB" etc.), "SELV ONLY – max 30 V DC / 24 V AC 3 A" next to J_RLY, "12–30 V DC — no AC" next to J_PWR, "TERM SLOW" / "CAN TERM" at SW_TSER / SW_TCAN, SW_CFG pole legend "1 SVC / 2 EEPROM WP", isolation barrier outline (dashed) with "ISOLATED" text.
- Bottom silk: board name, revision, variant box (STD/FULL tick), "Made in <<COUNTRY>>".
- Fab drawing: per section F.2, plus "Controlled impedance: see table", "IPC-6012 Class 2", "ENIG", "Tg ≥ 170 °C", "Thickness 1.6 ± 0.10 mm", "Deliver 1-up, no panel; X edges routed smooth, no tabs".

---

## 15. Test points and programming access
Test points (1.0 mm SMD, bottom side unless noted, never on the rib pads) for: VIN_RAW, VIN_SYS, +5V_SYS, +5V_USB, +3V3_AON, +3V3_SYS, +3V3_M2, +3V3_CM5, GPIO_VREF, +5V_FIELD, +5V_FAN, +15V_AO, +5V_ISO_SER/GND_ISO_SER, +5V_ISO_CAN/GND_ISO_CAN, AVDD_5V, VBAT_RTC, PG_5V, EC_5V_OFF, POE_PRESENT, EC_CM5_OFF, CM5 GLOBAL_EN, PWR_BUT, nRPIBOOT, EEPROM_nWP, EC_RUN, EC_WDI, EC_QSPI_SS, EC_SWDIO/SWCLK, PICO_UART_TX/RX, SER_TXD/RXD/MODE/DE, CAN TX/RX (logic side), ISO_FLT_N, I2C1 SDA/SCL, EC SDA/SCL, CM5 console TX/RX, USB SEL, EFUSE_FLT_N, TPM_PIRQ, and ≥ 8 GND points. Provide a **bed-of-nails layout file** (`output/assembly/testpoints.csv`: name, net, x, y, side) for the CM's fixture.

---

## 16. Outputs
All of section F.1. Gerber layer list for this board: `F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts` (update `GERBER_LAYERS` in the Makefile). BOMs: `Acadia-rev-A-bom-STD`, `Acadia-rev-A-bom-FULL`. `make build` runs `make fetch-models` (the git-ignored CM5 IO Board models) first, so it works from a clean clone (ISS-058).

## 17. CM package specifics
- Quantities: `<<QTY_STD>>` STD, `<<QTY_FULL>>` FULL. CM5 modules: consigned by SoCcentric unless the order says otherwise.
- Panel: **1-up, no panel** (D20). The X edges slide in 2.05 mm enclosure slots, so mouse-bite nubs, V-score chamfers or tab remnants are not allowed there; the Y edges carry overhanging connectors. If the CM's SMT line needs rails, they must use a removable carrier/fixture, never breakaway rails on the board. State this in README-CM.
- Stencil 0.12 mm (step to 0.10 mm around RP2040/QFN-20/0.4 mm DF40 if the CM recommends).
- Through-hole parts (terminal headers, relays, magjack, USB-A, BT1, PoE module, J_WDDIS): selective or wave solder per CM; list them in README-CM. Lead protrusion ≤ 1.5 mm everywhere and ≤ 0.5 mm on the rib pads (none expected there).
- Conformal coating: none on rev-A (optional for humid plant rooms in rev-B); if coated, mask all connectors, DF40 sockets, M.2 sockets, SIM, DIP switches, test points.
- MSL: RP2040 (MSL 3), USB2514B, LM61495, LM61460, ISOW7741 — bake per J-STD-033 if exposed beyond floor life.

---

## 18. Test specification (write as `docs/test-spec.md`; production test must be automatable on a fixture)

### 18.1 Bring-up (first articles, `docs/bring-up.md`)
1. Visual/AOI/X-ray review. Resistance to GND on every rail > 100 Ω.
2. Bench supply 24 V / 0.3 A limit, no CM5: +3V3_AON = 3.30 V ±2 %; RP2040 enumerates over SWD (fit the `J_WDDIS` shunt first); flash EC test firmware; remove the shunt and confirm the TPS3431 resets the EC when kicking stops.
3. +5V_SYS and +5V_USB = 5.10 V ±2 % (fail-on), ripple < 50 mVpp; +3V3_SYS 3.30 V ±3 %; EC_5V_OFF turns both off; forcing `POE_PRESENT` high turns +5V_USB off only. With no CM5 fitted, measure < 0.1 V on every CM5 connector pin (back-power check, §6.3).
4. Electronic load 5V_SYS 8 A for 10 min: buck case < 90 °C at 25 °C ambient.
5. eFuse: OVP trips at 33 V ±1 V; ILIM 6 A ±10 %; reverse 30 V applied → no current, no damage.
6. Fit CM5, check `GPIO_VREF` = 3.3 V, flash eMMC via rpiboot (SW_SVC) — confirm rpiboot works with `USB_OTG_ID` grounded (§7.5) — boot; console on J_SVC (CP2102N) and J_CON; `lsusb` shows the USB2514B and its four devices; boot-EEPROM write fails with SW_CFG pole 2 ON and succeeds OFF; Pico link answers on `/dev/ttyAMA1`; `i2cdetect -y 1` shows 0x50 and the CM5 RTC at 0x52 only once.
7. Interface tests (18.2), thermal soak 60 min at 40 °C ambient in the enclosure: no throttling (`vcgencmd get_throttled` = 0x0).
8. Pre-compliance: radiated and conducted emissions scan, ESD ±8 kV contact on all ports, EFT, surge on 24 V and field lines.

### 18.2 Production functional test (each unit, fixture + scripts; limits)
| Test | Method | Pass |
|---|---|---|
| Rails | Fixture DMM on TPs | Each within ±3 % (±2 % for 5V_SYS, 3V3_AON) |
| EC flash + self-test | SWD flash of production EC firmware; EC reports over UART | Firmware SHA matches; all EC I²C devices ACK |
| CM5 eMMC image | rpiboot + `rpi-imager`/`dd` of the production image; verify SHA | Pass |
| Board-ID EEPROM | Drive GPIO6 low, write the HAT-format image (product/rev/serial/variant), restore WP; set SW_CFG pole 2 ON (boot EEPROM WP) | Read-back match; pole 2 ON verified |
| Unique credentials | Generate device keypair; TPM (FULL) or eMMC secure partition; record public key | Stored in the factory DB |
| Ethernet | 1000BASE-T link to fixture switch, iperf3 10 s | ≥ 900 Mbit/s |
| USB-A ×2 | USB 3 loopback/drive | SuperSpeed enumeration both ports |
| HDMI ×2 | EDID read from fixture dongle | Pass |
| NVMe | Fixture M.2 SSD, `fio` 10 s | ≥ 380 MB/s read |
| RS-485 / RS-232 | Loopback to fixture in both modes, 115200, 1 kB; TERM switch ON measures 120 Ω ±10 % across A/B (RS-485 mode, unpowered fixture side) | 0 errors |
| CAN | Fixture CAN node, 500 kbit/s, 100 frames | 0 errors; STB works |
| DI ×8 | Fixture applies 24 V / 0 V per input | Correct state; 5 V input reads 0 (Type 1 threshold) |
| Relays ×4 | Fixture measures contact continuity | Closes/opens; LED follows |
| AI ×4 | Fixture applies 5.000 V and 12.00 mA | Within ±0.2 % FS after calibration constants are written |
| AO ×2 | Fixture measures at 1 kΩ load: 0.5 V / 5 V / 10.0 V | ±0.5 % FS; code 4095 ≥ 10.0 V |
| 1-Wire | Fixture DS18B20 | Read ROM ID |
| RTC (CM5 on-module) | Set, remove power 10 s (BT1 fitted), read back | Δ ≤ 1 s |
| LTE (FULL) | Module enumerates, IMEI read, SIM detected | Pass |
| 802.15.4 | Module enumerates; flash production firmware via SWD/USB | Pass |
| Wi-Fi/BT | Scan sees fixture AP / BLE beacon | RSSI > −60 dBm at fixture distance |
| LEDs | Camera or operator check | All 19 LEDs light (11 green, 7 yellow, RGB all three colours) |
| Buttons | Fixture plunger | EC sees PWR; SW_SVC asserts nRPIBOOT |
| Watchdog | EC test firmware stops kicking | TPS3431 resets the EC within 1.6 s ±20 %; then EC power-cycles the CM5 after 3 missed Linux heartbeats |
| Fan | Fixture fan on J_FAN | Tach reads; fan stops within 1 s of CM5 shutdown |
| Power | Input current at idle, 24 V | < 0.6 A |

Store results per serial in `production/rev-A/test-records/`.

---

## 19. Done checklist (all must be ticked in `docs/release-report-rev-A.md`)
- [ ] Section 2 baseline complete (production CM5 SKU, RP2040 SWD, programming paths, debug UART, NVMe, eMMC); §1.6 reductions logged in `docs/deviations.md`
- [ ] `tools/check_pin_map.py` (repo, extended) passes; every contract pin as table 7.1; the `ttyAMA2 → ttyAMA1` change, the new pins and the TPM-on-CE1 consumer listed in `docs/contract-change-proposal.md`
- [ ] Mandatory CM5 pins verified in the netlist: `GPIO_VREF`, `USB_OTG_ID`, `EEPROM_nWP`, `VBAT`; back-power table §6.3 checked by `verify_netlist.py`
- [ ] `docs/requirements.md`, `docs/gates.md`, `docs/deviations.md`, `docs/value-provenance.md`, `docs/contract-change-proposal.md`, `docs/compliance.md` (incl. the §6.4 surge study), `docs/toolchain.md` written and reviewed
- [ ] All gates of section C passed and logged
- [ ] Every ⚠ verified; every deviation logged
- [ ] `make build` and `make check` succeed from a clean clone
- [ ] Both variant BOMs complete with MPNs and alternates
- [ ] FreeCAD fit check passes against the ME enclosure
- [ ] CM zip built and attached to tag `rev-A`; release report written
