# Acadia rev-A — Compliance and protection

## Safety
- All circuits are SELV/ES1. Input is 12–30 V DC from a Class 2 / LPS / PS2 supply.
- Relay contacts are SELV only: ≤ 30 V DC / 24 V AC, 3 A; mains switching is forbidden.
- Isolation barriers: RS-485/RS-232 and CAN use ISOW7741 (≥ 2.5 kV rms rated);
  creepage ≥ 3.0 mm, clearance ≥ 2.0 mm on every layer, no plane under the isolators.
- Two isolated grounds (`GND_ISO_SER`, `GND_ISO_CAN`) plus DI field grounds
  (`COMA`, `COMB`) have no connection to FE or GND. Shields return to FE through
  1 nF 2 kV ∥ 1 MΩ at the terminal (EE D17).
- Enclosure is bonded: J_PWR pin 3 (FE) → H1 → masked rib/end-plate/cover faces.

## EMC targets
- EN 55032 / CISPR 32 Class B, FCC Part 15 Subpart B Class B, ICES-003.
- EN 55035 and EN 61000-6-2 immunity; EN IEC 63044-5-2/-5-3 for HBES/BACS.
- ESD ±8 kV contact / ±15 kV air on every external connector; EFT ±2 kV power,
  ±1 kV field lines; surge ±1 kV line-to-earth on 24 V and field lines.
- Radio: pre-certified CM5 wireless, LTE M.2 module and 802.15.4 module; antenna
  gain limits recorded with each module grant.

## Input surge coordination (EE §6.4)
| Stage | Part | Rating / clamp |
|---|---|---|
| TVS | SMDJ33CA (3 kW) | V_RWM 33 V, V_C ≤ 53.3 V at I_PP |
| Reverse block | LM74700 + CSD18543Q3A | 65 V controller, 60 V FET |
| eFuse | TPS16630 | OVP 33 V ±3 %, ILIM 6 A |
| 5 V bucks | LM61495 / LM61460 | 36 V abs max |
| AON buck | LMR36006 | 60 V abs max |

The TVS clamp (≤ 53.3 V) is below the 60 V FET and 65 V controller ratings and
above the 36 V buck abs max; the eFuse OVP must trip before the 5 V bucks see
> 36 V. This is a **paper study**; the first prototype must be surge-tested per
IEC 61000-4-5 (±1 kV line-to-earth, 42 Ω; ±0.5 kV line-to-line, 2 Ω) and the
result recorded here.

## Cybersecurity
- TPM 2.0 footprint (FULL, SLB9672 on SPI0 CE1), secure-boot capable CM5,
  boot-EEPROM write-protect (SW_CFG pole 2 ON in production).
- Unique device credentials provisioned at test; debug interfaces documented
  and lockable (RP2040 SWD, CM5 console, nRF SWD).

## Materials / environment
- RoHS 3 (EU 2015/863), REACH SVHC, WEEE marking, conflict-minerals declaration.
- PCB UL 94 V-0, Tg ≥ 170 °C, ENIG finish.
- Operating 0–50 °C ambient (enclosure limit), storage −40…85 °C, 5–95 % RH.
- Full sustained load derates above 25 °C (ME thermal report).

## Open compliance tests
Radiated/conducted emissions scan, ESD, EFT, surge, thermal soak, and the
pre-compliance review are first-article tasks (see `docs/bring-up.md`).
