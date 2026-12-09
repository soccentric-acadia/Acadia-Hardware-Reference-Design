# Acadia rev-A — Toolchain

| Tool | Version | Command |
|---|---|---|
| KiCad CLI | 9.0.9 | `kicad-cli` |
| KiCad Python | 9.0.9 (`pcbnew`) | `python3 -c "import pcbnew; print(pcbnew.Version())"` |
| Python | 3.12 | `python3` |
| FreeCAD | 1.0.2 | `freecadcmd` |
| PyYAML | 6.x | `python3 -c "import yaml"` |

The EE work order permits the `kicad/kicad:9.0.9` Docker image. The host tools
are used here because they are the same KiCad version and the build must run
from a clean clone without a container runtime.

## Commands
```sh
make setup      # print tool versions
make gen        # footprints, 13 schematic sheets, PCB, project, pinout
make build      # all manufacturing outputs + enclosure model/exports/drawings
make check      # ERC, DRC, netlist/placement/power/library/output checks
make cm-zip     # build output/Acadia-rev-A-mfg.zip
```

## Export formats available in this build
`kicad-cli pcb export` supports: gerber(s), drill, dxf, gencad, glb, ipc2581,
ipcd356, odb, pdf, ply, pos, step, stl, svg, vrml, xao.
`kicad-cli sch export` supports: bom, dxf, hpgl, netlist, pdf, ps, python-bom, svg.

## Known toolchain limits
- `pcbnew.ZONE_FILLER.Fill()` segfaults headless with this pcbnew build
  (reproduced on a two-pad board). Zones are created but not filled; run zone
  fill in the KiCad GUI or on a workstation before fabrication.
- TechDraw PDF export is not available headless in FreeCAD 1.0.2; the ME
  scripts use `TechDraw.projectEx`/`projectToDXF` and a vector SVG/PDF writer
  (`enclosure/draw_lib.py`).
- No openpyxl/xlsxwriter; `tools/xlsx.py` writes the BOM XLSX directly.
