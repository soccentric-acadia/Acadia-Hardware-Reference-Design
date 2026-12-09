# Acadia rev-A — Datasheet register

| Part / family | Document | Used for |
|---|---|---|
| Raspberry Pi CM5 | CM5 Datasheet RP-008180-DS | pin map, power, PCIe/USB/HDMI, RTC, fan, debug UART |
| CM5 IO Board rev 2 | RP-008099 reference design | HDMI, Ethernet, USB3, M.2, MIPI, CM5 power circuits |
| RP2040 | RP2040 datasheet + hardware design guide | QSPI, crystal, core supply, USB |
| W25Q32JV | Winbond W25Q32JV DS | EC flash |
| TPS3431 | TI TPS3431 DS | watchdog timeout/disable |
| LM61495 / LM61460 | TI DS + WEBENCH | 5 V bucks, FB/UVLO/inductor |
| LMR36006 | TI DS | always-on 3.3 V |
| AP3441 | Diodes DS | 3.3 V system / M.2 rails |
| TPS16630 | TI DS | eFuse OVP/ILIM/dV/dt |
| LM74700 + CSD18543Q3A | TI DS | ideal diode / reverse block |
| INA226 / TMP1075 / TCA9534 | TI DS | power monitor, temperature, expanders |
| ISOW7741 | TI DS Rev. C, Table 9-2, §12.1 | isolated 5 V→5 V, ferrites, 4 mm keep-out |
| TXU0304 | TI DS | 3.3 V ↔ 5 V translation, Ioff |
| LTC2870 | ADI DS | RS-485/RS-232 mode, termination, fail-safe |
| TCAN1044V | TI DS | isolated CAN transceiver |
| MCP2515 | Microchip DS | classic CAN controller + 16 MHz crystal |
| ISO1212 | TI DS | IEC 61131-2 Type 1/3 digital inputs |
| ADS8688 | TI DS | 8-ch 16-bit ADC, input ranges |
| MCP4728 | Microchip DS | 4-ch DAC, internal 2.048 V reference |
| OPA2192 | TI DS | 0–10 V analog output stage |
| DS2484 | ADI DS | 1-Wire bridge |
| SLB9672 | Infineon DS | SPI TPM 2.0 |
| MAX98357A / ICS-43434 | ADI / TDK DS | I²S audio (FULL) |
| USB2514B / USB2422 / CP2102N | Microchip / Silicon Labs DS | USB hub, service hub, console |
| AT24C32E | Microchip DS | board-ID EEPROM |
| TPS22918 / TPS61040 | TI DS | field/fan load switches, +15 V boost |
| TPD4EUSB30 / TPD2EUSB30 / TPD4E05U06 / TPD1E10B06 | TI DS | ESD arrays |

## Open ⚠ verification
- CM5 DS Table 1 pin-by-pin (preliminary map, D-02).
- LTC2870 pin functions / mode polarity (D-13).
- CM5 `+3V3_CM5` output current limit.
- M.2 card contact-edge Y / standoff offsets.
- SMA nut A/F, USB-C/HDMI plug envelopes (ME).
- Passive MPNs and distributor stock (D-10).

Vendor models are fetched into `lib/vendor-3d/` (git-ignored). Component
footprints without a redistributable model are listed in `lib/3d-exceptions.txt`.
