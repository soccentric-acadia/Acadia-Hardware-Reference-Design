# Acadia rev-A — Bring-up (first articles)

1. Visual/AOI/X-ray; resistance to GND on every rail > 100 Ω.
2. 24 V / 0.3 A bench supply, no CM5: `+3V3_AON` = 3.30 V ±2 %; RP2040 enumerates
   over `J_SWD` (fit `J_WDDIS` shunt first); flash EC test firmware; remove the
   shunt and confirm TPS3431 resets the EC when kicking stops.
3. `+5V_SYS` and `+5V_USB` = 5.10 V ±2 %, ripple < 50 mVpp; `+3V3_SYS` 3.30 V ±3 %;
   `EC_5V_OFF` turns both 5 V rails off; forcing `POE_PRESENT` turns `+5V_USB` off
   only. With no CM5 fitted, measure < 0.1 V on every CM5 connector pin
   (back-power check, EE §6.3).
4. Electronic load `+5V_SYS` 8 A for 10 min: buck case < 90 °C at 25 °C ambient.
5. eFuse: OVP trips at 33 V ±1 V; ILIM 6 A ±10 %; reverse 30 V → no current.
6. Fit CM5: `GPIO_VREF` = 3.3 V; flash eMMC via rpiboot (SW_SVC); boot; console on
   J_SVC and J_CON; `lsusb` shows USB2514B + four devices; boot-EEPROM write fails
   with SW_CFG pole 2 ON and succeeds OFF; Pico link answers on `/dev/ttyAMA1`;
   `i2cdetect -y 1` shows 0x50 and 0x52 only once.
7. Interface tests (test-spec §18.2), thermal soak 60 min at 40 °C in the
   enclosure: `vcgencmd get_throttled` = 0x0.
8. Pre-compliance: emissions scan, ESD ±8 kV contact, EFT, surge.

## Zone fill / routing note
Before fabrication: open `Acadia.kicad_pcb` in KiCad, run **Edit → Fill All Zones**
and the signal autorouter, then re-run DRC. The headless pcbnew build used here
cannot fill zones (D-04), so production Gerbers must be re-plotted after that step.
