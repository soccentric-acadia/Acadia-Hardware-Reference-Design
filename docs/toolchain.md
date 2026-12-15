# Acadia rev-A — Toolchain

| Tool | Version | Command |
|---|---|---|
| KiCad CLI | 10.0.6 | `tools/kicad` → `kicad/kicad:10.0.6` container |
| KiCad Python (host generator) | 9.0.9 | `python3 -c "import pcbnew; print(pcbnew.Version())"` |
| KiCad Python (fill/checks) | 10.0.6 | `tools/fill-zones` and the CLI container |
| Python | 3.12 | `python3` |
| FreeCAD | 26.3 | `freecadcmd` (or `FREECAD=/path/to/freecadcmd`) |
| PyYAML | 6.x | `python3 -c "import yaml"` |

KiCad file formats are upgraded to the KiCad 10 revisions on every `make gen`:
`.kicad_sch` `20260306` and `.kicad_pcb` `20260206`.  The host `pcbnew` 9 API is
used only to write the generated board/geometry; all ERC, DRC, exports and zone
fill run with KiCad 10.0.6 in Docker.

## Commands
```sh
make setup      # pull/check KiCad 10.0.6, print tool versions
make gen        # footprints, 13 schematic sheets, PCB, project, pinout,
                # KiCad-10 upgrade + zone fill
make build      # all manufacturing outputs + enclosure model/exports/drawings
make check      # ERC, DRC, netlist/placement/power/library/output checks
make cm-zip     # build output/Acadia-rev-A-mfg.zip
```

## Export formats available in this build
`kicad-cli pcb export` supports: gerber(s), drill, dxf, gencad, glb, ipc2581,
ipcd356, odb, pdf, ply, pos, step, stl, svg, vrml, xao.
`kicad-cli sch export` supports: bom, dxf, hpgl, netlist, pdf, ps, python-bom, svg.

## Known toolchain limits
- Zones are filled with KiCad 10 pcbnew (`tools/fill-zones`); KiCad 9 headless
  `ZONE_FILLER` crashed, which is why the pinned fill step exists.
- TechDraw PDF export is not available headless even in FreeCAD 26.3; the ME
  scripts use `TechDraw.projectEx`/`projectToDXF` and a vector SVG/PDF writer
  (`enclosure/draw_lib.py`).
- No openpyxl/xlsxwriter; `tools/xlsx.py` writes the BOM XLSX directly.
