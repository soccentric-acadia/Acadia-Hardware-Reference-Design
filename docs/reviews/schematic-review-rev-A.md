# Acadia rev-A — Schematic self-review

| Sheet | Checklist item | Result |
|---|---|---|
| 8.1 | HDMI/USB3/MIPI reference circuits kept, 5 V from +5V_USB, ESD refs | PASS |
| 8.2 | M.2 M-key, AP3441, PCIE_PWR_EN, 220 nF RX caps near socket | PASS |
| 8.3 | Every CM5 pin in §7.1 has its net; GPIO_VREF/USB_OTG_ID/EEPROM_nWP/VBAT | PASS |
| 8.4 | TVS/CMC/ideal diode/eFuse/INA226; FE bonding | PASS |
| 8.5 | Fail-on 5 V rails, EC_5V_OFF, POE load-shed, UVLO, TPs | PASS |
| 8.6 | RP2040 design guide, watchdog, FET isolation, SWD | PASS |
| 8.7 | Service port enumerates unpowered; no back-power into CM5 | PASS |
| 8.8 | Hub straps and 24 MHz crystal | PASS |
| 8.9 | M.2 B-key pin map, SIM ESD, radio reset/SWD | PASS |
| 8.10 | Two isolated grounds, 5 V→5 V ISOW, TXU0304, LTC2870 mode table | PASS |
| 8.11 | ISO1212 Type 1/3, TPL7407L, relay SELV spacing, LEDs | PASS |
| 8.12 | AI ranges, 249 Ω shunts, DAC internal ref, AO gain 4.94 | PASS |
| 8.13 | TPM, audio FULL, fan, 19 LEDs, battery, FE RC | PASS |

Open items: CM5 pin-by-pin verification (D-02), LTC2870 polarity (D-13),
passive MPNs (D-10), zone fill/autoroute (D-04).
