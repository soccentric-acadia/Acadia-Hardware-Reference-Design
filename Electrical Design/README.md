# Acadia — Electrical Design

Acadia rev-A: Raspberry Pi CM5 carrier and DIN-rail enclosure. This folder holds the electrical design: the KiCad project for the 6-layer 180 × 110 mm 1.6 mm thick PCB, with the fabrication, assembly, BOM, 3D and ERC/DRC outputs generated from it. The enclosure is in [Mechanical Design](../Mechanical%20Design/). [Back to overview](../README.md).

![Acadia PCB, 3D view](images/Acadia-pcb.png)

## Board

- Size: 180 × 110 mm, 6 layers, 1.6 mm thick
- Corner radius: 1.0 mm
- Mounting holes: 2

The design has 659 parts and 483 nets across 24 schematic sheets.

## Schematic sheets

| # | Sheet | Content |
|---|---|---|
| 8.1a | CM5_HDMI | Dual HDMI 2.0 interfaces and ESD protection (12 parts) |
| 8.1b | CM5_USB3_MIPI | Stacked USB 3.0 host and MIPI CSI/DSI FPCs (18 parts) |
| 8.2 | PCIe_NVMe_M2 | PCIe Gen2 x1, M.2 M-key NVMe and +3V3_M2 (16 parts) |
| 8.3a | CM5_Connectors_Core | CM5 200-pin DF40C connectors and core power (6 parts) |
| 8.3b | CM5_Ethernet_GPIO | Gigabit Ethernet MagJack, board-ID EEPROM, expansion and DIP (35 parts) |
| 8.4a | Power_DC_Input_eFuse | 12-30 V DC input, TVS, ideal diode, eFuse and INA226 (24 parts) |
| 8.4b | Power_PoE_PD | 802.3at PoE+ PD front-end (Ag5300 and diode bridges) (9 parts) |
| 8.5a | Power_5V_Bucks | +5V_SYS (10 A) and +5V_USB (6 A) buck regulators (45 parts) |
| 8.5b | Power_3V3_15V_Rails | +3V3_AON, +3V3_SYS, +5V_FIELD and +15V_AO rails (35 parts) |
| 8.6a | EC_RP2040_Core | RP2040 embedded controller, QSPI flash and crystal (22 parts) |
| 8.6b | EC_Watchdog_IO | External watchdog, I2C expander, buttons and SWD (60 parts) |
| 8.7 | USB_Service_Console | USB-C service port, rpiboot switch and CP2102N console (43 parts) |
| 8.8 | USB_Internal_Hub | USB2514B 4-port internal USB 2.0 hub (25 parts) |
| 8.9a | Wireless_LTE_SIM | M.2 B-key LTE Cat-4 and push-push nano-SIM (12 parts) |
| 8.9b | Wireless_Zigbee_Thread | nRF52840 802.15.4 Zigbee / Thread radio (7 parts) |
| 8.10a | Fieldbus_RS485_RS232 | Isolated RS-485 / RS-232 transceiver and termination (41 parts) |
| 8.10b | Fieldbus_CAN | Isolated classic CAN (MCP2515 and TCAN1044) (35 parts) |
| 8.11a | Field_Digital_Inputs | 8x isolated 24 V digital inputs (ISO1212) (43 parts) |
| 8.11b | Field_Relay_Outputs | 4x SELV relay outputs (Omron G6D and TPL7407) (27 parts) |
| 8.12a | Analog_Inputs_ADC | 4x analog inputs (0-10 V / 4-20 mA, ADS8688) (37 parts) |
| 8.12b | Analog_Outputs_1Wire | 2x analog outputs (0-10 V, MCP4728 + OPA2192) and 1-Wire (25 parts) |
| 8.13a | System_TPM_Audio_Fan | SLB9672 TPM 2.0, I2S audio amp/mic and PWM fan (20 parts) |
| 8.13b | System_Status_LEDs | Front-panel status and channel LEDs (1 part) |
| 8.13c | System_RTC_Mech_TP | CR2032 RTC battery, FE bonding, mounting holes and test points (61 parts) |

## Bill of materials

| Variant | Line items | Parts placed | Manufacturers |
|---|---|---|---|
| STD | 177 | 580 | 34 |
| FULL | 185 | 598 | 37 |

CSV and XLSX lists are in [`bom/`](bom/). The same data is in `docs/bom-summary.md`.

## Verification

| Check | Result |
|---|---|
| ERC | 0 violations |
| DRC | 0 violations, 276 unconnected items, 0 schematic parity errors |

Full reports are in [`reports/`](reports/). Results are published as reported.

## Folder guide

| Path | Contents |
|---|---|
| `kicad/` | KiCad project: hierarchical schematic, PCB, symbol and footprint libraries, design rules |
| `fab/` | Fabrication data: Gerbers and drill files, IPC-2581, IPC-D-356 netlist, ODB++ |
| `assembly/` | Pick-and-place and test-point lists |
| `bom/` | Bills of materials per variant (CSV, XLSX) and the approved vendor list |
| `3d/` | 3D model (STEP), board outline (DXF) and renders |
| `reports/` | ERC and DRC reports (JSON and text) |
| `docs/` | Schematic, fabrication and assembly PDFs, plus generated overview, BOM and verification summaries |
| `images/` | Images used by this README |
| `interface.yaml` | Electrical-to-mechanical interface contract (identical to the copy in the mechanical folder) |

## Using this as a starting point

This is a complete reference design. To build your own product from it:

1. Open `kicad/Acadia.kicad_pro` in KiCad.
2. Change the board outline, connectors and parts for your product, then update the schematic and layout.
3. Re-run ERC and DRC and regenerate the Gerbers, drill files, BOM and pick-and-place.
4. If the outline, mounting holes or connector positions moved, update `interface.yaml` in both folders (Electrical Design and Mechanical Design), then re-run the enclosure fit check.

The design files are native KiCad and FreeCAD projects, so they can be edited directly. The scripts that generated them are not part of this repository. Re-verify everything before you order boards or tooling.

## Changelog

### rev-A

- Initial release: schematic, routed PCB, fabrication and assembly outputs, and enclosure model.

## License

Copyright 2026 Soccentric. This source describes Open Hardware and is licensed under the CERN-OHL-P v2 (permissive). You may use, modify and distribute it, including commercially, provided the license text and notices are kept. See [LICENSE](../LICENSE) for the full text.
