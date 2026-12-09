# Acadia rev-A enclosure — thermal estimate

Scope: natural convection + radiation from the outside, one-dimensional
conduction from the CM5 SoC through the thermal pad and the machined cover
pedestal into the extrusion, and the cover→extrusion bolted joint in between.
This is a hand estimate with clearly stated assumptions; the prototype test in
the last section is what closes the requirement (ME §8, ISS-029).

## 1. Heat sources and the worst case

From `soccentric-acadia-interface.yaml` (`heat_sources`) and EE §6.2:

| Source | ref | typical W | max W |
|---|---|---|---|
| CM5 (BCM2712 + RP1 + LPDDR4X + eMMC) | U_CM5 | 6.0 | 12.0 |
| 5 V / 10 A buck | U_5V | 0.6 | 1.8 |
| 5 V / 6 A USB buck | U_5VUSB | 0.1 | 1.0 |
| NVMe (M.2 M-key, 2280) | J_M2 | 2.0 | 8.3 |
| LTE (M.2 B-key, 3042, average) | U_LTE | 0.5 | 2.5 |
| 4 relay coils | K1_K4 | 0.8 | 0.8 |
| Other (isolators, PHY, LDOs, LEDs, radio) | — | ≈1.5 | ≈6.0 |
| **Total inside the box** | | **≈11.5 W** | **≈32.4 W** |

EE §6.2 gives the input side as 56 W worst case, of which ≈46.6 W are on-board
electrical loads; USB-A and display power (≈14 W) leaves the enclosure in the
cables, so the **internal worst case is ≈33 W** (CPU, NVMe and LTE all at peak
simultaneously — an unlikely coincidence, used only as the design bound).

## 2. External surface and the convection/radiation coefficient

External area of the six manufactured parts (187.0 × 117.6 × 43.6 mm box):

| Face | Area |
|---|---|
| Front (cover) + back | 2 × 187.0 × 117.6 = 43 982 mm² |
| Left + right side walls | 2 × 43.6 × 117.6 = 10 255 mm² |
| Top + bottom end plates | 2 × 187.0 × 43.6 = 16 306 mm² |
| **Total** | **70 543 mm² = 0.0705 m²** |

The back face is partly shielded by the DIN rail / mounting wall; taking 60 %
effective on that face gives A_eff ≈ 0.062 m². Using the ME §8 value of
h = 8 W/m²·K (natural convection 4–5 + radiation with ε ≈ 0.85 at 50–80 °C,
7–8 W/m²K, with the usual 20–30 % margin for a closed cabinet):

    G = h · A = 8 × 0.0705 = 0.564 W/K      (design value 0.55 W/K, ±30 %)

## 3. Case temperature

ΔT = P / G, case = ambient + ΔT:

| Internal dissipation | ΔT | Case at 25 °C amb | Case at 50 °C amb |
|---|---|---|---|
| 9 W (typical light load) | 16 K | 41 °C | 66 °C |
| 11 W (allowed at 50 °C) | 20 K | 45 °C | 70 °C |
| 17.6 W | 32 K | 57 °C | 82 °C |
| 24.8 W (allowed at 25 °C) | 45 K | 70 °C | 95 °C |
| **33 W (EE worst case)** | **60 K** | 85 °C | **110 °C** |

Allowed internal dissipation for a 70 °C case limit:
`P = G · (70 − T_amb)` → **11.0 W at 50 °C, 17.6 W at 38 °C, 24.8 W at 25 °C**.

The 33 W worst case is therefore **not sustainable at any rated ambient**. That
is acceptable only because it is a simultaneous maximum; the EE software power
policy (EE §6.2) must keep the steady-state internal load inside the curve
above. This is exactly why the rating states "0–50 °C ambient, full load derates
above 25 °C (CPU/NVMe throttling)".

## 4. Conduction path (the part the single-h model ignores)

| Element | Geometry | k | R (K/W) | ΔT at 12 W (CM5 max) |
|---|---|---|---|---|
| Thermal pad | 22 × 22 × 0.70 mm (30 % compressed) | 3 W/m·K | 0.48 | 5.8 K |
| Pedestal (6061-T6) | 22 × 22 × 20.8 mm | 167 W/m·K | 0.26 | 3.1 K |
| Cover spreading (3.0 mm plate) | — | 167 W/m·K | ≈0.1 | 1.2 K |
| **Cover → extrusion joint** | 8 × M3 (5 mm engagement) + 8 countersunk heads + masked strips (≈530 mm² of metal-to-metal contact) | 3 000–5 000 W/m²K (bolted Al–Al, masked) | **0.4–0.6** | 4.8–7.2 K |
| **SoC → extrusion total** | | | **≈1.2–1.4** | **≈15 K** |

The joint is in series with the outside film resistance (1/G = 1.8 K/W), so at
the rated 11 W it adds ≈5–7 K, not the dominant term. If the joint degrades
(anodise left on a bonding face, insufficient screw torque, flatness error), it
becomes dominant: at 0.2 W/K the CM5 alone would add 60 K. Hence:

* all cover/rib/extrusion bonding strips are masked and named in the model
  (`Bond_CoverStrip_L/R`, `Bond_RibPad_H1/H2`, `Bond_End_*`),
* the cover is a machined 6061-T6 part with a 0.05 mm pedestal flatness callout,
* the pad is soft (Shore 00 ≤ 50) and compressed 30 % (0.70 mm), which absorbs
  the pedestal height tolerance (±0.05) and the module height tolerance.

Optional improvements if the prototype comes in hot (not modelled here):
machined fins on the cover outside the LED area (+30–50 % area), a thermal pad
from the NVMe to the cover (3–8 W of the worst case leaves through a second
path), or a 5 mm thicker extrusion back wall.

## 5. What the prototype test must prove

1. Instrument: thermocouples on the pedestal (cover, inside), the cover centre
   (outside), the extrusion back wall, and the ambient at 200 mm; CM5 junction
   temperature from `vcgencmd measure_temp`.
2. Run a 60 min combined stress (CPU + NVMe + LTE) at 25 °C and at 40 °C
   ambient in a closed cabinet, at the rated 11 W and at the maximum internal
   load the power policy allows at that ambient.
3. Pass criteria: case ≤ 70 °C; CM5 ≤ 80 °C; measured ΔT(case − ambient) within
   ±25 % of column 3 of §3; the pedestal-to-extrusion ΔT confirms a joint
   conductance ≥ 0.4 W/K at 0.8 N·m screw torque.
4. Record the results in the release report; if the joint is worse than
   0.4 W/K, add a compliant graphite sheet or increase the screw count before
   production tooling.
