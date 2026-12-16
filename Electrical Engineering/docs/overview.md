# Acadia rev-A

Product: Acadia  
Revision: rev-A

## Board

- Size: ? x ? mm, 6 layers, 1.6 mm
- Corner radius: 1.0 mm
- Max component height: n/a mm top, n/a mm bottom
- Mounting holes: 2
- Edge connectors: 15
- LEDs: 19

## Design

- Parts: 659 (ALL, FULL, STD variants)
- Nets: 483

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
| 8.13b | System_Status_LEDs | Front-panel status and channel LEDs (1 parts) |
| 8.13c | System_RTC_Mech_TP | CR2032 RTC battery, FE bonding, mounting holes and test points (61 parts) |
