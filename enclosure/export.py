# export.py - headless enclosure export and board fit check.
#
# Usage (from the repository root; `make build` runs this in Docker):
#   freecadcmd enclosure/export.py
#
# Steps:
#   1. Open enclosure/Acadia-Enclosure.FCStd and recompute it.
#   2. Import output/3d/Acadia.step (from `kicad-cli pcb export step`).
#      Fails if the board STEP is missing: run the KiCad export first.
#   3. Place the board where the model expects it and check for
#      interference with the base and the lid. Interference is a WARNING,
#      not an error, so you still get files to look at.
#   4. Export base and lid as STEP and STL into output/enclosure/.
#
# The board STEP must use the PCB's lower-left corner as its origin. The
# Makefile passes --drill-origin to kicad-cli, and the KiCad board's
# aux (drill) origin sits on that corner.

import os
import sys

import FreeCAD as App
import Mesh
import MeshPart
import Part

FCSTD = "enclosure/Acadia-Enclosure.FCStd"
BOARD_STEP = "output/3d/Acadia.step"
OUT_DIR = "output/enclosure"

# Interference below this volume (mm^3) is treated as touching faces.
VOLUME_TOL = 1e-3
# Allowed difference (mm) between the board STEP outline and params.
SIZE_TOL = 0.2


def log(msg):
    App.Console.PrintMessage("export.py: %s\n" % msg)
    sys.stdout.flush()


def warn(msg):
    sys.stderr.write("export.py: WARNING: %s\n" % msg)


def fail(msg):
    sys.stderr.write("export.py: ERROR: %s\n" % msg)
    sys.exit(1)


def solid_of(doc, label):
    objs = doc.getObjectsByLabel(label)
    if len(objs) != 1:
        fail("expected one object labelled %r in %s" % (label, FCSTD))
    shape = objs[0].Shape
    if shape.isNull() or not shape.isValid():
        fail("%s shape is invalid after recompute" % label)
    return shape


def fit_check(params, base, lid, board):
    bb = board.BoundBox
    log("board STEP bbox: %s" % bb)
    if abs(bb.XLength - params.board_L) > SIZE_TOL \
            or abs(bb.YLength - params.board_W) > SIZE_TOL:
        warn("board is %.2f x %.2f mm but params say %.2f x %.2f mm"
             % (bb.XLength, bb.YLength, params.board_L, params.board_W))
    if abs(bb.XMin) > SIZE_TOL or abs(bb.YMin) > SIZE_TOL:
        warn("board STEP origin is not its lower-left corner "
             "(XMin=%.2f, YMin=%.2f); check the KiCad drill origin"
             % (bb.XMin, bb.YMin))

    placed = board.copy()
    # KiCad puts the board bottom at Z=0; the model puts it on the bosses.
    placed.translate(App.Vector(params.board_x, params.board_y,
                                params.board_z))

    ok = True
    for name, shape in (("base", base), ("lid", lid)):
        vol = placed.common(shape).Volume
        if vol > VOLUME_TOL:
            warn("board interferes with %s (%.3f mm^3 overlap)" % (name, vol))
            ok = False
    vol = base.common(lid).Volume
    if vol > VOLUME_TOL:
        warn("base and lid overlap (%.3f mm^3)" % vol)
        ok = False
    top = placed.BoundBox.ZMax
    lid_bottom = lid.BoundBox.ZMin
    log("board top Z=%.2f, lid lip bottom Z=%.2f" % (top, lid_bottom))
    if ok:
        log("fit check passed: no interference")
    return ok


def export(shape, stem):
    step = os.path.join(OUT_DIR, stem + ".step")
    stl = os.path.join(OUT_DIR, stem + ".stl")
    shape.exportStep(step)
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05,
                                  AngularDeflection=0.25, Relative=False)
    mesh.write(stl)
    for path in (step, stl):
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            fail("failed to write %s" % path)
        log("wrote %s (%d bytes)" % (path, os.path.getsize(path)))


def main():
    if not os.path.isfile(FCSTD):
        fail("%s not found; run `make enclosure-model`" % FCSTD)
    if not os.path.isfile(BOARD_STEP):
        fail("%s not found; run the KiCad STEP export first "
             "(`make build` does it)" % BOARD_STEP)

    doc = App.openDocument(os.path.abspath(FCSTD))
    doc.recompute()
    params = doc.getObject("params")
    if params is None:
        fail("no Spreadsheet named `params` in %s" % FCSTD)
    base = solid_of(doc, "Base")
    lid = solid_of(doc, "Lid")

    board = Part.read(BOARD_STEP)
    if board.isNull() or board.Volume <= 0:
        fail("%s contains no solid" % BOARD_STEP)

    fit_check(params, base, lid, board)

    os.makedirs(OUT_DIR, exist_ok=True)
    export(base, "base")
    export(lid, "lid")
    App.closeDocument(doc.Name)


try:
    main()
except SystemExit:
    raise
except Exception as exc:  # freecadcmd would otherwise exit 0
    fail(str(exc))
