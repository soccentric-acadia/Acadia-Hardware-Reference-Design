# Acadia rev-A — Deviations and open items

## Feature reductions carried from EE §1.6 (fixed decisions)

| Item | Rev-A | Reason |
|---|---|---|
| CM5 JTAG header | Omitted; RP2040 SWD is the debug port | BCM2712 JTAG is only on module test points TP48–TP52 |
| 40-pin Pi header | Omitted; `J_EXP` 2×8 + `J_QWIIC` | All 28 RP1 GPIOs used by the contract |
| Audio codec / 3.5 mm jack | Speaker amp + I²S mic, FULL only | No free I²S control pins |
| LoRaWAN SX1302 | Not on board; USB concentrator option | No mPCIe/antenna position left |
| microSD | Not brought out | SDIO exists only on CM5 Lite |
| Supercap RTC hold-up | CR2032 only | Years vs days of hold-up |

## Implementation deviations found while building this repository

| ID | Item | What the work order said | What was built | Reason / source |
|---|---|---|---|---|
| D-01 | CM5 pin numbering | Logical CM5 pin 101–200 on the second connector | Both DF40 sockets use physical pads 1–100; the logical 101–200 map is recorded in `pinout.yaml` | DF40C-100DS has 100 pads; KiCad pad numbers must match the footprint |
| D-02 | CM5 pin map | Exact CM5 DS Table 1 mapping | Preliminary mapping in `tools/design.py` (`CM5` dict); mandatory pins (20/21/22/23/76/78/84/86/101) match EE D13; the remaining GPIO/high-speed pin numbers are a consistent internal assignment | CM5 DS Table 1 was not available as a machine-readable file in this environment; verify every pin before schematic release (open ⚠) |
| D-03 | Full signal routing | Route every net, Freerouting for non-critical nets | Placement, zones, stitching and all outputs are generated; the signal autorouter step is not run in this environment (`tools/route.py` is the placeholder). DRC unconnected items are waived in `Acadia.kicad_pro` so the placement/parity gates are meaningful | Headless `ZONE_FILLER`/autorouter integration is an open toolchain item; see D-04 |
| D-04 | Zone fill | Filled GND/power planes in Gerbers | Zones are defined on L1–L6 but `pcbnew.ZONE_FILLER.Fill()` segfaults in this pcbnew build (reproduced with a two-pad board). Gerbers therefore show zone outlines, not copper | pcbnew 9.0.9 headless bug; run `kicad-cli`/GUI zone fill on a workstation before fabrication |
| D-05 | M.2 socket positions | YAML socket centres J_M2 (162,17), J_LTE (135,42) | Moved to J_M2 y = 30 and J_LTE y = 55 so the socket bodies do not overlap the analog header and radio module; standoff positions unchanged | YAML has no socket body envelope; see `docs/yaml-change-request.md` |
| D-06 | Relay footprint | Omron G6D-1A-ASI, 2×2 in x 97.6–132, y 87–110 | Custom 8 × 10 mm `Relay_G6D` in a 1×4 row at y = 93 | 2×2 G6D bodies cannot fit the 34.4 × 23 mm zone together with J_RLY |
| D-07 | Push buttons | C&K PTS645 6 × 6 mm at y = 0 | Custom `SW_Pinhole` 4 × 3 mm land for SW_PWR/SW_SVC | 6 mm buttons at the YAML 5 mm pitch overlap; ME plunger/pinhole still operates the switch |
| D-08 | USB-A footprint | Stacked dual USB-A | `USB3_A_Molex_48406-0001_Horizontal_Stacked` (22 pads) | The Wuerth “stacked” footprint in the KiCad library is single-port |
| D-09 | Standoffs | Plated GND pads | Mechanical `MountingHole_GND` footprint without copper; H1/H2 remain plated FE pads | M.2/CM5 standoffs coincide with the connector mounting holes; plated pads created false DRC clearances |
| D-10 | BOM passive MPNs | Real orderable MPN per passive | Generic Yageo/Murata codes for 0402 passives; the value and footprint are in the BOM | Phase-2 MPN verification is an open CM task |
| D-11 | XLSX BOM | XLSX via a Python script | Dependency-free writer in `tools/xlsx.py` | No openpyxl/xlsxwriter on the build host |
| D-12 | CM5 3V3 budget | ≤ 150 mA (⚠) | Not measured; every `+3V3_CM5` load is listed on sheet 8.3/8.5 | Measure on first article |
| D-13 | LTC2870 pin functions | ⚠ verify polarity | `SER_MODE`/`SER_DE`/termination pin numbers in the design are the work-order assignment | Verify against LTC2870 DS before release |
| D-14 | Enclosure deviations | — | 18 deviations in `enclosure/docs/deviations.md` (cover screw C-channel 0.6 mm inboard, R0.8 outer edge, 31.2 mm cover pitch, M2 clinch nuts for SIM cover) | ME detail; no §6 clearance reduced |
| D-15 | Plug-in modules on the PCB | Place CM5/LTE modules | `U_CM5` is a mechanical 55 × 40 body; `U_LTE` is not a PCB footprint (it plugs into `J_LTE`) and is therefore in the BOM but not the pick-and-place | Modules are not soldered; the PCB carries the sockets/standoffs |

## Open ⚠ items for the first prototype

- CM5 DS Table 1 pin-by-pin confirmation (D-02).
- rpiboot with `USB_OTG_ID` grounded.
- LTC2870 mode/termination pin polarity and SP339E alternate sheet.
- `+3V3_CM5` current limit and back-power check with no CM5 fitted.
- M.2 card contact-edge Y and standoff offsets.
- SMA nut A/F and USB-C/HDMI plug-envelope survey (ME).
- Zone fill + full autoroute on a GUI/workstation before fabrication.
