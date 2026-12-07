# Acadia-Hardware-Reference-Design

## Project Summary

Acadia-Hardware-Reference-Design holds the hardware reference design for
Acadia: the KiCad 9 schematic and PCB, the connector pinout, a parametric
FreeCAD enclosure, and the bring-up checklist. `make build` turns these sources
into everything a fab house and a 3D printer need: Gerbers, drill and placement
files, a BOM, a schematic PDF, a board STEP model, and enclosure STEP/STL files.
Every tool runs in a pinned Docker image, so the outputs are reproducible on any
host that has only `make` and Docker.

**Status: starter template.** The schematic is blank (title block only). The PCB
is a 100 x 80 mm outline with four M3 mounting holes. `pinout.yaml` and the docs
contain TBD placeholders. The build pipeline works end to end, but the design
itself has not started.

## Feature Status

| # | Name / Description | Implemented? | Test Coverage? | Manual Test |
|---:|---|---|---|---|
| 1 | `make setup` / `make build` pipeline (KiCad + FreeCAD in pinned Docker images) | Implemented | `make build` in Basecamp | [ ] Manual verification required |
| 2 | Schematic | Placeholder (blank, title block only) | None | [ ] Manual verification required |
| 3 | PCB layout | Placeholder (100 x 80 mm outline + 4x M3 holes only) | None | [ ] Manual verification required |
| 4 | Fab outputs (Gerbers, drill, pick-and-place) | Implemented (generated from placeholder PCB) | Build only; not reviewed by a fab | [ ] Manual verification required |
| 5 | BOM (CSV) | Implemented (empty: no parts yet) | Build only | [ ] Manual verification required |
| 6 | Connector pinout (`pinout.yaml`) | Placeholder (schema + TBD entries) | None | [ ] Manual verification required |
| 7 | Parametric enclosure (base + lid, 4 screw bosses) | Implemented (sized for placeholder board) | Automated board fit check in `make build` | [ ] Manual verification required (print and fit) |
| 8 | Bring-up checklist (`docs/bring-up.md`) | Placeholder (generic checklist) | None | [ ] Manual verification required |
| 9 | Datasheet index (`docs/datasheets.md`) | Placeholder (TBD rows) | None | [ ] Manual verification required |
| 10 | Released board revisions (rev-A, rev-B) | Not started | None | [ ] Manual verification required |

## Layout

```
Acadia.kicad_pro          KiCad 9 project
Acadia.kicad_sch          Schematic (blank starter, title block set)
Acadia.kicad_pcb          PCB: 100 x 80 mm Edge.Cuts + 4x M3 holes, 4 mm inset
pinout.yaml                    Connector -> pin -> signal/voltage/SoC pin map
enclosure/
  Acadia-Enclosure.FCStd  FreeCAD 1.0.x parametric base + lid (`params` sheet)
  generate.py                  Rebuilds the FCStd from scratch, headless
  export.py                    Fit check + base/lid STEP/STL export, headless
  README.md                    Enclosure parameters and how to change them
docs/
  bring-up.md                  Board bring-up checklist
  datasheets.md                Part number -> datasheet links (links only)
docker/
  freecad.Dockerfile           Headless FreeCAD 1.0.x image
Makefile                       setup / build / clean / version / help
.basecamp.yml                  CI pipeline: make setup, then make build
output/                        Build outputs (git-ignored)
```

The KiCad board's aux (drill) origin is on the PCB's lower-left corner. The
STEP export and the enclosure fit check rely on this. Keep it there.

## Tools & versions

| Tool | Version | How it runs |
|---|---|---|
| KiCad | 9.0.9 | `kicad/kicad:9.0.9` Docker image (`KICAD_VERSION` in the Makefile) |
| FreeCAD | 1.0.0 | `docker/freecad.Dockerfile`: `debian:trixie-20261123-slim` + `freecad-python3=1.0.0+dfsg-8+deb13u3` (`FREECAD_*` in the Makefile) |
| make, Docker | any recent | Host. User must be in the `docker` group. No sudo. |

Open the design files with the same major versions (KiCad 9.0.x, FreeCAD
1.0.x). A newer KiCad or FreeCAD will upgrade the files on save, and the pinned
build tools can't read the upgraded files.

## Commands

| Command | What it does |
|---|---|
| `make setup` | Pull the pinned KiCad image and build the pinned FreeCAD image |
| `make build` | Build all outputs into `output/` (needs the `make setup` images) |
| `make fab` / `bom` / `docs` / `3d` / `enclosure` | Build one output group |
| `make enclosure-model` | Regenerate `enclosure/Acadia-Enclosure.FCStd` from `generate.py` |
| `make clean` | Remove `output/` |
| `make version` | Print `VERSION`, if the file exists |
| `make help` | List targets |

Outputs:

```
output/fab/gerbers/      Gerbers + job file
output/fab/drill/        Excellon drill + drill map PDF
output/fab/Acadia-pos.csv
output/bom/Acadia-bom.csv
output/docs/Acadia-schematic.pdf
output/3d/Acadia.step
output/enclosure/{base,lid}.{step,stl}
```

All containers run as the host user (`-u $(id -u):$(id -g)`, `HOME` in the
container), so every file in `output/` belongs to you.

## Revisions

- `master` is the in-progress design. Don't send it to fab.
- Each fabricated revision gets a tag: `rev-A`, `rev-B`, and so on. The
  silkscreen and title block revision field must match the tag.
- For every tag, run `make build` on the tagged commit. Attach the fab outputs
  (`output/fab/`, `output/bom/`, `output/docs/`) and the enclosure outputs
  (`output/enclosure/`, `output/3d/`) to the GitHub release for that tag.
  Generated files go on the release, never in git.
- Record the bring-up results for the revision (`docs/bring-up.md`) in the
  release notes.

## Plain git (no LFS)

The repository uses plain git, no Git LFS. KiCad files are text and diff well.
The FCStd is a small binary zip; `generate.py` can rebuild it from scratch at
any time. Generated outputs are never committed (`output/` is git-ignored).
They're attached to GitHub releases instead.

## Limitations

- The design is a placeholder: blank schematic, outline-only PCB, empty BOM,
  TBD pinout and datasheet list. Nothing here has been fabricated or tested on
  hardware.
- The mounting holes are board-only footprints (not in the schematic).
- The enclosure fit check only sees parts that have 3D models in the KiCad
  export. The lid is a press fit with no screws, connector cut-outs or vents.
- The FreeCAD package is pinned to a Debian revision. If a Debian security
  update removes that revision from the mirrors, `make setup` fails until
  `FREECAD_DEB_VERSION` is bumped (keep it at 1.0.x).
- No DRC/ERC gate in `make build` yet. Add `kicad-cli pcb drc` /
  `kicad-cli sch erc` once real content exists.
