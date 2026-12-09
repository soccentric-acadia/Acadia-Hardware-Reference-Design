# Acadia: Reference Design Feature Specification

| Item | Value |
|---|---|
| Org | `soccentric-acadia` |
| Compute | Raspberry Pi Compute Module 5 (CM5), Broadcom BCM2712 |
| What we build | Custom carrier board for the CM5 |
| Target industry | Building automation / IoT |
| Lead application | Smart-building gateway: BMS, HVAC and energy monitoring with a local web dashboard |
| Design goal | Route out every CM5 interface the pin-map contract leaves usable, then add the building-automation I/O the industry expects |

> **Rev-A decisions are fixed in `soccentric-acadia-EE-KiCad.md` §1.3 (D1–D20) and `soccentric-acadia-interface.yaml`.** This spec was re-aligned with the build packs after the third-party review (`issues.md`). Each feature reduction is logged in EE §1.6 and goes to `docs/deviations.md`.
>
> CM5 figures were checked against *Raspberry Pi Compute Module 5 Datasheet* RP-008180-DS. Re-check every row against the current revision before schematic capture.

---

## 0. Mandatory baseline (applies to every SoCcentric board)

Every reference design must have a JTAG/SWD debug port, a programming interface, a debug UART for terminal access, NVMe SSD support wherever the SoC/SoM has PCIe, and eMMC wherever possible. The design uses **production-grade** modules and chips only (no dev-kit-only parts), so the reference design is as close to a shippable product as possible.

| Requirement | Status | Implementation |
|---|---|---|
| Production part | Yes | Raspberry Pi CM5 **with eMMC and wireless**, reference SKU **CM5108032** (8 GB RAM / 32 GB eMMC / wireless); every eMMC + wireless SKU must work. Lite SKUs are not supported |
| JTAG / SWD debug | Partly (deviation) | BCM2712 JTAG exists only as test points on the CM5 module (TP48–TP52), not on the 100-pin connectors, so a carrier cannot reach it. The debug port on the board is the **RP2040 SWD** (Tag-Connect `J_SWD`, and driven from CM5 GPIO4/16 by OpenOCD). The CM5 is debugged through its console and the kernel debugger |
| Programming interface | Yes | USB-C service port + nRPIBOOT (SW_SVC button or EC): `rpiboot` mounts eMMC as USB mass storage for flashing; boot EEPROM updated with `rpi-eeprom` and write-protected by `EEPROM_nWP` (SW_CFG pole 2) |
| Debug UART (terminal access) | Yes | Dedicated CM5 debug UART (`/dev/ttyAMA10`) → CP2102N on the USB-C service port, plus `J_CON` 3-pin JST-SH (Pi debug-probe pinout) |
| NVMe SSD | Yes | M.2 M-key 2230/2242/2280 on PCIe Gen 2 x1; NVMe boot enabled in the EEPROM boot order |
| eMMC | Yes, on module | 16/32/64 GB eMMC on CM5. The SD interface is not brought out (it only exists on CM5 Lite) |

---

## 1. Module capabilities

| Block | CM5 capability |
|---|---|
| CPU | 4× Arm Cortex-A76 @ 2.4 GHz |
| GPU | VideoCore VII, OpenGL ES 3.1, Vulkan 1.2 |
| Video | 4Kp60 HEVC decode (no hardware encoder) |
| RAM | 2 / 4 / 8 / 16 GB LPDDR4X (on module) |
| Storage | 16 / 32 / 64 GB eMMC on module (Lite not used) |
| Wireless | Dual-band Wi-Fi 5 + Bluetooth 5.0 on module (mandatory on this board), U.FL to an external antenna |
| RTC | On-module RTC (I²C1, 0x52) with `VBAT` battery input |
| I/O controller | RP1 southbridge (on module) |
| Connectors | 2× 100-pin high-density board-to-board |
| Supply | Single 5 V input (fed from the carrier's 5 V / 10 A buck) |
| Operating temperature (module) | −20 to +85 °C (CM5 DS); the **product** rating is set by the enclosure, see §4 |

## 2. Peripherals

| Interface | CM5 provides | Carrier implementation | Connector |
|---|---|---|---|
| Gigabit Ethernet | 1× (PHY on module, IEEE 1588 capable) | Magnetics + RJ45; PoE+ PD front end on FULL | RJ45 with LEDs |
| PCIe | 1× Gen 2 x1 | M.2 M-key 2230/2242/2280 for NVMe | M.2 M-key |
| USB 3.0 | 2× | 2× USB-A 3.0 host | USB-A stacked |
| USB 2.0 OTG | 1× | Fixed host role (`USB_OTG_ID` grounded) feeding a 4-port hub (LTE, 802.15.4 radio, RP2040, internal header); rpiboot through a USB switch to the service USB-C | USB-C service, internal JST-GH |
| HDMI | 2× HDMI 2.0, 4Kp60 | 2× full-size HDMI | HDMI-A ×2 |
| MIPI CSI/DSI | 2× 4-lane | 1× 22-pin camera + 1× 22-pin display connector | 22-pin FPC ×2 |
| GPIO | 28 × 3.3 V GPIO via RP1 | All 28 are used by the pin-map contract and the board functions. **No 40-pin header** (deviation, EE §1.6); internal `J_EXP` 2×8 (I²C1, SPI0, power) and `J_QWIIC` instead | 2×8 header, Qwiic |
| UART | UART0, UART1 on GPIO + debug UART | Debug UART on USB-C (CP2102N) + `J_CON`; UART0 → isolated RS-485/232 port; UART1 (GPIO0/1, `/dev/ttyAMA1`) = Pico link to the RP2040 | JST-SH, terminals |
| I²C | I²C1 on GPIO2/3 | CM5 RTC (on module), board-ID EEPROM (HAT EEPROM format), Qwiic/STEMMA QT connector | Qwiic (internal) |
| SPI | SPI0 | MCP2515 CAN (CE0) + TPM (CE1, FULL) or `J_EXP` (CE1, STD); the ADC lives on the RP2040 | internal |
| I²S | 1× | MAX98357A mono class-D speaker amplifier + I²S MEMS mic (FULL only); no codec or 3.5 mm jack (deviation) | speaker header |
| PWM / fan | GPIO12/13 (contract `cooling_fan`) | 4-pin PWM fan header with a switched 5 V supply, open-drain PWM buffer | 4-pin fan |
| SD / SDIO | Lite only | Not brought out | — |
| RTC | On-module RTC, `VBAT` input | CR2032 coin cell on `VBAT` (primary cell, CM5 charging disabled) | coin cell |
| Power button | PWR_BUT input | Tactile switch on the bottom end plate via the RP2040 EC | tactile |
| Status LEDs | Activity and power LED signals | 19 LEDs under light pipes in the front cover | — |
| Boot control | nRPIBOOT, `EEPROM_nWP` | Service button, internal SW_CFG DIP (pole 1 USB service mode, pole 2 boot-EEPROM write-protect) | DIP |
| Wi-Fi/BT antenna | U.FL on module | U.FL to RP-SMA bulkhead on the top end plate | RP-SMA |

## 3. Industry features (building automation)

| Feature | Why it matters | Implementation |
|---|---|---|
| RS-485 / RS-232 ×1, isolated | Modbus RTU and BACnet MS/TP field buses | One isolated port on UART0 (`/dev/ttyAMA0`), mode chosen by software (`SER_MODE`); transceiver-internal switchable 120 Ω termination and slew limit (SW_TSER); built-in fail-safe, no external bias |
| CAN ×1 (classic), isolated | Lighting, access control, HVAC devices | MCP2515 on SPI0 CE0 + isolated transceiver, as the pin-map contract requires (`fd: false`); switchable split termination (SW_TCAN); CAN FD is a rev-B contract change |
| Digital inputs ×8, 24 V isolated | Alarm contacts, occupancy, door state | IEC 61131-2 Type 1/3 isolated inputs (ISO1212) read by the RP2040 (two commons) |
| Relay outputs ×4 | Fans, dampers, lighting circuits (SELV only) | Relays driven by the RP2040; outputs held off until Linux enables `+5V_FIELD` |
| Analog inputs ×4, 0–10 V / 4–20 mA | Temperature, pressure, flow sensors | ADS8688 on the RP2040's SPI1; mode per channel by I²C expander |
| Analog outputs ×2, 0–10 V | Valve and damper actuators | MCP4728 (internal 2.048 V reference) + OPA2192 stage (gain ≈ 4.94) from `+15V_AO`, 0–10.1 V into ≥ 1 kΩ |
| 1-Wire | DS18B20-type temperature probes | DS2484 bridge on the EC I²C bus |
| Zigbee / Thread / Matter radio | Wireless sensors in buildings | nRF52840 module on USB, external antenna |
| LoRaWAN | Long-range sensors in large buildings | **Not on the rev-A board** (deviation, EE §1.6): use a USB LoRaWAN concentrator on a USB-A port or `J_XUSB`; on-board SX1302 is a rev-B item |
| LTE Cat-4 (optional) | Backup WAN for remote sites | M.2 B-key on USB 2.0 + nano-SIM (module fitted on FULL) |
| PoE+ powered device (FULL variant) | Single-cable install | 802.3at PD module, diode-ORed with the DC input; on PoE the hardware switches off the USB-A/HDMI/display/fan 5 V rail |
| 12–30 V DC input (24 V nominal, SELV/Class 2) | Standard building control supply | eFuse (OVP 33 V, ILIM 6 A), reverse-polarity ideal diode, 3 kW TVS. **24 V AC is not supported**: use a DIN 24 V DC PSU (stated on the label and in the manual) |
| TPM 2.0 | Secure identity for cloud BMS | SLB9672 on SPI0 CE1 (FULL) |
| Hardware watchdog | Unattended 24/7 operation | TPS3431 external watchdog supervises the RP2040 EC; the EC supervises Linux over the Pico link and power-cycles the CM5 on a missed heartbeat; BCM2712 internal watchdog also enabled |
| RTC hold-up | Keeps schedules across power loss | CR2032 on the CM5 `VBAT` (≥ 5 years). The supercap option is dropped (deviation: days of hold-up only) |
| DIN-rail mounting | Standard panel install | Aluminium extrusion enclosure (heatsink), DIN clip + keyhole wall mount, pluggable right-angle terminals on the top and bottom end plates, external antennas |

## 4. Board-level essentials

| Item | Requirement |
|---|---|
| Power tree | 12–30 V DC (or PoE on FULL) → eFuse → `+5V_SYS` 10 A fail-on buck (CM5, 3.3 V rails, field) + `+5V_USB` 6 A buck (USB-A, HDMI 5 V, display, fan, audio); always-on 3.3 V for the RP2040; isolated rails for the fieldbus ports |
| Protection | ESD on all external ports, TVS on field I/O, eFuse on the input, current-limited switches on USB and display power |
| Debug | CM5 debug UART on the USB-C service port (CP2102N) + `J_CON`; RP2040 SWD on `J_SWD` and from the CM5; rail test points |
| Board ID | Carrier-ID EEPROM (AT24C32E) on I²C1 at 0x50 in Raspberry Pi HAT EEPROM format, read by Acadia-OS (not by the CM5 firmware; GPIO0/1 are the Pico link, so `force_eeprom_read=0`) |
| Thermal | Enclosure is the heatsink (CM5 pedestal); fan header for the optional fan kit |
| Temperature range | **0–50 °C ambient (enclosure limit)**; storage −40 to 85 °C; full sustained load derates above 25 °C (ME §8) |
| Compliance targets | CE / UKCA / FCC Class B, EN 61000-6-2 immunity, EN 62368-1, IEC 60730-1 / UL 916, RED + EN 18031-1 |

## 5. Resolved for rev A
- PoE+: PD module on the FULL variant only, ORed with the DC input; hardware load-shed of `+5V_USB` on PoE.
- Pin budget: the CM5 keeps the pin-map contract; the Pico link moves from `ttyAMA2` to `ttyAMA1` (GPIO0/1 are UART1) via `docs/contract-change-proposal.md`. DI, relays, AI, AO and 1-Wire live on the RP2040.
- RTC: on-module CM5 RTC only (the external RV-3028 was removed: same address 0x52 on the same bus).
- JTAG on the CM5, 40-pin header, codec + 3.5 mm audio, LoRaWAN on board, microSD and supercap RTC are not on rev A (EE §1.6).
- Zigbee/Thread module fitted on all variants.
- Full design: `soccentric-acadia-EE-KiCad.md`, `soccentric-acadia-ME-FreeCAD.md`, `soccentric-acadia-interface.yaml`; review resolution in `issues.md` (Resolution log).
