# Acadia rev-A — Contract change proposal

The org contracts (`pin-map/board_rev_a.json`, `board-manifests/acadia.json`,
`Acadia-HAL/src/platform_rpi5.h`) are not modified in this repository. The
following changes are proposed for the contract owners.

| ID | Contract item | Current | Proposed | Reason |
|---|---|---|---|---|
| CCP-01 | Pico link device name | `ttyAMA2` | `ttyAMA1` (`dtoverlay=uart1-pi5`, `force_eeprom_read=0`) | GPIO0/1 are RP1 UART1, not UART2; UART2 pins are used by SWD/status LED (EE D4, ISS-004) |
| CCP-02 | New CM5 pins | — | GPIO4/16 (SWD), GPIO18–21 (I²S), GPIO23/24 (SER mode/DE), GPIO25 (CAN_INT), GPIO26 (PICO_BOOTSEL), GPIO27 (CAN_STANDBY) | Required by the rev-A feature set; all are outside the original contract allocation |
| CCP-03 | SPI0 CE1 consumer | reserved | TPM 2.0 (FULL) or `J_EXP` via `R_EXPCS` (STD), never both | ISS-051; CE1 function unchanged, consumer added |
| CCP-04 | Board-ID EEPROM | HAT-ID bus | AT24C32E at 0x50 on I²C1 (GPIO2/3), read by Acadia-OS | GPIO0/1 are the Pico link, so the HAT-ID bus is unavailable (ISS-056) |
| CCP-05 | `can0` | classic CAN | classic CAN (MCP2515) — no change | D5; CAN FD is a rev-B proposal |
| CCP-06 | `has_rtc` | true | true, provided by the CM5 on-module RTC at 0x52 | D7; external RTC removed |

## CM5 pin allocation (rev-A)
The complete logical→physical map is in `pinout.yaml` (`cm5:` block). The
mandatory pins are:

| Signal | Logical pin | Connector / pad | Net |
|---|---|---|---|
| `EEPROM_nWP` | 20 | J1 / 20 | `EEPROM_nWP` (SW_CFG pole 2) |
| `GLOBAL_EN` | 21 | J1 / 21 | `GLOBAL_EN` |
| `PWR_BUT` | 22 | J1 / 22 | `PWR_BUT` |
| `nRPIBOOT` | 23 | J1 / 23 | `nRPIBOOT` |
| `VBAT` | 76 | J1 / 76 | `VBAT_RTC` |
| `GPIO_VREF` | 78 | J1 / 78 | `+3V3_CM5` |
| CM5 3V3 | 84, 86 | J1 / 84, 86 | `+3V3_CM5` |
| `USB_OTG_ID` | 101 | J2 / 1 | `GND` |
