# Acadia rev-A — Programming and provisioning

## CM5 eMMC (production image)
1. Hold SW_SVC at power-on (or assert `nRPIBOOT` from the EC) and connect J_SVC.
2. On the programming host: `sudo rpiboot -d <bootcode-dir>` mounts the eMMC as
   USB mass storage. Write the signed production image with `rpi-imager` or `dd`,
   then verify the SHA-256 recorded in the factory DB.
3. Set the EEPROM boot order (`BOOT_ORDER=0xf416`) with `rpi-eeprom-config`.
4. SW_CFG pole 2 ON before shipping (boot-EEPROM write-protected).
5. `dtoverlay=uart1-pi5`, `force_eeprom_read=0` in `config.txt` for the Pico link
   on `/dev/ttyAMA1`.

## RP2040 EC
- Production EC firmware is flashed over `J_SWD` (Tag-Connect TC2050) with
  OpenOCD, or over the ROM USB bootloader (CM5 asserts `PICO_BOOTSEL`, pulses
  `PICO_RESET`). Verify the firmware SHA after flashing.
- Production units: remove `J_WDDIS` shunt and confirm TPS3431 resets the EC
  when kicks stop.

## 802.15.4 module
- Flash over `J_ZBSWD` (TC2030) or USB DFU; the module enumerates on USB2514B
  port 2.

## Credentials
- Generate a unique device keypair at test; store the private key in the TPM
  (FULL) or the eMMC secure partition (STD); record the public key in the
  factory DB.
- The carrier board-ID EEPROM is written in HAT format at 0x50 with product,
  revision, serial and variant; GPIO6 is driven low during programming and the
  WP strap restored afterwards.
