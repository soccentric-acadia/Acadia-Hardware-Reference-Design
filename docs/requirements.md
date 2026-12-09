# Acadia rev-A — Requirements record

Every row of `soccentric-acadia.md` and EE sections 1–19 has an ID. Verification
is by the named script/gate; "D" = documented deviation.

| ID | Requirement | Source | Verification |
|---|---|---|---|
| R-001 | Production CM5 with eMMC + wireless, no Lite SKU | spec §0, EE §2 | BOM, `check_outputs.py` |
| R-002 | RP2040 SWD debug port `J_SWD` + CM5 GPIO4/16 OpenOCD path | spec §0, EE §2 | netlist, sheet 8.6 |
| R-003 | rpiboot over USB-C service port, `EEPROM_nWP` write-protect | spec §0, EE D13 | netlist, `check_pin_map.py` |
| R-004 | CM5 debug UART on USB-C (CP2102N) and `J_CON` | spec §0, EE §2 | netlist |
| R-005 | M.2 M-key NVMe on PCIe Gen2 x1 | spec §0, EE §2 | netlist, placement |
| R-006 | eMMC on module | spec §0 | BOM |
| R-007 | 180 × 110 mm, 6 layers, 1.6 ±0.10 mm | EE D1 | board, fab drawing |
| R-008 | 12–30 V DC input, SELV/Class 2, 24 V AC not supported | spec §3, EE D2 | sheet 8.4, labels |
| R-009 | Pin-map contract obeyed; only `ttyAMA2→ttyAMA1` change | EE D3/D4 | `check_pin_map.py` |
| R-010 | CAN classic via MCP2515 on SPI0 CE0, isolated | spec §3, EE D5 | sheet 8.10 |
| R-011 | One isolated RS-485/RS-232 port on UART0 | spec §3, EE D6 | sheet 8.10 |
| R-012 | CM5 on-module RTC + CR2032 on VBAT | spec §2, EE D7 | sheet 8.13 |
| R-013 | CM5 IO Board reference circuits reused | EE D8 | sheet 8.1/8.2/8.3 |
| R-014 | RP2040 EC pattern from Acadia-Edge | EE D9 | sheet 8.6 |
| R-015 | `+5V_SYS` fail-on, EC can force off | EE D10 | sheet 8.5 |
| R-016 | Aluminium enclosure as heatsink, external antennas | EE D11, ME §1 | ME model |
| R-017 | No voltage on any CM5 pin while CM5 off | EE D12, §6.3 | netlist table |
| R-018 | `GPIO_VREF`=3V3, `USB_OTG_ID`=GND, `EEPROM_nWP`=SW_CFG | EE D13 | `check_pin_map.py` |
| R-019 | Two 5 V rails, PoE hardware load-shed | EE D14 | sheet 8.5 |
| R-020 | ISOW7741 5 V→5 V + TXU0304 translators | EE D15 | sheet 8.10 |
| R-021 | AO 0–10.1 V via MCP4728 + OPA2192 | EE D16 | `check_power.py` |
| R-022 | Shields to FE via 1 nF ∥ 1 MΩ | EE D17 | sheet 8.10, YAML |
| R-023 | TPS3431 external watchdog + EC supervision | EE D18 | sheet 8.6 |
| R-024 | Fan PWM only on GPIO12, switched +5V_FAN | EE D19 | sheet 8.5/8.13 |
| R-025 | 1-up, no panel, X edges smooth | EE D20 | fab notes |
| R-026 | 8 isolated 24 V DI, IEC 61131-2 | spec §3, EE §8.11 | sheet 8.11 |
| R-027 | 4 SELV relay outputs, 3 A | spec §3, EE §8.11 | sheet 8.11 |
| R-028 | 4 AI (0–10 V / 4–20 mA), 2 AO, 1-Wire | spec §3, EE §8.12 | sheet 8.12 |
| R-029 | 802.15.4 module on USB, external antenna | spec §3, EE §8.9 | sheet 8.9 |
| R-030 | LTE Cat-4 M.2 B-key + nano-SIM (FULL) | spec §3, EE §8.9 | sheet 8.9 |
| R-031 | PoE+ PD module on FULL, ORed with DC | spec §3, EE §6 | sheet 8.4 |
| R-032 | TPM 2.0 on SPI0 CE1 (FULL) | spec §3, EE §8.13 | sheet 8.13 |
| R-033 | Board-ID EEPROM in HAT format at 0x50 | spec §4, EE §7.3 | sheet 8.3 |
| R-034 | 19 LEDs, 11 green / 7 yellow / 1 RGB | EE §5.1, YAML | BOM, YAML |
| R-035 | Test points on every rail and debug signal | EE §15 | `gen_testpoints.py` |
| R-036 | ERC 0, DRC 0, parity 0 | EE gates | `make check` |
| R-037 | Gerber X2, drill, IPC-356/2581, ODB++, pos, BOM | EE §16/F.1 | `check_outputs.py` |
| R-038 | STD and FULL BOM per variant | EE §1.2 | `gen_bom.py` |
| R-039 | CM zip + build-house zip | EE §17, ME §12 | `gen_cm_zip.py` |
| R-040 | Enclosure 187 × 117.6 × 43.6 mm, IP20, DIN rail | ME §1/§4 | ME fit-check |
| R-041 | Every YAML opening/LED/antenna/SIM in the enclosure | ME §9 | ME fit-check |
| R-042 | 0–50 °C ambient rating, derate above 25 °C | spec §4, ME §8 | label, thermal.md |
| R-043 | FE bonding from J_PWR pin 3 to every metal part | ME §3 | ME bonding faces |
| R-044 | Service/debug/NVMe accessible by removing the cover | ME §13 | ME check 7 |
| R-045 | All dimensions from `params` + YAML, script-built | ME §A.3 | ME generate.py |

Open verification items marked ⚠ in the work order are listed in
`docs/deviations.md` and `docs/compliance.md`.
