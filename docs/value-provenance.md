# Acadia rev-A — Value provenance

Every non-trivial value is either computed here or taken from a named source.
Passives not listed are 0402 1 % / X7R per EE §D; their values are in the BOM.

| Item | Value | Source / equation |
|---|---|---|
| Board outline | 180.0 × 110.0 mm | EE D1, YAML `board` |
| Board thickness | 1.6 ± 0.10 mm | EE §11.1, YAML |
| Stackup | L1 signal / L2 GND / L3 signal / L4 power / L5 GND / L6 signal | EE §11.1 |
| Copper | 1 oz outer, 0.5 oz inner | EE §11.1 |
| Laminate | FR-4 Tg ≥ 170 °C, IPC-4101/126, UL 94 V-0 | EE §11.1 |
| `+5V_SYS` divider | 100 k / 24 k, Vref 1.0 V → 5.17 V | LM61495 DS FB equation (EE §6.1) |
| `+5V_USB` divider | 100 k / 24 k, Vref 1.0 V → 5.17 V | LM61460 DS FB equation |
| `+3V3_AON` divider | 100 k / 32 k, Vref 0.8 V → 3.30 V | LMR36006 DS FB equation |
| `+3V3_SYS` divider | 100 k / 32 k, Vref 0.8 V → 3.30 V | AP3441 DS FB equation |
| `+3V3_M2` divider | 100 k / 32 k, Vref 0.8 V → 3.30 V | AP3441 DS FB equation |
| `+15V_AO` divider | 1 M / 56 k, Vref 0.8 V → 15.09 V | TPS61040 DS FB equation |
| AO gain | 1 + 40.2 k / 10.2 k = 4.941 → 10.12 V FS | EE D16, MCP4728 2.048 V internal ref |
| AO load | ≥ 1 kΩ | EE §8.12 |
| Current-sense shunt | 5 mΩ 1 % 2 W | EE §5.1, INA226 |
| 4–20 mA shunt | 249 Ω 0.1 % 25 ppm | EE §5.1 |
| Ethernet MDI target | 100 Ω diff ±10 % | EE §11.2 |
| PCIe target | 85 Ω diff ±10 % | EE §11.2 |
| USB 3 target | 90 Ω diff ±10 % | EE §11.2 |
| HDMI target | 100 Ω diff ±10 % | EE §11.2 |
| MIPI target | 100 Ω diff ±10 % | EE §11.2 |
| Isolation creepage | ≥ 3.0 mm, clearance ≥ 2.0 mm | EE §3, pollution degree 2 |
| Copper-to-edge | 0.5 mm Y edges, 1.7 mm outer / 2.0 mm inner on X side rails | EE §10/§11.3, YAML |
| Min track/space | 0.09 mm fine pitch, 0.15 mm default | EE §11.3 |
| Via | 0.3 mm drill / 0.6 mm pad | EE §11.3 |
| PCB slot | 2.05 mm +0.10/−0 | ME §4, ISS-043 |
| Rib height | 8.00 ±0.05 at pads, 3.0 relieved | ME §4, ISS-044 |
| End-plate gap | 0.3 mm | ME §4, ISS-045 |
| Opening clearance | 0.30 mm per side | ME §D |
| Min web | 1.5 mm after clearance | ME §D |
| Thermal pad | 1.0 mm, 30 % compression | ME §4 |
| Enclosure envelope | 187.0 × 117.6 × 43.6 mm | ME §4 derived |
| IP rating | IP20, receptacle body ≤ 2.3 mm behind plate | ME §1/§3 |
| Temp rating | 0–50 °C ambient, derate above 25 °C | ME §8 |

## Current-carrying copper (IPC-2152, ≤20 °C rise, 1 oz)
| Net | Current | Width |
|---|---:|---:|
| `VIN_SYS` | 6 A | 2.0 mm / pour |
| `+5V_SYS` | 10 A | 2.5 mm / pour |
| `+5V_USB` | 6 A | 2.0 mm / pour |
| `+3V3_SYS` | 3 A | 0.8 mm / pour |
| Relay contacts | 3 A | 1.5 mm |

Zone/plane widths are set in `tools/gen_pcb.py`; the router must keep these
widths when the autoroute step is run.
