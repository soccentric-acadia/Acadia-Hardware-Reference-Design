# Acadia rev-A — Design Review Issue Log

Review of the four rev-A documents in this folder:

| File | Role |
|---|---|
| `soccentric-acadia.md` | Feature specification (what the product must be) |
| `soccentric-acadia-EE-KiCad.md` | EE build order (schematic → CM release) |
| `soccentric-acadia-ME-FreeCAD.md` | ME build order (enclosure → build house) |
| `soccentric-acadia-interface.yaml` | EE/ME geometry contract, "single source of truth" |

**Method.** Every table/claim in the four files was cross-checked against the other three,
and the ⚠ items and all CM5-interface claims were checked against
*Raspberry Pi Compute Module 5 Datasheet*, RP-008180-DS (CM5 DS), plus the vendor datasheets
for ISOW7741 and SP339E. Arithmetic checks (opening web widths, engagement lengths, power
budget, AO range, thermal area) are shown inline so they can be re-derived.

**Severity**

| Code | Meaning |
|---|---|
| **P0** | Design does not work, or a safety/reliability rule is broken. Fix before schematic capture. |
| **P1** | Contract violation, unbuildable feature, or a cross-document contradiction that will make the EE and ME builds disagree. |
| **P2** | Correctness/hygiene issue; will cost rework or a failed gate but is recoverable. |
| **P3** | Nit / documentation. |

**Headline.** 70 issues: 11 P0, 31 P1, 20 P2, 8 P3. The most serious are all *omissions*: three
mandatory CM5 pins (GPIO_VREF, USB_OTG_ID, EEPROM_nWP) are not connected anywhere in the
EE pack, one UART is mapped to the wrong CM5 pins, and two analog/isolation circuits cannot
produce their specified output.

---

## 1. P0 — blocking

### ISS-001 · CM5 `GPIO_VREF` (pin 78) is never connected
**Where** EE §7.1 (CM5 signal table), §8.3, whole document — no mention of `GPIO_VREF`.
**What** CM5 DS §4.2 pin 78: *"GPIO_VREF — Must be connected to CM5_3.3V (pins 84/86) for 3.3 V
GPIO0‑27 … this pin can't be floating or connected to ground."* It is the supply of the
whole 28-pin GPIO bank. The reference schematic drives it, but §8.3 says the CM5 B-side sheet is
"reference, modified", and the modification list does not mention GPIO_VREF, so the stripped
sheet may leave it open.
**Impact** GPIO bank unpowered/undefined → nothing on RP1 works (RS‑485, CAN, SPI, I²C1, fan,
LEDs, RP2040 link).
**Fix** Add `GPIO_VREF → +3V3_CM5` to §7.1, add it to the sheet 8.3 checklist, add a net-class
entry (it carries up to the GPIO bank load) and a test point.

### ISS-002 · CM5 `USB_OTG_ID` (pin 101) is not driven — internal USB hub will not enumerate
**Where** EE §7.5 (USB topology) — the whole tree (LTE, 802.15.4, RP2040 USB, J_XUSB) hangs off
USB2514B, whose upstream is the CM5 USB2 OTG port.
**What** CM5 DS §2.4.2/§4.2: `USB_OTG_ID` *"when grounded, CM5 becomes a USB host but the correct
OS driver must also be used"*, and *"For fixed-role use, tie the USB_OTG_ID pin to ground."*
It is internally pulled up, so left floating the CM5 stays a device and the hub never sees a host.
**Impact** LTE, Zigbee/Thread radio, RP2040 programming-over-USB and the internal USB header all
dead. Also breaks the §18.2 production test rows for LTE/802.15.4.
**Fix** Tie `USB_OTG_ID` to GND (fixed host role) and record it in §7.1 + `pinout.yaml`.
Verify against the CM5IO reference, which does the same.

### ISS-003 · CM5 boot-EEPROM write-protect (`EEPROM_nWP`, pin 20) is not implemented
**Where** Spec §2 "Boot control → nRPIBOOT, EEPROM write-protect → DIP switch + jumper";
EE §7.1 only wires GPIO6 to the *carrier* AT24C32E `/WP`.
**What** These are two different things. CM5 DS §3.1: *"the EEPROM_nWP pin must be low before
power-up"* for write-protection, and pin 20 is internally pulled up. Nothing in the EE pack drives
CM5 pin 20 (SW_CFG is documented only as "force USB service mode / spare"), and nothing in the
YAML models a second switch.
**Impact** Unmet spec requirement; field units can have their bootloader EEPROM overwritten.
**Fix** Add CM5 `EEPROM_nWP` → SW_CFG pole 2 (or a dedicated jumper) with a pull-up, update §7.1,
§9 pinout, the YAML (`SW_CFG` is not even in the YAML) and the ME opening list if it must be
externally operable.

### ISS-004 · CM5 debug/ID bus: `GPIO0/1` usage is wrong on three counts
**Where** EE §7.1 row 0/1 (`PICO_UART_TX/RX`, "`/dev/ttyAMA2`, 115200, `dtoverlay=uart2`"),
§7.2, spec §5.
**Findings** (CM5 DS Table 1 and §2.6.2, pins 35/36 = `ID_SC`/`ID_SD` = RP1 GPIO1/GPIO0):

1. GPIO0/1 are **UART1** (alt 2: `UART1_TX`/`UART1_RX`), not UART2. UART2 is on GPIO4/5.
   So `dtoverlay=uart2` puts the port on **GPIO4/5**, and GPIO0/1 would be `/dev/ttyAMA1`.
   The board manifest/contract value `ttyAMA2` cannot land on GPIO0/1.
2. Using GPIO4/5 instead is also impossible here: GPIO4 = `PICO_SWDIO` and GPIO5 = `LED_STATUS`
   in the same document. So the contract as written has **no legal pin pair** for a `ttyAMA2` Pico link.
3. GPIO0/1 are the HAT-ID I²C bus at boot. CM5 DS §2.6.2: *"When using these pins as GPIO pins,
   add `force_eeprom_read=0` to config.txt."* The EE pack never states this; the firmware will
   probe an EEPROM on the RP2040's UART pins at every boot.
**Fix** Choose one: (a) keep GPIO0/1 and change the contract to `ttyAMA1` (`dtoverlay=uart1`), or
(b) move the Pico link to a free pair. Either way add `force_eeprom_read=0`, and log a
`docs/contract-change-proposal.md` entry for `ttyAMA2`.

### ISS-005 · Both isolators run in an explicitly non-recommended configuration
**Where** EE §6.1 (`+5V_ISO_SER/CAN ← ISOW7741 isolated output, 5.0 V`), §8.10; primary side is
`+3V3_SYS` per §6.1.
**What** ISOW7741 DS Rev. C, Table 9‑2 (Supply Configuration Function Table), footnote (1):
*"VDD = 3.3 V, MODE shorted to VISOOUT (essentially VISOOUT = 5 V) is **not the recommended mode
of operation**."* The supported combinations are 5 V→5 V (110 mA), 5 V→3.3 V (140 mA) and
3.3 V→3.3 V (60 mA). The design asks 3.3 V→5 V, and then budgets "≈100 mA" (§6.1), which is the
5 V→5 V number.
**Impact** Isolated rail may not start, may be low, or may be limited to an unspecified current.
SP339E (with its ±15 V charge pump) plus TCAN1044V load the SER rail; a sagging isolated 5 V
takes down the fieldbus ports.
**Fix** Power both `ISOW7741` `VDD` pins from `+5V_SYS` (5 V→5 V, 110 mA, the recommended mode)
and re-derive the +5V_SYS budget; or move the isolated side to 3.3 V→3.3 V and accept 60 mA
(needs 3.3 V-capable transceivers). Also state `VISOIN↔VISOOUT` ferrite + `GND2↔GISOIN` link,
`EN/FLT` handling and the 4 mm secondary-side copper keep-out (ISOW DS §12.1) in §8.10.

### ISS-006 · RS-485/232 mode select cannot work with one GPIO, and the termination design fights the transceiver
**Where** EE §7.1 rows 23/24 (`SER_MODE`, `SER_DE`), §8.10 ("termination 120 Ω (pole 1) + bias
680 Ω/680 Ω (pole 2)"), YAML `SW_TERM`.
**What** SP339E DS pin description: mode is selected by **MODE1:MODE0** — `00` loopback,
`01` RS‑232, `10` RS‑485 half duplex, `11` RS‑485/422 full duplex. Two bits, and the two
required codes are `01` and `10`, i.e. complementary — a single GPIO cannot generate both.
Worse:
* `TERM` (pin 17) is a **dedicated pin that switches the internal 120 Ω** in and out ("Enabling and
  disabling the RS-485/422 termination resistor … with a single pin. No external switching
  components are required"). §8.10 adds an external 120 Ω on SW_TERM pole 1 as well → 60 Ω in RS‑485.
* The part has *enhanced failsafe* and the DS states *"No external biasing resistors are required"*.
  The 680 Ω/680 Ω bias in §8.10 is redundant and loads the bus (and must be off in RS‑232 mode).
* `SLEW` (pin 11) and `ENABLE` (pin 19) are unassigned — `ENABLE` floating/low puts the part in
  shutdown (its internal pull-down is only 330 kΩ).
* The 3 forward channels of `ISOW7741 #2` are already consumed by `SER_TXD`, `SER_MODE`, `SER_DE`,
  so there is no spare channel for the second mode bit.
**Impact** Mode switching is impossible as specified; RS‑485 would be double-terminated and
over-biased; the transceiver may sit in shutdown.
**Fix** Allocate 2 GPIOs (MODE0/MODE1) plus `SER_DE`, or add a single inverter so one GPIO gives
`01`/`10`, and route `TERM`, `SLEW`, `ENABLE` to the EC or to straps. Drop the external 120 Ω,
bias network and CMC from §8.10, or move termination/bias entirely to the DIP. Update the
contract, §7.1, §8.10, §9, YAML `SW_TERM` description and the silkscreen legend.

### ISS-007 · Analog outputs cannot reach 10 V
**Where** EE §8.12 ("MCP4728 + OPA2192, gain 2.5"), BOM `U_AOAMP` ("gain 2.5"), §18.2
("AO ×2 … 0.5 V / 5 V / 10 V, ±0.5 % FS"), spec §3 ("Analog outputs ×2, 0–10 V").
**What** `MCP4728` is powered from `+3V3_AON` (§6.1, §7.3), so its full scale is V<sub>DD</sub>
= 3.30 V. 3.30 V × 2.5 = **8.25 V**, not 10 V. The production test row demands 10 V.
**Fix** Either raise the DAC reference (feed the MCP4728 from `AVDD_5V` and use gain 2.0, giving
10.0 V — check the MCP4728's V<sub>DD</sub> max and the I²C level compatibility with the 3.3 V EC
bus), or keep 3.3 V and use gain 3.03, or specify 0–8 V. Then correct spec §3, §8.12, the BOM and
the test limits.

### ISS-008 · Power sequencing allows `+3V3_SYS` parts to drive unpowered CM5 pins
**Where** EE §6.3, §7.1, §6.1; rule in §6.3: *"no IC may be driven through its I/O pins while its
supply is off"*.
**What** Sequencing is `+3V3_AON → +5V_SYS → PG_5V → +3V3_SYS → CM5 → +3V3_CM5`. Everything on
`+3V3_SYS` therefore comes up **before** the CM5's own 3.3 V, and these nets drive CM5 inputs:
`SPI0_MISO` from MCP2515 and TPM, `CAN_INT` (pull-up to `+3V3_SYS`, §7.1 row 25), TPM `MISO`,
`J_EXP` pins 1/7/9/11, and `PICO_UART_*` from the always-on RP2040.
CM5 DS §4.2.1: *"Don't apply reverse voltage on any pin. This means that when CM5 is powered-down
or off, there must be no external voltage applied to any pin, otherwise CM5 might not power up
again."* §3.1: *"No pins should be powered before the 5 V rail is active."*
**Impact** Latent latch-up / no-boot condition, exactly the failure the doc says it is avoiding;
D9's "FET-isolated CM5 control lines" pattern is only applied to GLOBAL_EN/PWR_BUT/nRPIBOOT/RUN,
not to the data pins.
**Fix** Power MCP2515, TPM, EEPROM and RTC from `+3V3_CM5` where the current allows (D12), or put
Ioff/level-shift buffers on every `+3V3_SYS→CM5` input, or re-sequence so `+3V3_SYS` follows
`+3V3_CM5`. Document the chosen scheme in §6.3 with a per-net table.

### ISS-009 · Duplicate RTC on the same I²C bus at the same address
**Where** EE D7, §7.3 (`RV-3028` at 0x52 on CM5 I²C1); spec §2 ("RTC … on-module RTC, external
battery input").
**What** CM5 DS §1.3/§2.12.2: the module has an **integrated RTC powered from `VBAT` (pin 76)**.
That RTC is on I²C1 and reports at 0x52 (documented behaviour on CM5 carrier boards: "`dtparam=rtc=off`
disables the CM5's own RTC, which otherwise interferes", Kontron Pi‑Tron CM5 docs). The design adds an
RV-3028-C7 at 0x52 on the same bus. Spec §2 says the on-module RTC is the one to use, while D7 says
"external RTC" and the contract's `has_rtc` is satisfied either way.
**Impact** Two devices answer at 0x52 → bus contention / driver bind failure; the design also pays
twice for RTC hold-up.
**Fix** Pick one. Recommended: drop `U_RTC` and wire `BT1` to CM5 `VBAT` (spec §2 as written); the
CM5's I²C1 0x52 is then the RTC. If the external part is kept, it must move to a different address
(the RV‑3028 is fixed at 0x52) or a different bus, add `dtparam=rtc=off` to bring-up, and D7 must be
corrected.

### ISS-010 · Fan header has two drivers and cannot be turned off
**Where** EE §7.1 (`FAN_PWM` = GPIO12 via 1 kΩ; and "`FAN_PWM`/`FAN_TACHO` dedicated CM5 pins →
J_FAN via DNP 0 Ω"), BOM `J_FAN` (+5V_SYS).
**What** Two 3.3 V outputs are wired to the same J_FAN PWM line (one through 1 kΩ, one through a
0 Ω that may be fitted) → contention when the 0 Ω is populated. Separately, CM5 DS §2.11: `Fan_PWM`
is **open-drain**, and *"If the fan is powered from a 5 V supply, the fan might still continue to run
after power supply shutdown … turn off the supply to the fan simultaneously … you could use an
open-collector buffer (such as a 74LVC1G07) powered from 5 V"*. The design powers the fan from
`+5V_SYS`, which by D10 is **fail-on**, so the fan can never be stopped; and a 5 V-pulled-up fan PWM
input fed from a 3.3 V RP1 GPIO is a level/over-voltage hazard; `FAN_TACH` from a 5 V tach into
GPIO13 is likewise not 5 V tolerant.
**Impact** Fan runs whenever the board is powered (and spins during power-down), possible GPIO stress.
**Fix** Delete one of the two PWM sources (make GPIO12 the only driver, or the dedicated pin the only
driver — not both). Add a 5 V open-drain buffer for PWM and a divider/level-shifter for TACH. Move the
fan supply to a switchable rail (e.g. `+5V_FIELD` or a dedicated load switch) so it can be turned off
at shutdown, per CM5 DS §2.11.

### ISS-011 · The YAML does not carry CM5/M.2 mounting-hole coordinates, so neither gate can pass
**Where** YAML `internal_parts` (`U_CM5` "4x M2.5 standoffs per CM5 mechanical drawing ⚠",
`J_M2` "standoffs: per footprint", `J_LTE` no standoff), EE §10/§C gate 7, ME §9.
**What** The document declares itself the single source of truth for "mounting holes", but the only
holes with coordinates are H1/H2. CM5 M2.5 holes (CM5 DS: 55 × 40 module, holes inset 3.5 mm →
(3.5,3.5), (51.5,3.5), (3.5,36.5), (51.5,36.5) in module coordinates) and the M.2 2230/2242/2280
standoffs are unmodelled. `tools/check_placement.py` and the ME fit check cannot verify them, and the
3D STEP/FreeCAD model cannot place standoffs.
**Fix** Add `standoffs`/`mounting_holes` blocks with X/Y, drill, pad and net (GND) for the CM5 (4×Ø2.7)
and for each M.2 length; reference them from EE §10 and ME §7.

---

## 2. P1 — contract / feature contradictions

### ISS-012 · The 40-pin Pi-compatible header is required by the spec and deleted by the EE
Spec §2: *"GPIO | 28 × 3.3 V GPIO via RP1 | **40-pin Pi-compatible header** | 2×20 header"*, and
spec §1 "Design goal: Route out every interface CM5 exposes". EE §8 explicitly **removes** the
reference 40-pin header `J8`, and the BOM has no 2×20 header. Worse, §7.1/§7.2 allocate all 28
RP1 GPIOs plus the RP2040's 30, so there is no spare GPIO to build one. No deviation is logged.
**Fix** Either (a) add the 40-pin header and free the GPIOs it needs (many of the "new" pins are
optional — I²S, SWD-from-CM5), or (b) delete the requirement from spec §2 and log the deviation with
the feature loss. Do not leave both statements in the pack: the EE/ME "build packs win" override rule
(§A.2) currently produces a board that fails the spec it is built from.

### ISS-013 · Qwiic/STEMMA and LoRaWAN are specified but do not exist
* Spec §2 I²C row: connector = "**Qwiic/STEMMA**" — no Qwiic/STEMMA connector in the BOM, YAML, §9
  pinout or §12 placement. `J_EXP` is not it.
* Spec §3: "**LoRaWAN (optional)** SX1302 concentrator on mPCIe/SPI" — absent from the architecture
  (§4), BOM (§5.1), variants (§1.2) and §8. The design has no mPCIe slot.
**Fix** Add both to the BOM/variants and the YAML, or remove both from the spec and record the
deviation (per §A.3 "do not remove a feature … log it").

### ISS-014 · microSD for Lite builds is specified, then excluded by "no Lite SKU"
Spec §0 and §2 promise a microSD socket "used only with Lite modules (DNP in production)". EE §8
strips `microSD (J7, U18, R13, C5)`; §2 says "No Lite SKU"; §7.1 sets `SD/SDIO pins → NC`.
Consistent with CM5 DS §2.7 (SDIO is CM5Lite-only), but the spec row and the §0 status table are now
wrong.
**Fix** Fix spec §0/§2 to say "SD interface not brought out (eMMC-only SKUs)" and delete the socket.

### ISS-015 · CM5 JTAG: the spec's claim is false, and J_JTAG has no possible source
Spec §0: *"ARM JTAG on BCM2712 GPIO alternate functions to a 10-pin Cortex debug header"*.
EE §2 correctly notes BCM2712 JTAG is not on the GPIOs. CM5 DS Appendix A confirms the SoC JTAG is
reachable **only as test points on the module** (`SOC_TCK/TMS/TDI/TDO/TRST`, TP48–TP52) — they are
not on either 100-pin connector, so a carrier-board 10-pin header cannot be connected.
The YAML still places `J_JTAG` at (48, 70) and the ME models it.
**Fix** Delete spec §0's JTAG claim and `J_JTAG` from the YAML/ME/BOM (or keep the footprint as a
documented DNP no-connect and say so). Log the deviation; RP2040 SWD is the only usable debug port.
Note spec §0 also claims "RP1 not exposed" without saying what *is* exposed — rewrite the row.

### ISS-016 · Audio: spec says codec + 3.5 mm jack, EE builds a speaker amp and header
Spec §2: "I2S/PCM → **Audio codec (line out, mic in) → 3.5 mm**". EE: `MAX98357A` mono class‑D amp +
`J_SPK` (BTL speaker, "do not ground either side"), `ICS-43434` mic, and in the **STD** variant both
are DNP, so STD has no audio at all. No codec, no line out, no 3.5 mm jack anywhere.
**Fix** Decide: either spec = "speaker output only (FULL)" and update spec §2/§3, or add the codec
and jack. Also note the `I2S_DIN` net has no load in STD (`ICS-43434` DNP) → floating input to the CM5,
which §D forbids; add a DNP pull-down or keep the mic fitted.

### ISS-017 · RTC and backup source: three documents, three answers
Spec §2 "on-module RTC + external battery / CR2032 **or supercap**"; spec §3 "**Supercap** RTC
hold-up — supercap in place of coin cell"; YAML `BT1` "CR2032 holder … (or supercap variant)";
EE `BT1` "Keystone 3034 (CR2032) — supercap 0.33 F **variant**". Also D7 adds a *second* RTC
(ISS-009). Pick one story and propagate it to all four files (and to the ME, which places the holder
on the bottom side at (30, 46) — see ISS-027).

### ISS-018 · Operating temperature: 0–70 °C vs 0–50 °C vs the CM5's real −20…+85 °C
Spec §4: "Temperature range **0–70 °C** commercial (CM5 limit) ⚠"; EE §3 and ME §1: "**0–50 °C**
ambient (fanless)"; CM5 DS §4.4: *"operating temperature range is from −20 °C to +85 °C
(non-condensing). Wireless RF performance is best within −20 °C to +75 °C."*
The ⚠ note is wrong *and* the three documents disagree, and the ME thermal rating on the label
(§8: "0–50 °C at typical load") is derived from the 50 °C figure.
**Fix** Set one rating (recommend 0–50 °C ambient for the enclosure, stated as an enclosure limit, not
a CM5 limit), correct spec §4, and make the label text in ME §8 quote the same number.

### ISS-019 · Hardware watchdog supervisor required by the spec, absent from the BOM
Spec §3: "Hardware watchdog … **External supervisor with GPIO kick**". The BOM has no
TPS3813/MAX6369-class part; the RP2040 is described as "the embedded controller" but nothing
supervises *it*, and §4/§6 never mention a watchdog.
**Fix** Add an external watchdog (with a kick GPIO from the RP2040 and a WDI-disable strap for
production test) or change spec §3 to "RP2040 internal watchdog + EC-supervised CM5" and log the
reduction.

### ISS-020 · IP20 cannot be met with the specified openings
ME §1/§3: IP20, *"Every opening rejects a 12.5 mm sphere"*. IEC 60529 IP2X uses a 12.5 mm sphere.
YAML openings that pass it: `J_USB3` 15.0 × **16.2** and `J_ETH` 16.2 × **13.8** — a Ø12.5 sphere
enters both. (The 9 mm-high terminal openings are fine.)
**Fix** Either declare IP20 "when all ports are mated" / use shutters or grommets on USB-A and RJ45,
or change the rating to IP2X-with-caps and update the label text in ME §3.

### ISS-021 · LED count is 19, the BOM and test spec say 24
YAML `leds:` contains 5 status + 8 DI + 4 relay + SER + CAN = **19**; ME §5.2 orders 5 × Ø3 + 14 × Ø2
= **19** light pipes (consistent). EE BOM `LED_*` qty = **24** and §18.2 says *"All 24 LEDs light"*.
**Fix** Change both to 19, and add the per-colour quantities (green/yellow/RGB) since the BOM row is
also missing the actual split.

### ISS-022 · `LED_SYS` is two different parts
YAML: "RGB, **SK6805-EC20 addressable** ⚠". EE §7.4: driven by TCA9534 #2 P0–P2 as a
**common-anode** RGB with 330/220/220 Ω to `+3V3_AON`; BOM lists "RGB Würth 150141M173100" (PLCC4,
not addressable) and no SK6805.
**Fix** Pick one and align YAML `meaning`, EE §7.4/§8.6, the BOM and the light-pipe note
(an addressable 2×2 mm part under a Ø3 pipe is also mechanically different).

### ISS-023 · Cable-shield return path contradicting itself in three places
* EE §6.4: *"The isolated domains (SER, CAN, DI) stay isolated from FE except their SHLD pins, which go
  to **FE** through 1 nF 2 kV each."*
* EE §9 pinout: `J_SER` pin 3 `SER_SHLD` → *"1 nF 2 kV + 1 MΩ to **GND_ISO_SER**"* (same for CAN).
* ME §3: *"connector shells and **cable shields return to chassis**"*.
**Impact** This decides whether the field-cable shield is inside or outside the isolation barrier —
an EMC *and* a safety decision (a shield tied to the isolated ground defeats the barrier and creates a
creepage path in the DIP/terminal zone).
**Fix** Choose one topology (recommended: shield → FE at the entry plate, 1 nF/2 kV parallel with
1 MΩ, i.e. §6.4/ME), then propagate to §9, YAML label text, the YAML creepage keep-outs and the
ME bonding-face list.

### ISS-024 · Bottom-side height limit (4.0 mm) contradicts the 8.0 mm cavity, and BT1 violates it
YAML: `pcb_bottom_z_in_enclosure: 8.0` but `bottom_side_max_component_height: **4.0**`.
`BT1` (Keystone 3034 + CR2032) is on the bottom side at (30, 46) and is ≈4.8–5.5 mm tall.
**Fix** Raise the limit to ~6.5 mm (leaving clearance to the 8.0 mm back wall) or move BT1 to the top
side; state the reason the 4.0 mm figure exists (the ribs are 8.0 mm, so it is not the binding
constraint).

### ISS-025 · Cover-screw count vs screw-port count
ME §4 `cover_screw_pitch`: "4 per side, evenly spaced" = **8**; §5.2 lists "Cover screws M3 × 6 …
**8**"; §7.5 "countersunk holes over the cover screw ports (**8**)". But §7.2 (profile) describes
*"**a** screw port at the top for the cover (C-shaped, bore `screwport_d`)"* per side wall — i.e. 2.
**Fix** Decide whether the cover fastens into a continuous C-channel along each side-wall top (then
say so, and the 8 screws slide anywhere) or into 8 discrete bores (then §7.2 must say 4 per side and
the profile drawing must show them).

### ISS-026 · End-plate openings: sub-0.5 mm webs, and the ME's own clearance rule makes some openings overlap
YAML `cutout_w` values, top edge: `J_SER` 4.0–19.0, `J_CAN` 19.5–34.5, `SW_TERM` 35.0–46.0,
`J_DI` 46.5–82.5, `J_RLY` 83.5–115.0 → webs of **0.50 / 0.50 / 0.50 / 1.00 mm**.
Bottom edge: `J_PWR` 3.35–19.85, `J_SVC` 20.3–29.7 → web **0.45 mm**.
ME §D requires "+0.30 mm **per side** around the connector body" (0.6 mm per opening), which turns
these into **−0.15 / −0.10 / −0.10 / −0.10 mm** — i.e. merged openings — and leaves only 0.40 mm
between `J_DI` and `J_RLY`. Note also §9.3's gate ("opening contains the connector body + `clr_metal`")
fails for `J_ETH` (16.2 mm opening vs a ~16 mm magjack body + 0.6) and is marginal for `J_USB3`,
`J_HDMI*`, `J_PWR`, `J_ANA`.
**Fix** Re-derive every `cutout_w`/`cutout_h` from the manufacturer panel-cut-out drawing plus
`clr_metal`, set a minimum web (e.g. ≥ 1.2 mm for 2 mm 5052), and re-space the connector X positions
in the YAML. Keep the EE (`check_placement`) and ME (`check_openings`) gates reading the same file.

### ISS-027 · Plug-overmould openings required by the ME contradict the YAML cut-outs
ME §6: "USB-C plug ≈ 12.4 × 6.5 mm → opening **13.0 × 7.0**; HDMI plug ≈ 21 × 11 mm → opening
**≥ 20.5 × 8.5** … because the receptacle face sits behind the 2 mm plate".
YAML: `J_SVC` cutout **9.4 × 3.6**, `J_HDMI0/1` cutout **15.6 × 6.6**. Ratio ≈ 1.4× and 1.3×
respectively. Two different mechanisms are being specified for the same hole.
**Fix** Reconcile: either the receptacle sits proud of the plate (then the receptacle-sized opening is
correct and ME §6 must be corrected), or the opening must clear the overmould (then the YAML numbers
are wrong and the ME will also collide with `SW_PWR`/`J_HDMI1`). Decide on the actual connector
standoff and write one rule with a drawing reference.

### ISS-028 · Antenna bulkheads: 11 mm pitch vs "≥ 11 mm" vs ⌀14 mm wrench clearance
YAML `ANT1..4` at x = 138, 149, 160, 171 (`z_center` 12.0). ME §3 says "≥ 11 mm apart" (exactly
11.0 — zero margin for the SMA nut ⌀≈10 mm plus tolerance) and ME §6 asks for "**wrench clearance
⌀14 mm**". A 14 mm wrench at 11 mm pitch cannot reach any of the four. `ANT4` at 171 with a ⌀14
envelope reaches 178, and the extrusion side-wall inner face is at 178.5. The bulkheads are also only
3.5 mm above the `J_DI`/`J_SER` opening tops (Z 21.1 vs 24.6), so the wrench clashes with the
terminal plugs.
**Fix** Re-space the antennas (or move 2 of them to the side wall / bottom plate), reduce the claim to
the actual nut A/F, and update the top-plate layout in the YAML + ME §7.6.

### ISS-029 · Thermal estimate is built on a load figure ~half the EE's own worst case
ME §8: "Typical internal dissipation ≈ 9 W → ΔT ≈ 16 K; **full load ≈ 25 W**".
EE §6.2: max input **~51.8 W**, of which the on-board loads (12 + 9.2 + 8.3 + 6.6 + 1.5 + 1.5 + 7 + 0.5)
= **46.6 W** is dissipated inside the box. The ME model therefore under-predicts full-load rise by
~2× (≈90 K rather than 45 K).
**Fix** Recompute §8 with the EE's 46.6 W worst case (and note that it is an unlikely simultaneous
max), then state honestly what the label can claim, or add a hardware power budget that caps the
enclosure load. Also state that the front cover → extrusion path is conduction through 8 M3 screws
and masked faces only, which the single-`h` model does not capture.

### ISS-030 · Copper keep-out at the side rails: three different rules
* YAML `side_rail_keepout`: "**no copper**, parts or courtyards within 3.5 mm of X = 0 and X = 180".
* EE §10: "no parts, no courtyards and **no outer-layer copper** … inner-layer planes pulled back
  ≥ **1.0 mm** from the board edge".
* EE §11.3 DRC: "copper-to-edge ≥ 0.5 mm (planes 1.0 mm)".
With the ME geometry (`inner_x_min` = 1.5, `slot_depth` = 2.5, `slot_w` = 1.90 vs a 1.6 ± 0.16 board),
inner copper at X = 1.0 is **inside** the metal slot with 0.07 mm of air at worst-case board
thickness. The 1.0 mm rule is unsafe; the 3.5 mm rule is what the metal actually requires.
**Fix** State one rule: outer copper ≥ 1.5 mm + 0.2 mm from the board edge along X only (Y edges keep
0.5 mm), inner planes ≥ 2.0 mm along X only, and encode it as a `side_rail` custom DRC rule.

### ISS-031 · Rib keep-out says "no bottom-side parts" but the H1/H2 pads are inside it
YAML `keepouts` rib 1: x 38.5–45.5, y 0–110, "no bottom-side parts". H1 is at (42, 36) with
`pad: 6.5` and `keepout_radius: 4.5` → 37.5–46.5. EE §10 fixes this in prose ("except the H1/H2
pads") but the YAML — the machine-readable contract — does not.
**Fix** Add an `except: [H1, H2]` (or split the keep-out into y-excluded windows) to both rib entries,
and state whether a plated pad may sit against the bare rib (it may, that is the FE bond).

### ISS-032 · `J_DBG` is the reference designator for two different connectors
BOM: "`J_DBG` | SWD + console | Tag-Connect TC2050-IDC-NL footprint **+ JST SM03B-SRSS-TB** |
footprint/SMD | **1+1**". EE §9 lists both pinouts under `J_DBG`. YAML `internal_parts` has one
`J_DBG` at (30, 62).
**Impact** Duplicate refdes breaks the BOM grouping, the pick-and-place file, the `check_placement`
match and the silkscreen.
**Fix** Split into `J_SWD` (TC2050) and `J_CON` (3-pin JST-SH), update BOM/§9/YAML/§15/ME.

### ISS-033 · Placement zones in EE §12 overlap each other and contradict the YAML
* "X 3.5–35, Y **12–40** | Power input and rails" **and** "X 20–100, Y **0–40** | Bottom-edge ports"
  overlap in X 20–35, Y 12–40.
* §12 puts `J_FAN` in "X 95–120, Y **14–30**" and `J_DSI` in the same zone, but the YAML puts
  `J_FAN` at (120, **64**) and `J_DSI` at (108, **35**).
* §12 puts `U_ZB` at (130, 33) inside the "Analog" zone (X 118–150, Y 12–44) — a 2.4 GHz radio
  inside the precision-analog/star-ground area that the same section says must be kept clean.
**Fix** Re-cut §12 so the zones are disjoint, take every YAML-pinned item as given, and move `U_ZB`
(and its U.FL feed) away from the ADS8688/shunt area.

### ISS-034 · Relay contact zone starts at y = 87 but the relay LEDs are at y = 85
YAML `keepouts` "Relay contact zone (SELV, **≥ 3 mm from logic**) y1 87"; `LED_R1..4` are SMD LEDs
(logic) at y = 85 → 2.0 mm. EE §8.11 requires "≥ 3 mm contact-to-logic spacing" as well.
**Fix** Move the R-LED row to y ≤ 84 or the zone to y ≥ 88, and encode the 3 mm as a YAML constraint
the placement checker can test.

### ISS-035 · High-speed limits are looser than the CM5 datasheet in three classes
| Interface | EE §13 | CM5 DS |
|---|---|---|
| PCIe intra-pair | ≤ 0.13 mm | ≤ 0.10 mm (§2.3.1) |
| USB 3 intra-pair | ≤ 0.13 mm | ≤ 0.10 mm (§2.4.1) |
| Ethernet MDI intra-pair | ≤ 0.25 mm | ≤ 0.15 mm (§2.2.1) |
(HDMI and MIPI are tighter than the DS and fine.)
**Fix** Tighten the table to the vendor numbers; `check_hs.py` then enforces the right limits.

### ISS-036 · PCIe AC-coupling note is backwards
EE §13: "AC caps on **TX near the CM5** (reference)". CM5 DS §2.3: *"CM5 includes on-board AC coupling
capacitors for the PCIe_**TX** signals. However, external AC coupling capacitors are required for
PCIe_**RX** signals, close to the driving source (the peripheral's TX)."* So the caps to specify are
the **RX** pair (220 nF, placed near the M.2 socket), not the TX pair.
**Fix** Correct §13/§8.2 and add the 220 nF RX caps near `J_M2` as an explicit checklist item.

### ISS-037 · Panelisation with mouse-bites on the X edges conflicts with the sliding PCB slots
EE §17 proposes "a 2-up panel with 8 mm rails on the X = 0 and X = 180 sides joined by **mouse-bites**".
The PCB's X edge strips slide into a 1.90 mm slot with 0.15 mm nominal side clearance. Mouse-bite
nubs/rough edges left on those edges will not seat (and will abrade the anodise). V-score has the same
problem (a chamfer on the sliding edge).
**Fix** Mandate 1-up / no panel, or move the breakout to the Y edges (blocked — connectors overhang
there), or specify a routed edge break + 0.3 mm chamfer on the X edges and update `slot_w`.

### ISS-038 · `MC 1,5/…-G` and `MSTBA …-G` are vertical headers; the layout needs right-angle
YAML `facing` for every edge connector is ±Y ("the direction the mating plug is inserted FROM"), and
the plugs exit through the top/bottom end plates. `MSTBA 2,5/3-G-5,08` and `MC 1,5/x-G-3,5/3,81`
are straight/vertical pin strips — their plug axes are **+Z** (through the front cover), not ±Y.
**Fix** Use the right-angle variants (`MSTBVA` / `MCV`-type) for `J_PWR`, `J_SER`, `J_CAN`, `J_DI`,
`J_RLY`, `J_ANA`, re-check the body overhang against `edge_connector_overhang_max: 1.5` and the
`z_center` heights in the YAML, and update the BOM MPNs.

### ISS-039 · `DF40HC(3.0)` alternate breaks the 6.5 mm module height budget
BOM `J1, J2`: alternate `DF40HC(3.0)-100DS-0.4V(51)` (3.0 mm stack). CM5 bare module is 4.7 mm
(CM5 DS §4.1.1; 4.6 mm PCB + SoC 2.2 mm), so 3.0 + 4.7 = **7.7 mm** > YAML
`height_above_pcb_max: 6.5` and > the ME's pedestal calculation basis.
**Fix** Delete that alternate or add "requires `height_above_pcb_max` = 8.0 and a shorter pedestal" and
verify the CM5's own connector series (CM5 uses Amphenol 10164227-1001A1RLF, 1.5 mm) is intermated by
the chosen Hirose part — confirm with both manufacturers before layout.

### ISS-040 · `U_EFU` MPN is a family, and the alternate needs parts that are not in the BOM
BOM: "TI **TPS16630 / TPS1663** family ⚠ | TI **TPS2663** ⚠". A primary cell must be one orderable
MPN. TPS2663 is an eFuse **controller** requiring an external N-channel FET plus sense/ILIM parts;
no FET appears in the BOM or on sheet 8.4. §4/§6.4/§8.4 name `TPS1663` inconsistently with the BOM.
**Fix** Pick one MPN; if the alternate needs an external FET, add it (and its `check_power.py` limit) or
drop the alternate.

### ISS-041 · `ISOW7741` package is wrong
BOM: "`U_ISO1, U_ISO2` … ISOW7741DWER … **SOIC-16 W**". TI DS §3 and the package drawing: ISOW7741 is
**DFM‑0020, 20‑pin SOIC wide body, 12.83 × 7.5 mm, 1.27 mm pitch**. There is no 16-pin option
(the 16-pin version is the ISOW7841 family, which is *not* pin compatible).
**Fix** Correct the package/footprint selection and the land pattern source; also add the missing
DS-mandated parts to sheet 8.10: ferrite beads `VISOOUT↔VISOIN` and `GND2↔GISOIN`, 10 µF/1 µF/10 nF
per rail, and the "no copper within 4 mm of pin 12/pin 11" keep-out (ISOW DS §12.1).

### ISS-042 · DIN-clip M4 screws into a 3.0 mm aluminium wall
ME §4 `din_clip_screw: M4`; §5.2 "Two M4 screws into the back wall"; §7.4 "DIN-clip M4 tapped holes on
the back face"; but `wall_back = 3.0`. ME §D's own rule is "tapped M3/M4 with **≥ 1.5 × D**
engagement" → M4 needs 6 mm. 3 mm of 6063‑T5 will strip.
**Fix** Either add bosses/local thickening to the profile (e.g. 8 mm pads at the clip holes,
which the extrusion can carry), or use M3 thread-forming screws, or use a clip with a nut plate.
Same audit applies to the cover/end-plate screws: M3 × 6 into a 5 mm wall gives ~3 mm of thread
(and H1/H2 give 6 − 1.6 = 4.4 mm through the PCB) — both under the 1.5 × D rule.

---

## 3. P2 — will fail a gate or cost rework

| ID | Issue | Fix |
|---|---|---|
| ISS-043 | **`slot_w` tolerance stack.** 1.90 slot vs 1.6 + 0.16 max board = 0.07 mm per side, not the 0.15 mm in ME §6. With anodise (10–15 µm/side) the slot closes further. | Raise `slot_w` to 2.0–2.05, or tighten `board_t` to ±0.10 (and note anodise thickness in `slot_w`). |
| ISS-044 | **Rib-to-PCB interface is a hard datum.** `rib_h` 8.00 ±0.05 = `pcb_z` 8.0, so the ribs set the PCB plane against a 0.15 mm slot clearance with no compliance. | Specify ribs at 7.85 +0/−0.05 (PCB rests on the slot, ribs just support) or add a 0.2 mm adhesive/compliant strip; give a tolerance chain in ME §6. |
| ISS-045 | **`endplate_gap` 0.1 mm** is the entire tolerance for connector overhang + sheet flatness + anodise on a 2 mm laser-cut plate. | Raise to 0.3 mm and absorb it in `ext_len`; the openings do not need to be tighter because the connector bodies stop behind the plate. |
| ISS-046 | **`J_SIM` access**: nano-SIM through a 14 × 2.2 mm slot in the top plate into a holder on the PCB top — the card must travel ~2–3 mm past the plate with only a 0.1 mm gap, and the holder needs a defined "insert to click" travel. | Add the holder's card travel to the ME model, model the SIM as a mating part in check 9.6, and add a `card_travel` field to the YAML. |
| ISS-047 | **`H1` y = 36.0 but `H2` y = 37.0.** Asymmetric rib holes with identical rib geometry is almost certainly a transcription error. | Confirm and set both (or document why). |
| ISS-048 | **ESD BOM row has no refdes/quantity**: "`ESD (USB3 / USB2 / HDMI / SIM)` | reference parts: TPD4EUSB30, TPD2EUSB30; TPD4E1U06; TPD1E10B06 | — | per ref |". `check_outputs.py` cannot validate it and the pick-and-place will not carry it. | Split into numbered rows with refdes, qty, package. |
| ISS-049 | **Missing BOM lines** for parts the sheets require: USB2514B 24 MHz crystal, USB2422 crystal ("per DS" only), SP339E charge-pump capacitors (4 × 0.1 µF + 1 µF), TPS61040 inductor/diode, SP339E `ENABLE`/`SLEW`/`TERM` straps, TPM `PIRQ`/reset, J_PWR common-mode choke, J_FAN level shifter (ISS-010), watchdog (ISS-019). | Add rows or explicitly declare "passives derived at capture" in §5.1 so phase‑2 verification has a complete list. |
| ISS-050 | **TPM has no interrupt/reset/`PP` handling.** §8.9/§7.4 give only SPI0 CE1; a TPM 2.0 (SLB9672) needs `PIRQ` for the Linux `tpm_tis_spi` device and typically a reset. | Allocate a GPIO or EC expander input for `TPM_PIRQ` (contract change), plus a reset strap. |
| ISS-051 | **SPI0 CE1 is shared by the TPM and `J_EXP`** (§7.1, §9 `J_EXP` pin 8). In FULL both may be fitted → two slaves on one chip-select. | Give the TPM CE1 and move `J_EXP` to CE2 (a free SPI0 CS per CM5 Table 2) or make them mutually exclusive in the BOM variants. |
| ISS-052 | **GPIO7 is used for the TPM but §7.1 calls TPM use "contract change"** while also marking the pin `C (reserved spare)`. D3 says the contract is obeyed *exactly*. | Pick one reading, and make sure `check_pin_map.py` and the FULL BOM agree. |
| ISS-053 | **`+5V_SYS` has no margin.** Recomputed from §6.2: CM5 12 + USB-A 9.2 + HDMI/display/fan/audio 7 + (LTE 6.6 + 1.5)/0.9 ≈ 9.0 + NVMe 8.3/0.9 ≈ 9.2 + AON 0.56 + FIELD 1.5 ⇒ **≈48.5 W ≈ 9.5 A at 5.1 V** on a 10 A buck. At 12 V input the input current is ≈4.8 A against the 5.0 A eFuse ILIM. | Raise the buck to 12–15 A or cap the USB-A port current in software, and record the derating in §6.2. |
| ISS-054 | **PoE has no hardware coordination.** 25.5 W PD vs a ~46 W worst case; §6.2 says "the hardware enforces nothing extra". A 12 V PoE input also means VIN_SYS ≈ 11.5 V, just above the 10.5 V UVLO. | Add a `POE_PRESENT`-driven hardware limit (disable `U_USBP1/2` EN and `+5V_FIELD` in hardware), or state the brown-out risk and add a PoE-input UVLO/hiccup spec. |
| ISS-055 | **Input transient rating.** TVS `SMBJ33CA` clamps at ≈53 V (at 5 A) while the eFuse OVP is 33 V ±3 %; `LM61495` V<sub>IN</sub> max is 36 V. Nothing in §3.3/§6.4 demonstrates the clamp arrives before the LM61495's abs-max, or that the OVP loop is fast enough for a ±1 kV surge. | Add a coordinated protection study (TVS clamp vs eFuse reaction vs IC abs-max) to §6.4/`docs/compliance.md`. |
| ISS-056 | **`AT24C32E` is not on the HAT-ID bus.** Spec §4 requires a "HAT-style ID EEPROM"; the design puts the board-ID EEPROM on CM5 I²C1 (GPIO2/3) at 0x50, while the HAT ID bus is `ID_SD/ID_SC` = GPIO0/1 (CM5 DS §2.6.2) — which this design uses for the Pico link. | Decide which mechanism provides the board ID and make spec §4, EE §7.1/§7.3, the `pinout.yaml` schema and the programming script agree. |
| ISS-057 | **`check_pinmap.py` vs `check_pin_map.py`** — two names for the same script appear in §G and §1.4. Phase‑4/§19 gates refer to "(repo)" vs "(you write it)". | Use one name in all four places. |
| ISS-058 | **`make build` from a clean clone vs git-ignored vendor 3D models.** A.3 forbids committing the CM5 models; A.4/phase 3 require "every footprint has a 3D model"; §19 requires `make build` to succeed from a clean clone. | Make the fetch script a prerequisite target of `make build`, and make `check_libs.py` tolerate a documented "fetched-model" list. |
| ISS-059 | **Phase‑3 gate "every footprint has a 3D model" is unachievable** for test points, fiducials, DNP mechanical placeholders and the module sockets. | Scope the gate to "every *component* footprint has a model or a documented exception". |
| ISS-060 | **`docs/requirements.md`, `docs/gates.md`, `docs/deviations.md`, `docs/value-provenance.md`, `docs/contract-change-proposal.md`, `docs/compliance.md`, `docs/toolchain.md`** are all mandatory in the body but absent from the A.4 deliverable list and from the §19 checklist. | Add them to A.4 and §19 so they are actually produced and reviewed. |
| ISS-061 | **`ICS-43434` lifecycle.** Microphone is EOL/discontinued at TDK InvenSense; the BOM row carries no ⚠ and no alternate. | Add an alternate (e.g. an in-production PDM/I²S MEMS mic) and verify stock at 2 distributors per phase 2. |
| ISS-062 | **`SP339E` lifecycle.** MaxLinear shows a Product Discontinuation Notice (2026) for the SP339E family; the BOM lists it as primary with `MAX3160E` as alternate — and the two have different pin counts/packages (40-QFN vs 20-SSOP) and different mode interfaces. | Record the PDN, and note that the alternate needs its own schematic (it is not a drop-in). |

---

## 4. P3 — documentation and hygiene

| ID | Issue |
|---|---|
| ISS-063 | Spec §2 lists `RTC … on-module RTC` **and** the EE adds an external one (ISS-009); spec §2 `Wireless` says "Optional" while §0 mandates a wireless SKU. |
| ISS-064 | Spec §0 example order code "8 GB/32 GB" vs EE "CM5104032" (4 GB/32 GB). Both are valid parts — pick one and use the correct code (8 GB/32 GB = `CM5108032`) in both files. |
| ISS-065 | YAML `light_pipe.diameter_channel_leds` note says "(3.5 mm pitch)" but the relay LEDs `LED_R1..4` are on a **7.5 mm** pitch (88/95.5/103/110.5). |
| ISS-066 | YAML `side_rail_keepout.top_side_height_limit: 0.0` / `bottom_side_height_limit: 0.0` — "0.0" is ambiguous (no parts at all vs zero height). Say "no components" explicitly and drop the numeric fields. |
| ISS-067 | EE §6.1 `VIN_SYS` row says "… AON buck, **INA226 shunt in series before it**" — "it" is ambiguous (before the eFuse?). §8.4 places it after. |
| ISS-068 | 24 V AC is explicitly unsupported (D2) but the YAML `J_PWR` label reads "24V DC + − FE" only, good; the ME label text and spec §3 should repeat "24 V AC not supported" since field installers will try it. |
| ISS-069 | EE §8.10 references "SP339E mode table copied into the sheet as a text note" — the mode table (00/01/10/11) needs to be written down in §7.1/§8.10 as well, because ISS-006 makes it a schematic-level decision. |
| ISS-070 | `docs/requirements.md` phase‑1 gate says "every row of sections 2–15 … has a requirement ID", but sections 16–19 (outputs, package, test, checklist) also contain requirements. |

---

## 5. Verified-against-datasheet results (the ⚠ items)

| Claim in the pack | Verdict | Source |
|---|---|---|
| CM5 has an integrated RTC with `VBAT` battery input | **True** — and it is on I²C1 at 0x52, so D7's external RV-3028 collides (ISS-009) | CM5 DS §1.3, §2.12.2, pin 76 |
| CM5 has a dedicated debug UART, `/dev/ttyAMA10`, 3-pin JST-SH `BM03B-SRSS-TB` | **True** | CM5 DS §2.8 |
| GPIO0/1 can be repurposed from `ID_SD/ID_SC` to GPIO | **True, but only with `force_eeprom_read=0`** and they are **UART1**, not UART2 (ISS-004) | CM5 DS §2.6.2, Table 1 |
| BCM2712 JTAG is not on the CM5 GPIOs | **True** — SoC JTAG exists only as module test points TP48–TP52; a carrier 10-pin header cannot reach it (ISS-015) | CM5 DS App. A.1 |
| 28 GPIO via RP1, 3.3 V, GPIO bank powered by `GPIO_VREF` | **True** — and `GPIO_VREF` is mandatory and missing (ISS-001) | CM5 DS §2.9, pin 78 |
| USB 2.0 OTG can be host or device; `USB_OTG_ID` grounds for host | **True** — and the pin is unassigned (ISS-002) | CM5 DS §2.4.2, pin 101 |
| eMMC write protection needs `EEPROM_nWP` low at power-up | **True** — not implemented (ISS-003) | CM5 DS §3.1, Table 3 |
| Fan: `Fan_PWM` open-drain, `Fan_Tacho` 1.8 kΩ pull-up to CM5_3V3, turn off the fan supply at shutdown | **True** — all three points violated (ISS-010) | CM5 DS §2.11 |
| PCIe Gen 2 x1; TX AC caps on-module, **RX** caps external | **True** — §13 says the opposite (ISS-036) | CM5 DS §2.3 |
| GbE PHY BCM54210PE on-module with IEEE 1588 | **True** | CM5 DS §2.2 |
| CM5 operating range | **−20…+85 °C**, not 0–70 °C (ISS-018) | CM5 DS §4.4 |
| CM5 stacking heights 1.5 mm (Amphenol 10164227-1001A1RLF) / 4.0 mm | **True** — module is 4.7 mm tall; the 3 mm Hirose alternate breaks the 6.5 mm budget (ISS-039) | CM5 DS §4.1.1 |
| ISOW7741 is a 20-pin SOIC-WB with a 3 fwd/1 rev channel set and a 5 V/5 V 110 mA isolated output | **True** — BOM package wrong (ISS-041); 3.3 V→5 V is a non-recommended mode (ISS-005) | ISOW774x DS Rev. C, §3, Table 9‑2, §7.10 |
| SP339E = 40-QFN, MODE1:MODE0 select, internal 120 Ω via `TERM`, built-in failsafe, no external bias needed | **True** — mode select and termination design are wrong (ISS-006) | SP339E DS Rev. 1.0.6, pin table, Fig. 1–4 |
| `K1–K4` G6D-1A-ASI contact rating derated to 3 A @ 30 V DC / 24 V AC | **Plausible** — verify against the Omron datasheet; the row carries a ⚠ | vendor |
| `U_AON` "LMR36006 (adjustable or fixed 3.3 V)", `L_5V` "compute from DS", `U_EFU` "TPS16630 / TPS1663 family" | **Not verifiable** — no single orderable MPN. Phase‑2 gate cannot pass on a family name | §A.3 |

---

## 6. Suggested order of work

1. **Decide the CM5 pin budget first** (ISS-001, -002, -003, -004, -012, -051, -056). Everything else
   downstream — contract change, `check_pin_map.py`, schematic capture — depends on it. Producing a
   `docs/contract-change-proposal.md` with the final GPIO table is the natural next artefact.
2. Fix the two circuits that cannot meet their own spec: the isolated rail (ISS-005) and the analog
   output range (ISS-007), then the RS‑485/232 front end (ISS-006).
3. Fix the sequencing/back-power table (ISS-008) and the RTC (ISS-009) before any schematic work.
4. Re-derive the YAML geometry from manufacturer drawings: opening widths and webs (ISS-026, -027),
   antenna pitch (ISS-028), side-rail copper rules (ISS-030), rib/slot tolerances (ISS-043–045).
5. Only then run the EE and ME gates, with `check_placement.py` / `check_openings.py` /
   `check_hs.py` reading the corrected YAML and the CM5 datasheet limits.

---

## 7. Resolution log (2026-12-08)

All 70 issues were dispositioned in the four rev-A documents. "EE" = `soccentric-acadia-EE-KiCad.md`, "ME" = `soccentric-acadia-ME-FreeCAD.md`, "YAML" = `soccentric-acadia-interface.yaml` (now schema 2), "Spec" = `soccentric-acadia.md`.

| ID | Disposition | Change |
|---|---|---|
| ISS-001 | Fixed | `GPIO_VREF` → `+3V3_CM5` (D13, §7.1, sheet 8.3 checklist, `PWR_3V3` class, `TP_GPIO_VREF`, bring-up step 6) |
| ISS-002 | Fixed | `USB_OTG_ID` → GND (D13, §7.1, §7.5); bring-up confirms rpiboot still works, with a documented fallback |
| ISS-003 | Fixed | `EEPROM_nWP` → SW_CFG pole 2 (ON = protected, production default); SW_CFG added to YAML, §9, §18.2 |
| ISS-004 | Fixed | Pico link stays on GPIO0/1 as UART1 `/dev/ttyAMA1`, `dtoverlay=uart1-pi5`, `force_eeprom_read=0`; contract-change entry `ttyAMA2 → ttyAMA1` (D4) |
| ISS-005 | Fixed | ISOW7741 VDD from `+5V_SYS` (5 V → 5 V, 110 mA); TXU0304 translators on side 1; ferrites, EN/fault, 4 mm keep-out (D15, §6.1, sheet 8.10, YAML keep-out) |
| ISS-006 | Fixed | Transceiver changed to LTC2870 (single-pin mode select, internal termination, fail-safe); SP339E kept only as alternate with an inverter; external 120 Ω/bias/CMC removed; mode table §7.1; SW_TERM split into SW_TSER/SW_TCAN |
| ISS-007 | Fixed | MCP4728 internal 2.048 V ref + OPA2192 gain ≈ 4.94 → 10.1 V FS (D16, BOM, §8.12, §18.2) |
| ISS-008 | Fixed | D12 + per-net back-power table in §6.3; MCP2515, TPM, EEPROM, mic, translators and buffers on `+3V3_CM5`; Ioff buffer/bus switch on the RP2040 lines |
| ISS-009 | Fixed | RV-3028 removed; CM5 on-module RTC; BT1 → CM5 VBAT (D7) |
| ISS-010 | Fixed | GPIO12 is the only PWM driver via 74LVC1G07; dedicated fan pins NC; tach pull-up to `+3V3_CM5`; switched `+5V_FAN` enabled by `+3V3_CM5` (D19) |
| ISS-011 | Fixed | YAML `standoffs` block: CM5 ×4 (Ø2.7, GND), M.2 M-key 2230/2242/2280, M.2 B-key 3042; EE §10 / check_placement compare footprint-derived holes |
| ISS-012 | Deviation logged | 40-pin header not provided (all 28 GPIOs used); spec §2 rewritten; EE §1.6; `J_EXP` + `J_QWIIC` instead |
| ISS-013 | Partly fixed / deviation | Qwiic added (`J_QWIIC`, BOM, YAML, §9); LoRaWAN moved off-board (USB concentrator), EE §1.6, spec §3 |
| ISS-014 | Fixed | Spec §0/§2: SD not brought out |
| ISS-015 | Fixed | Spec claim removed; `J_JTAG` deleted from BOM/YAML/ME; deviation EE §1.6 |
| ISS-016 | Fixed / deviation | Spec = speaker amp + mic (FULL); `I2S_DIN` 100 kΩ pull-down always fitted |
| ISS-017 | Fixed | One story: CM5 RTC + CR2032 on VBAT, no supercap (deviation) — spec, EE, YAML |
| ISS-018 | Fixed | 0–50 °C ambient (enclosure limit) in spec, EE §3, ME §1/§8 and label; CM5 −20…+85 °C quoted |
| ISS-019 | Fixed | TPS3431 watchdog on the RP2040 + EC supervision of Linux (D18, BOM, §7.2, §18) |
| ISS-020 | Fixed | IP20 justified by receptacle bodies 2.3 mm behind every opening; model sphere check added (ME §1, §3, check 9) |
| ISS-021 | Fixed | 19 LEDs with colour split in BOM, YAML and §18.2 |
| ISS-022 | Fixed | LED_SYS = common-anode PLCC4 Würth 150141M173100 everywhere |
| ISS-023 | Fixed | Shields → FE via 1 nF 2 kV ∥ 1 MΩ (D17, §6.4, §9, YAML desc, ME §3) |
| ISS-024 | Fixed | Bottom height limit 6.5 mm; BT1 5.5 mm and moved off the rib (24, 48) |
| ISS-025 | Fixed | One continuous C-channel per side-wall top, 4 screws per side (ME §4, §5.1, §7.2) |
| ISS-026 | Fixed | All edge connectors re-spaced; `opening_rule` with clearance; every web ≥ 1.6 mm after clearance; ME check 10 |
| ISS-027 | Fixed | One rule: plug envelope for USB-C/HDMI, receptacle cut-out otherwise; YAML cut-outs updated (12.4 × 6.5, 20.5 × 8.5) |
| ISS-028 | Fixed | Antennas in two staggered rows (14 mm pitch, diagonal ≥ 14 mm), nut A/F 8 mm, Ø13 tool envelope |
| ISS-029 | Fixed | ME §8 recomputed with the EE worst case (≈ 33 W internal), allowed-dissipation curve, joint path called out |
| ISS-030 | Fixed | One rule: courtyards 3.5 mm, outer copper 1.7 mm, inner 2.0 mm on X edges only; `side_rail` DRC rule |
| ISS-031 | Fixed | Ribs milled to pads at Y 27–47; YAML keep-outs carry `except: [H1/H2]` |
| ISS-032 | Fixed | `J_DBG` split into `J_SWD` (TC2050) and `J_CON` (JST-SH) in BOM, §9, YAML, ME |
| ISS-033 | Fixed | §12 rewritten with disjoint zones; U_ZB moved to (124, 31) outside the analog zone with a via fence |
| ISS-034 | Fixed | LED row at y 84, relay zone y ≥ 87 with `min_distance_to_logic: 3.0` |
| ISS-035 | Fixed | PCIe / USB 3 ≤ 0.10 mm, MDI ≤ 0.15 mm |
| ISS-036 | Fixed | 220 nF on PCIe RX± near `J_M2` (`C_PCIERX`), TX caps on module |
| ISS-037 | Fixed | 1-up, no panel; X edges routed smooth (D20, §17, YAML) |
| ISS-038 | **Not accepted** | Phoenix MSTBA / MC are the right-angle (angled) headers; MSTBVA / MCV are the vertical ones (Phoenix/RS listing for MSTBA 2,5/3-G-5,08, order no. 1757255: "right angle"). Parts kept; BOM/YAML now say "right-angle" and forbid the V versions |
| ISS-039 | Fixed | DF40HC(3.0) alternate deleted; intermating check noted |
| ISS-040 | Fixed | eFuse = TPS16630RGER single MPN, ILIM 6 A; TPS2663 alternate dropped |
| ISS-041 | Fixed | ISOW7741DFMR, SOIC-20 wide (DFM0020); DS support parts added |
| ISS-042 | Fixed | 6.5 mm DIN boss band; M3 × 8 screws everywhere; ME check 11 (≥ 1.5 × D) |
| ISS-043 | Fixed | `slot_w` 2.05 after anodise; board ±0.10 |
| ISS-044 | Fixed | Rib pads are the datum, tolerance chain written (ME `rib_h`) |
| ISS-045 | Fixed | `endplate_gap` 0.3 |
| ISS-046 | Fixed | YAML `card_travel`, `latched_card_proud_of_plate`; SIM modelled as mating part |
| ISS-047 | Fixed | H1 and H2 both at y 37 |
| ISS-048 | Fixed | ESD rows split with refdes/qty |
| ISS-049 | Fixed | Missing ICs/crystals/inductors/CMC/watchdog/translators added; "passives derived at capture" stated |
| ISS-050 | Fixed | TPM RST via TCA9534 #2 P7 FET; PIRQ to TP, polling driver |
| ISS-051 | Fixed | CE1 to the TPM (FULL) or `J_EXP` via `R_EXPCS` (STD), never both |
| ISS-052 | Fixed | GPIO7 keeps its contract CE1 function; the TPM is a new consumer in the proposal |
| ISS-053 | Fixed | Second buck `+5V_USB` (LM61460 6 A); budget table with margins; eFuse ILIM 6 A |
| ISS-054 | Fixed | `POE_PRESENT` switches `+5V_USB` off in hardware; PoE software limit and UVLO note |
| ISS-055 | Fixed | 3 kW TVS and coordinated surge study requirement in §6.4 / `docs/compliance.md` |
| ISS-056 | Fixed | Board ID = AT24C32E on I²C1 in HAT EEPROM format, read by Acadia-OS; spec §4 aligned |
| ISS-057 | Fixed | One name `check_pin_map.py` (common block in every pack + §1.4) |
| ISS-058 | Fixed | `make build` depends on `make fetch-models` (common block, all packs) |
| ISS-059 | Fixed | 3D gate scoped to component footprints + exceptions list (common block, all packs) |
| ISS-060 | Fixed | docs/* records added to A.4 (all packs) and §19 |
| ISS-061 | Fixed | ICS-43434 marked EOL; Knowles SPH0645LM4H-1 alternate |
| ISS-062 | Fixed | SP339E PDN recorded; primary moved to LTC2870; alternate needs its own sheet variant |
| ISS-063 | Fixed | Spec: one RTC; wireless mandatory |
| ISS-064 | Fixed | CM5108032 in spec and EE |
| ISS-065 | Fixed | Light-pipe pitch note (3.5 / 7.62 mm) |
| ISS-066 | Fixed | `components: none` + explicit widths; numeric height fields removed |
| ISS-067 | Fixed | INA226 shunt "after the eFuse, before the VIN_SYS bulk" |
| ISS-068 | Fixed | "24 V AC not supported" on YAML label, ME rating label, spec §3 |
| ISS-069 | Fixed | Mode table in §7.1 (copied to sheet 8.10) |
| ISS-070 | Fixed | Phase-1 gate covers sections 1–19 (all packs) |

**Open verification items** (⚠, for the EE/ME agents in phase 2): LTC2870 pin functions and polarity of the mode pin; TXU0304 channel split; SN74CB3T3306 / TPS3431 variants; `+3V3_CM5` current limit; rpiboot behaviour with `USB_OTG_ID` grounded; M.2 card contact-edge Y and standoff offsets; SMA nut A/F; USB-C/HDMI plug-envelope survey.
