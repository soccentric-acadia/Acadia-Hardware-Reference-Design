#!/usr/bin/env python3
"""Fill every zone on the board using the pinned KiCad 10 pcbnew.

KiCad 9's headless ZONE_FILLER crashed; KiCad 10 fills correctly.  Run this
inside the kicad/kicad:10.0.6 container (tools/fill-zones wraps it).
"""
import sys
import pcbnew

path = sys.argv[1] if len(sys.argv) > 1 else "Acadia.kicad_pcb"
board = pcbnew.LoadBoard(path)
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(path)
print(f"filled {len(board.Zones())} zones in {path}")
