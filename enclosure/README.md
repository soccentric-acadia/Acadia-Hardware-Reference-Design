# Acadia Enclosure

A parametric two-part enclosure for the Acadia board: a **base** with
four screw bosses that the PCB screws onto, and a **lid** that locates on the
base with a press-fit lip.

| File | Purpose |
|---|---|
| `Acadia-Enclosure.FCStd` | FreeCAD 1.0.x model. Every dimension comes from the `params` spreadsheet. |
| `generate.py` | Rebuilds the FCStd from scratch, headless. The model is reproducible from this script. |
| `export.py` | Headless fit check against the KiCad board STEP, then STEP + STL export of base and lid. |

## Parameters

All lengths are in mm. They live in the Spreadsheet object named `params`
(column B, by alias), with defaults in `DEFAULTS` in `generate.py`.

| Alias | Default | Meaning |
|---|---:|---|
| `wall` | 2.0 | Wall, floor and lid thickness |
| `clearance` | 1.0 | Gap between PCB edge and inner wall |
| `fillet` | 3.0 | Outer vertical corner radius; must be greater than `wall` |
| `screw_d` | 3.0 | Board screw nominal size (M3 = 3.0) |
| `lid_gap` | 0.2 | Clearance between lid lip and inner wall (tune for your printer) |
| `board_L` | 100.0 | PCB length (X) |
| `board_W` | 80.0 | PCB width (Y) |
| `board_t` | 1.6 | PCB thickness |
| `standoff` | 5.0 | Screw boss height above the floor (space under the PCB) |
| `hole_inset` | 4.0 | Mounting hole centre inset from the PCB edges |
| `headroom` | 15.0 | Free height above the PCB top for components |
| `lip_h` | 3.0 | Lid locating lip depth |

Derived cells (`pilot_d` = 0.85 x `screw_d`, `boss_d` = 2.2 x `screw_d`,
cavity and outside sizes, board position) sit below the inputs. Don't edit them.

`board_L`, `board_W` and `hole_inset` must match the KiCad board.
`export.py` warns when the board STEP size disagrees with `params`.

## Changing the box

Either:

1. **GUI:** open the FCStd in FreeCAD 1.0.x, edit values in `params`,
   press Recompute (Ctrl+R) and save. Or:
2. **Script:** edit `DEFAULTS` in `generate.py`, then run
   `make enclosure-model` to rebuild the FCStd from scratch.

Keep `generate.py` in step with the FCStd when you change parameters: the
script is the reproducible definition of the model. If you add features in the
GUI, add them to `generate.py` as well, or say in the commit that the FCStd is
now the source of truth.

Then run `make build`, which writes:

- `output/enclosure/base.step`, `output/enclosure/base.stl`
- `output/enclosure/lid.step`, `output/enclosure/lid.stl`

## Fit check

`export.py` imports `output/3d/Acadia.step` (from
`kicad-cli pcb export step --drill-origin`) and places it on the bosses at
`(board_x, board_y, board_z)`. It then:

- **fails** if the board STEP is missing
- **warns** if the board intersects the base or lid, or if base and lid overlap
- **warns** if the board outline size differs from `board_L` x `board_W`

The KiCad board's aux (drill) origin must stay on the PCB's lower-left corner.

The check uses whatever 3D models the KiCad export contains. On the starter
board that is only the bare PCB, so tall parts are not checked until their
footprints have 3D models.

## Model notes

- Rounded corners are built from boxes and cylinders, not `Part::Fillet`, so
  the model never breaks on topology changes.
- Boss pilot holes are blind (they stop half-way into the floor) and sized for
  self-tapping M3 screws or heat-set inserts. Adjust `pilot_d` in
  `generate.py` for your fastener.
- The lid is a press fit. There are no lid screws, cut-outs for connectors or
  vents yet: add them per product.
