# Acadia rev-A — Production test specification

Each unit is tested on a bed-of-nails fixture (`output/assembly/testpoints.csv`)
plus a CM5/SSD/LTE/radio fixture. Results are stored per serial in
`production/rev-A/test-records/`.

| Test | Method | Pass |
|---|---|---|
| Rails | Fixture DMM on TPs | ±3 % (±2 % for +5V_SYS, +3V3_AON) |
| EC flash + self-test | SWD flash; EC reports over UART | SHA match; all EC I²C devices ACK |
| CM5 eMMC image | rpiboot + production image, SHA verify | Pass |
| Board-ID EEPROM | Drive GPIO6 low, write HAT image, restore WP; SW_CFG pole 2 ON | Read-back match |
| Unique credentials | Device keypair in TPM (FULL) or eMMC secure partition | Public key in factory DB |
| Ethernet | 1000BASE-T link, iperf3 10 s | ≥ 900 Mbit/s |
| USB-A ×2 | USB3 loopback/drive | SuperSpeed both ports |
| HDMI ×2 | EDID read from fixture dongle | Pass |
| NVMe | Fixture M.2 SSD, fio 10 s | ≥ 380 MB/s read |
| RS-485 / RS-232 | Loopback both modes, 115200, 1 kB; TERM ON measures 120 Ω ±10 % | 0 errors |
| CAN | Fixture node, 500 kbit/s, 100 frames | 0 errors; STB works |
| DI ×8 | 24 V / 0 V per input | Correct state; 5 V reads 0 |
| Relays ×4 | Contact continuity | Closes/opens; LED follows |
| AI ×4 | 5.000 V and 12.00 mA | ±0.2 % FS after calibration |
| AO ×2 | 1 kΩ load: 0.5 / 5 / 10.0 V | ±0.5 % FS; code 4095 ≥ 10.0 V |
| 1-Wire | DS18B20 fixture | Read ROM ID |
| RTC | Set, remove power 10 s (BT1 fitted), read back | Δ ≤ 1 s |
| LTE (FULL) | Module enumerates, IMEI, SIM detected | Pass |
| 802.15.4 | Module enumerates; flash production firmware | Pass |
| Wi-Fi/BT | Scan fixture AP / BLE beacon | RSSI > −60 dBm |
| LEDs | Camera/operator | All 19 light (11 green, 7 yellow, RGB) |
| Buttons | Fixture plunger | EC sees PWR; SW_SVC asserts nRPIBOOT |
| Watchdog | EC stops kicking | TPS3431 resets EC within 1.6 s ±20 %; EC power-cycles CM5 after 3 missed heartbeats |
| Fan | Fixture fan on J_FAN | Tach reads; fan stops within 1 s of CM5 shutdown |
| Power | Idle input current at 24 V | < 0.6 A |
