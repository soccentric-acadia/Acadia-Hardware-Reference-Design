# generate.py - rebuild the Acadia enclosure FCStd from scratch, headless.
#
# Usage (from the repository root; `make enclosure-model` runs this):
#   freecadcmd enclosure/generate.py [output.FCStd]
#
# The model is fully parametric: every dimension is an expression bound to a
# Spreadsheet object named `params`. To change the box, either edit the
# spreadsheet in the FreeCAD GUI and recompute, or change DEFAULTS below and
# rerun this script. Both give the same result.
#
# Coordinates (mm): the PCB's lower-left corner sits at
#   (wall + clearance, wall + clearance, wall + standoff)
# with the board bottom resting on the screw bosses. KiCad's STEP export uses
# the same board origin (aux/drill origin = lower-left board corner).
#
# Objects only use Part primitives, booleans and expressions (no Python
# feature classes), so the saved FCStd opens in a stock FreeCAD 1.0.x.

import os
import sys

import FreeCAD as App

DOC_NAME = "Enclosure"
DEFAULT_OUT = "enclosure/Acadia-Enclosure.FCStd"

# (alias, value, unit, description). These are the user-facing parameters.
DEFAULTS = [
    ("wall", 2.0, "mm", "Wall, floor and lid thickness"),
    ("clearance", 1.0, "mm", "Gap between PCB edge and inner wall"),
    ("fillet", 3.0, "mm", "Outer vertical corner radius (must be > wall)"),
    ("screw_d", 3.0, "mm", "Board screw nominal size (M3 = 3.0)"),
    ("lid_gap", 0.2, "mm", "Clearance between lid lip and inner wall"),
    ("board_L", 100.0, "mm", "PCB length (X)"),
    ("board_W", 80.0, "mm", "PCB width (Y)"),
    ("board_t", 1.6, "mm", "PCB thickness"),
    ("standoff", 5.0, "mm", "Screw boss height above floor"),
    ("hole_inset", 4.0, "mm", "Mounting hole centre inset from PCB edges"),
    ("headroom", 15.0, "mm", "Free height above PCB top for components"),
    ("lip_h", 3.0, "mm", "Lid locating lip depth"),
]

# Derived values, also in the spreadsheet so they are visible and reusable.
DERIVED = [
    ("pilot_d", "=screw_d * 0.85", "Boss pilot hole (self-tapping / heat-set)"),
    ("boss_d", "=screw_d * 2.2", "Boss outer diameter"),
    ("inner_L", "=board_L + 2 * clearance", "Cavity length"),
    ("inner_W", "=board_W + 2 * clearance", "Cavity width"),
    ("outer_L", "=inner_L + 2 * wall", "Outside length"),
    ("outer_W", "=inner_W + 2 * wall", "Outside width"),
    ("base_H", "=wall + standoff + board_t + headroom", "Base height"),
    ("inner_r", "=fillet - wall", "Cavity corner radius"),
    ("board_x", "=wall + clearance", "PCB origin X"),
    ("board_y", "=wall + clearance", "PCB origin Y"),
    ("board_z", "=wall + standoff", "PCB bottom Z"),
]


def build_params(doc):
    sheet = doc.addObject("Spreadsheet::Sheet", "params")
    sheet.Label = "params"
    sheet.set("A1", "Parameter")
    sheet.set("B1", "Value")
    sheet.set("C1", "Description (all lengths in mm)")
    row = 2
    for alias, value, unit, desc in DEFAULTS:
        sheet.set("A%d" % row, alias)
        # Plain numbers (mm): FreeCAD rejects mixing unit-carrying cells
        # with the bare constants used in the expressions below.
        sheet.set("B%d" % row, "%g" % value)
        sheet.set("C%d" % row, desc)
        sheet.setAlias("B%d" % row, alias)
        row += 1
    row += 1
    sheet.set("A%d" % row, "Derived (do not edit)")
    row += 1
    for alias, expr, desc in DERIVED:
        sheet.set("A%d" % row, alias)
        sheet.set("B%d" % row, expr)
        sheet.set("C%d" % row, desc)
        sheet.setAlias("B%d" % row, alias)
        row += 1
    return sheet


def bind(obj, prop, expr):
    obj.setExpression(prop, expr)


def place(obj, x, y, z):
    bind(obj, "Placement.Base.x", x)
    bind(obj, "Placement.Base.y", y)
    bind(obj, "Placement.Base.z", z)


def box(doc, name, x, y, z, length, width, height):
    obj = doc.addObject("Part::Box", name)
    bind(obj, "Length", length)
    bind(obj, "Width", width)
    bind(obj, "Height", height)
    place(obj, x, y, z)
    return obj


def cylinder(doc, name, x, y, z, radius, height):
    obj = doc.addObject("Part::Cylinder", name)
    bind(obj, "Radius", radius)
    bind(obj, "Height", height)
    place(obj, x, y, z)
    return obj


def fuse(doc, name, shapes):
    obj = doc.addObject("Part::MultiFuse", name)
    obj.Shapes = shapes
    obj.Refine = True
    return obj


def cut(doc, name, base, tool):
    obj = doc.addObject("Part::Cut", name)
    obj.Base = base
    obj.Tool = tool
    obj.Refine = True
    return obj


def rounded_box(doc, name, x, y, z, length, width, height, r):
    """Box with rounded vertical edges, built from 2 boxes + 4 cylinders.

    Avoids Part::Fillet, whose edge references break when the topology
    changes; this stays valid for any parameter values with r > 0.
    """
    p = "(%s)" % x, "(%s)" % y, "(%s)" % z
    L, W, H, R = "(%s)" % length, "(%s)" % width, "(%s)" % height, "(%s)" % r
    parts = [
        box(doc, name + "_X", p[0], "%s + %s" % (p[1], R), p[2],
            L, "%s - 2 * %s" % (W, R), H),
        box(doc, name + "_Y", "%s + %s" % (p[0], R), p[1], p[2],
            "%s - 2 * %s" % (L, R), W, H),
    ]
    for i, (cx, cy) in enumerate([
        ("%s + %s" % (p[0], R), "%s + %s" % (p[1], R)),
        ("%s + %s - %s" % (p[0], L, R), "%s + %s" % (p[1], R)),
        ("%s + %s" % (p[0], R), "%s + %s - %s" % (p[1], W, R)),
        ("%s + %s - %s" % (p[0], L, R), "%s + %s - %s" % (p[1], W, R)),
    ]):
        parts.append(cylinder(doc, "%s_C%d" % (name, i), cx, cy, p[2], R, H))
    return fuse(doc, name, parts)


def hole_centres():
    """Board mounting-hole centres as expression pairs (4 corners)."""
    xs = ["params.board_x + params.hole_inset",
          "params.board_x + params.board_L - params.hole_inset"]
    ys = ["params.board_y + params.hole_inset",
          "params.board_y + params.board_W - params.hole_inset"]
    return [(x, y) for y in ys for x in xs]


def build_base(doc):
    outer = rounded_box(doc, "BaseOuter", "0", "0", "0",
                        "params.outer_L", "params.outer_W", "params.base_H",
                        "params.fillet")
    inner = rounded_box(doc, "BaseCavity", "params.wall", "params.wall",
                        "params.wall", "params.inner_L", "params.inner_W",
                        "params.base_H", "params.inner_r")
    shell = cut(doc, "BaseShell", outer, inner)

    bosses, pilots = [], []
    for i, (x, y) in enumerate(hole_centres()):
        # Boss starts inside the floor so it fuses into one solid.
        bosses.append(cylinder(doc, "Boss%d" % i, x, y, "0",
                               "params.boss_d / 2",
                               "params.wall + params.standoff"))
        pilots.append(cylinder(doc, "Pilot%d" % i, x, y,
                               "params.wall / 2", "params.pilot_d / 2",
                               "params.wall / 2 + params.standoff + 1"))
    body = fuse(doc, "BaseBody", [shell] + bosses)
    base = cut(doc, "BaseWithHoles", body, fuse(doc, "Pilots", pilots))
    base.Label = "Base"
    return base


def build_lid(doc):
    plate = rounded_box(doc, "LidPlate", "0", "0", "params.base_H",
                        "params.outer_L", "params.outer_W", "params.wall",
                        "params.fillet")
    lip_outer = rounded_box(
        doc, "LidLip", "params.wall + params.lid_gap",
        "params.wall + params.lid_gap", "params.base_H - params.lip_h",
        "params.inner_L - 2 * params.lid_gap",
        "params.inner_W - 2 * params.lid_gap",
        "params.lip_h + 0.01",  # overlap the plate so they fuse
        "params.inner_r - params.lid_gap")
    lip_inner = box(
        doc, "LidLipCut", "2 * params.wall + params.lid_gap",
        "2 * params.wall + params.lid_gap", "params.base_H - params.lip_h - 1",
        "params.inner_L - 2 * params.lid_gap - 2 * params.wall",
        "params.inner_W - 2 * params.lid_gap - 2 * params.wall",
        "params.lip_h + 1")
    lip = cut(doc, "LidLipRing", lip_outer, lip_inner)
    lid = fuse(doc, "LidBody", [plate, lip])
    lid.Label = "Lid"
    return lid


def check(doc):
    p = doc.getObject("params")
    if not p.fillet > p.wall:
        raise ValueError("fillet (%s) must be greater than wall (%s)"
                         % (p.fillet, p.wall))
    if not p.inner_r - p.lid_gap > 0:
        raise ValueError("fillet - wall - lid_gap must be > 0")
    for label in ("Base", "Lid"):
        obj = doc.getObjectsByLabel(label)[0]
        shape = obj.Shape
        if shape.isNull() or not shape.isValid() or len(shape.Solids) != 1:
            raise RuntimeError("%s did not produce one valid solid" % label)
        App.Console.PrintMessage("%s: volume %.1f mm^3, bbox %s\n"
                                 % (label, shape.Volume, shape.BoundBox))


def main(argv):
    args = [a for a in argv[1:] if not a.endswith("generate.py")]
    out = os.path.abspath(args[0] if args else DEFAULT_OUT)
    doc = App.newDocument(DOC_NAME)
    build_params(doc)
    doc.recompute()
    build_base(doc)
    build_lid(doc)
    doc.recompute()
    check(doc)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    doc.saveAs(out)
    # saveAs names the document after the file. Keep the stored label
    # product-neutral: the FCStd is a compressed zip, so a text search and
    # replace of the product name over the repository cannot reach it.
    doc.Label = DOC_NAME
    doc.save()
    App.closeDocument(doc.Name)
    App.Console.PrintMessage("Wrote %s\n" % out)


try:
    main(sys.argv)
except Exception as exc:  # freecadcmd would otherwise exit 0
    sys.stderr.write("generate.py: ERROR: %s\n" % exc)
    sys.exit(1)
