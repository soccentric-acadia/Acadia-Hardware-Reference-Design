# Acadia rev-A enclosure — deviations

Every deviation from `soccentric-acadia-ME-FreeCAD.md` / the interface YAML is
logged here with the reason and the smallest change that would remove it. No
clearance of ME §6 was reduced silently; where a dimension could not be met, the
value was changed and the change is listed (and, where the YAML or the EE side is
affected, raised in `docs/yaml-change-request.md`).

| ID | Item | Spec | As built | Reason | Smallest fix |
|---|---|---|---|---|---|
| DEV-01 | Cover screw / C-channel axis | side-wall centreline X = 181.0 / −1.0 (implied by `wall_side` 5.0) | X = 180.4 / −0.4 (3.1 mm from the outer face) | a Ø6.0 countersunk M3 head (ISO 14581) needs 3.0 mm of material to the plate edge; the centreline is only 2.5 mm from it, so a centred countersink breaks out of the cover edge on a class-A face. Consequence: the C-channel lands are 1.8 mm (outer) and 0.6 mm (inner) instead of 1.2/1.2. | rev-B: `wall_side` 6.0 mm, then the channel returns to the centreline (YCR-03) |
| DEV-02 | Front outer profile edge radius | `fillet_out` 2.0 mm on all outer edges | 2.0 mm on the two rear (DIN/wall) edges, 0.8 mm on the two front edges | the cover C-channel leaves a 1.2 mm land at the top of the side wall; a 2.0 mm radius cannot be formed there | same as DEV-01 (6.0 mm wall) |
| DEV-03 | Cover-screw pitch | `cover_screw_pitch` ≈ 37 mm | 31.2 mm | 4 screws per side, ≥10 mm from each end, on a 113.6 mm extrusion: (113.6 − 20)/3 = 31.2. A 37 mm pitch needs 131 mm of length. | keep 31.2 (derived), or 3 screws per side at 37 mm (needs EE sign-off) |
| DEV-04 | End-plate corner screw ports | "4 corner screw ports" | 2 per side wall per end, at Z 6.0 and 32.0 on the C-channel axis | the upper port has to stay below the C-channel floor (34.6 mm) and the lower one clear of the PCB slot (10.8–12.8 mm) | none needed; documented so the end-plate drawing and the tap positions agree |
| DEV-05 | Bottom-side clearance over the DIN boss band | 8.0 mm to the inner back wall | 4.5 mm over X 82–98 (band thickening, ISS-042 fix) | the M4 DIN screws need 6.5 mm of material (≥1.5×D) and the band can only thicken inwards | keep the band, no bottom-side parts in X 82–98 (YAML has only BT1, at 24/48) → YCR-01 |
| DEV-06 | SIM-cover screws | 2 × M2 into the end plate | 2 × M2 through the plate into PEM S-M2-0 clinch nuts | a 2.0 mm 5052 plate tapped M2 gives 1.0 × D engagement < 1.5 × D (check 11) | clinch nuts added to the BOM (item 12) |
| DEV-07 | SW_PWR / SW_SVC apertures | "plunger bore + shoulder", "pinhole Ø1.6" (ME §7.6) | rectangular/square apertures per the YAML opening rule: 4.6 × 4.6 and 2.2 × 2.2 | the YAML cut-out + 0.30 mm per side is the single opening rule (ISS-026/027); a Ø1.6 pinhole would contradict `cutout_w/h` 1.6 and fail check 3 | add an `aperture` field to the YAML (YCR-04) if round apertures are wanted |
| DEV-08 | Edge break | 0.4 mm on every machined edge | modelled on the principal outer edges (cover, end plates, SIM cover); all other edges are a drawing note "deburr 0.4" | modelling every chamfer on 60-edge extrusion features adds no manufacturing information and slows every boolean | none; the drawing note is the production instruction |
| DEV-09 | Antenna D-hole geometry | "D-cut 6.4 × 5.8" | circle Ø6.4 truncated by two flats 5.8 mm apart (double-D) | the YAML wording is ambiguous (single flat vs across-flats) and the bulkhead drawing was not available | confirm against the SMA bulkhead drawing (YCR-06) |
| DEV-10 | Screw solids | screws as purchased | modelled at the thread-forming core / tap-drill diameter, thread not modelled | an M3 thread-forming screw is 3.0 mm over the thread but cuts into a 2.5 mm hole; modelling the major diameter would report a false interference | none (BOM states "thread-forming"); cosmetic only |
| DEV-11 | Pedestal centre | "centred on the CM5 SoC from the STEP" | YAML `heat_sources.U_CM5` (87.5, 62.0) | STEP present; the YAML centre matches the module/SoC body, so the pedestal is built from the YAML value | none |
| DEV-12 | Overall envelope | 187 × 117.6 × 43.6 | same, **plus** the 1.0 mm SimCover on the +Y face and the SMA nuts (2.5 mm) | the SIM cover and the bulkhead nuts are outside the extrusion envelope by definition | none; the build-house drawing states the envelope of the six manufactured parts |
| DEV-13 | Extrusion cut length | computed from the PCB STEP connector bbox | 113.6 mm; matches the YAML overhang (1.5 mm both edges) after the STEP import | STEP present at the final build | none |
| DEV-14 | Purchased-part drawings | MPN + drawing confirmed (phase 2) | MPNs carried as ⚠ with the YAML examples; no vendor drawing was available offline | no network access to distributor drawings in this environment | phase-2 task for the buyer: confirm the 10 ⚠ MPNs and update the BOM |
| DEV-15 | Purchased-part placeholder envelopes | not specified | DIN clip 35 × 40 × 11, bulkhead body Ø5 × 12, plug models 25 mm long | needed for the assembly, the BOM and checks 6/7 | values live in `params.csv` (`ph_*` group) and are refreshed when the real MPN is confirmed |
| DEV-16 | Rib-pad datum | `rib_h` 8.00 ±0.05 = `pcb_z` | as specified; tolerance chain 0.15 mm < 0.175 mm slot float | ISS-044 fix | none |
| DEV-17 | `endplate_gap` | 0.3 mm (ISS-045) | as specified (receptacle face 2.3 mm behind the plate outer face) | — | none |
| DEV-18 | IP20 justification basis | "receptacle body ≤2.3 mm behind the outer face" | modelled as a 10 mm deep body of the YAML cut-out size, 2.3 mm behind the outer face; check 9 also sees the PCB STEP connector bodies | STEP present | none |

## Not deviations (checked and confirmed as specified)

* PCB slot 2.05 mm (+0.10/−0) after anodise, 2.5 mm deep, 1.0 mm to the slot floor.
* Rib relief 3.0 mm above the back wall outside Y 27–47 (5.0 mm below the PCB).
* DIN boss band 16 mm wide × 6.5 mm thick, full length (ISS-042).
* 0.30 mm opening clearance per side; min web 1.5 mm (smallest built 1.60 mm).
* Thermal pad 1.0 mm compressed to 0.70 mm (30 %).
* `ext_len` 113.6, `outer_H` 117.6, `outer_W` 187.0, `outer_D` 43.6 — all from
  parameter expressions, all matching ME §4.
