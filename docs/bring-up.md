# Acadia Bring-Up Checklist

Work through this list in order on every new board revision. Record the
board serial, revision and the measured values in the bring-up log (or the
GitHub issue for the revision). Stop at the first failure.

Board: Acadia rev-___  Serial: ________  Date: ________  By: ________

## 0. Visual inspection (unpowered)

- [ ] Correct revision silkscreen; no missing, rotated or bridged parts
- [ ] Polarised parts (diodes, electrolytics, tantalums, connectors) oriented
- [ ] Resistance from each rail to GND measured, no shorts (record below)

| Rail | Expected to GND | Measured |
|---|---|---|
| VIN | TBD | |
| TBD | TBD | |

## 1. Power rails

Use a current-limited bench supply. Start low (e.g. 100 mA) and raise.

- [ ] Idle input current at power-on within expected range (TBD mA)
- [ ] Each rail at its nominal voltage, within tolerance
- [ ] Power-up sequence and timing match the SoC / PMIC datasheet
- [ ] Ripple on each rail measured with a short ground spring
- [ ] No part noticeably hot after 5 minutes (thermal camera or finger test)

| Rail | Nominal | Tolerance | Measured | Ripple (mVpp) | Sequence order |
|---|---|---|---|---|---|
| TBD | TBD | TBD | | | |

## 2. Clocks

- [ ] Main SoC crystal / oscillator running at the right frequency (TBD MHz)
- [ ] RTC 32.768 kHz crystal running (if fitted)
- [ ] Any PLL reference or peripheral clock (Ethernet, USB, audio) present
- [ ] Probe with a low-capacitance probe; note frequency and amplitude

## 3. Reset and boot

- [ ] Reset line releases after power is good
- [ ] Boot-mode straps read as intended (record strap values)
- [ ] Debug UART prints boot ROM / bootloader output (see `pinout.yaml`, J2)
- [ ] JTAG / SWD probe connects and reads the SoC ID
- [ ] Recovery / serial-download boot mode works
- [ ] Boots from the primary boot medium (eMMC / SD / flash: TBD)

## 4. Interfaces

Add one section per interface on the board. For each: does it enumerate,
does it pass data, and does it meet speed / signal-integrity expectations.

- [ ] Debug UART: TX and RX at the expected baud rate
- [ ] Memory: DDR training passes; memory test runs clean (TBD size)
- [ ] Storage: eMMC / SD read and write
- [ ] USB: enumerates as host / device at the expected speed
- [ ] Ethernet: link up at expected speed; ping and throughput test
- [ ] I2C: every expected device answers at its address (list them)
- [ ] SPI / QSPI: flash ID reads correctly
- [ ] GPIO: each user LED / button / GPIO header pin toggles and reads
- [ ] Display / camera / audio: (TBD, if fitted)
- [ ] Wireless: (TBD, if fitted)

## 5. Mechanical fit

- [ ] Board fits the printed enclosure (`output/enclosure/`) without force
- [ ] Mounting holes line up with the screw bosses
- [ ] Connectors reachable; lid closes

## 6. Sign-off

- [ ] All failures have an issue filed against this revision
- [ ] Measured values copied into the revision's release notes
