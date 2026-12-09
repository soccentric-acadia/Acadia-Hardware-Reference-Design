# YAML change requests — Acadia rev-A enclosure → interface contract

Format follows the contract header: each request states the change, why the ME
model needs it, the value proposed, and the effect on the EE build. Nothing in
`soccentric-acadia-interface.yaml` was changed by the ME side.

Status: **proposed for rev-B** (or earlier if the EE side agrees). All values
below are already implemented in the model as parameters, so applying a request
means changing one row of `enclosure/params.csv` (and, if the EE side agrees, one
field of the YAML), then re-running both builds.

---

## YCR-01 · Bottom-side keep-out over the DIN boss band

* **YAML:** new entry in `keepouts`:
  `{name: "DIN boss band", side: bottom, shape: rect, x1: 82.0, y1: 0, x2: 98.0, y2: 110.0, note: "back wall is 6.5 mm thick here (ISS-042); bottom-side clearance is 4.5 mm, not 8.0"}`
* **Why:** ISS-042 requires M4 × 6 thread engagement, which needs a 6.5 mm back
  wall in a 16 mm band. The band can only thicken inwards, so the cavity over it
  is 4.5 mm deep instead of 8.0 mm.
* **Effect on the EE build:** `check_placement` must fail any bottom-side part
  taller than 4.5 mm with X 82–98. Today only BT1 (5.5 mm) is bottom-side and it
  sits at (24, 48), outside the band — the rule is a guard for future changes.

## YCR-02 · `wall_side` 6.0 mm (or an explicit cover-screw axis)

* **YAML:** `enclosure_reference.cover_screw_axis_offset_from_outer_face: 3.1`
  (new field), and in rev-B `wall_side: 6.0`.
* **Why:** a Ø6.0 countersunk M3 head needs 3.0 mm of material to the cover edge,
  but the 5.0 mm side wall puts its centreline 2.5 mm from the outer face. The ME
  model therefore moves the cover screws and the C-channel 0.6 mm inboard
  (DEV-01), which leaves a 0.6 mm inner C-channel land.
* **Effect on the EE build:** none (no PCB change); it is a mechanical envelope
  change: `outer_W` would become 189.0 mm with `wall_side` 6.0, or stays 187.0
  with the C-channel off-centre as built.

## YCR-03 · Edge-connector aperture shape (SW_PWR, SW_SVC)

* **YAML:** add `aperture: round` (or `rect`) to `edge_connectors` entries whose
  part is not a connector: `SW_PWR` (plunger) and `SW_SVC` (pinhole).
* **Why:** ME §7.6 calls for a "plunger bore" and a "Ø1.6 pinhole" while the YAML
  gives square `cutout_w/h` plus the 0.30 mm opening rule. The model follows the
  YAML (4.6 × 4.6 and 2.2 × 2.2, DEV-07) so that check 3 and the IP20 check stay
  meaningful.
* **Effect on the EE build:** none.

## YCR-04 · `sim_cover` envelope

* **YAML:** under `end_plate_items.top_pcb_access`, add
  `cover: {len_x: 18.0, width_z: 8.0, thickness: 1.0, pocket_depth: 0.7, screws: M2}`.
* **Why:** the SIM cover must clear the `J_RLY` mating plug (the plug is 31.5 mm
  wide at x = 114.65, i.e. it reaches x = 130.4) and must still be wide enough for
  the 14 mm slot and the two M2 clinch nuts. 18.0 mm is the maximum that keeps a
  0.6 mm gap to the plug; 20 mm collides.
* **Effect on the EE build:** none; it documents why the terminal spacing near
  x = 130–150 is tight for a mating plug.

## YCR-05 · Antenna bulkhead hole specification

* **YAML:** for `ANT1..ANT4` replace `hole: "D-cut per bulkhead drawing"` with
  the concrete numbers after the MPN is chosen, e.g.
  `hole: {type: double_D, width: 6.4, across_flats: 5.8, nut_af: 8.0, tool_env: 13.0}`.
* **Why:** the model implements a Ø6.4 circle truncated by two flats 5.8 mm apart
  (DEV-09). A single-flat D-hole, or a different across-flats value, changes the
  end-plate drawing and the tool-envelope check.
* **Effect on the EE build:** none (cable pigtails only), but the EE antenna BOM
  must match the hole.

## YCR-06 · Screw engagement rule for inserts and thin sheets

* **YAML:** add to a new `mech` block:
  `screw_engagement: {factor: 1.5, inserts: "thread engagement measured in the insert thread height plus the sheet thickness"}`
* **Why:** the SIM cover screws (M2 × 6 through a 1.0 mm cover and a 2.0 mm 5052
  plate) only reach 1.5 × D with the 2.4 mm clinch-nut thread included. The rule
  as written ("tapped M3/M4 ≥ 1.5 × D") does not say how to treat inserts.
* **Effect on the EE build:** none.

## YCR-07 · `ext_len` source of truth

* **YAML:** add `enclosure_reference.ext_len_from: "PCB STEP connector bbox (fallback: edge_connector_overhang_max)"`.
* **Why:** ME §4 requires `ext_len` from the STEP, but the STEP did not exist when
  this build ran (DEV-13). The YAML already carries
  `board.edge_connector_overhang_max: 1.5`, which reproduces the documented
  113.6 mm exactly, so the fallback is well defined — it just is not stated.
* **Effect on the EE build:** none.
