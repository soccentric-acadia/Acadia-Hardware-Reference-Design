#!/usr/bin/env python3
"""Acadia rev-A enclosure - 2D drawings (headless FreeCAD).

    freecadcmd enclosure/drawings.py

For every manufactured part: real 2D projections (TechDraw hidden-line removal
of the model solids) on an A3 sheet, exported as

    ../output/enclosure/drawings/<part>.pdf     hand-written vector PDF
    ../output/enclosure/drawings/<part>.svg     same geometry as vector SVG
    ../output/enclosure/drawings/<part>.dxf     TechDraw.projectToDXF entities

plus the assembly drawing, the exploded assembly-instruction sheet and the 1:1
label artwork (SVG + PDF) in ../output/enclosure/labels/.

Toolchain note: TechDraw can project headlessly in 1.0.2 through
`TechDraw.projectEx` and `TechDraw.projectToDXF`, but a `DrawPage` has no
`exportPdf` without the GUI, `TechDraw.writeDXFPage` only emits the template
frame headless, and this image has no SVG->PDF converter (`pdftoppm` only
rasterises).  The hidden-line projections therefore come from TechDraw and the
vector SVG/PDF files are written by draw_lib.py from the same polylines.
"""

from __future__ import annotations

import math
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import acadia_params as AP  # noqa: E402
import draw_lib as DL  # noqa: E402

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
import TechDraw  # noqa: E402
from FreeCAD import Vector  # noqa: E402

MANUFACTURED = ["Extrusion", "FrontCover", "EndPlateTop", "EndPlateBottom", "SimCover", "PwrPlunger"]
DXF_JOBS = []


# --------------------------------------------------------------------------
# projection helpers
# --------------------------------------------------------------------------
def view_uv(direction):
    """Model (x,y,z) -> view (u,v).  Must match `project` after its flip."""
    d = tuple(round(float(v), 6) for v in direction)
    return {
        (0, 0, 1): lambda x, y, z: (x, y),     # front (cover side)
        (0, 0, -1): lambda x, y, z: (-x, y),   # back
        (0, 1, 0): lambda x, y, z: (x, z),     # top plate / section, X right Z up
        (0, -1, 0): lambda x, y, z: (x, z),    # bottom plate, X right Z up
        (1, 0, 0): lambda x, y, z: (-z, y),    # right side
        (-1, 0, 0): lambda x, y, z: (z, y),    # left side
    }.get(d)


def polylines(shape, min_len=0.05):
    out = []
    for e in shape.Edges:
        try:
            if e.Length < min_len:
                continue
            ctype = e.Curve.__class__.__name__
            n = 2 if ctype == "Line" else (60 if ctype == "Circle" else 40)
            t0, t1 = e.FirstParameter, e.LastParameter
            pts = [e.valueAt(t0 + (t1 - t0) * i / n) for i in range(n + 1)]
            seg = []
            for pt in pts:
                if not seg or (abs(pt.x - seg[-1][0]) + abs(pt.y - seg[-1][1])) > 1e-9:
                    seg.append((pt.x, pt.y, pt.z))
            if len(seg) >= 2:
                out.append(seg)
        except Exception:
            continue
    return out


def project(shape, direction, hidden=False):
    """HLR projection: rotate the view axis onto +Z, then TechDraw.projectEx."""
    d = Vector(*direction).normalize()
    rot = App.Rotation(d, Vector(0, 0, 1))
    sh = shape.copy()
    if abs(rot.Angle) > 1e-9:
        sh.transformShape(rot.toMatrix())
    try:
        res = TechDraw.projectEx(sh, Vector(0, 0, 1))
        vis = polylines(res[0])
        hid = polylines(res[5]) if hidden else []
    except Exception as exc:
        print("  projection %s failed: %s" % (direction, exc))
        return [], []
    if tuple(round(float(v), 6) for v in direction) == (0, 1, 0):
        # the +Y view comes out Z-down; mirror v so both plates read X right / Z up
        vis = [[(u, -v, w) for u, v, w in pl] for pl in vis]
        hid = [[(u, -v, w) for u, v, w in pl] for pl in hid]
    return vis, hid


def slab(shape, axis, value, thick=0.02):
    lo, hi = value - thick, value + thick
    if axis == 1:
        cut = Part.makeBox(600, hi - lo, 600, Vector(-100, lo, -100))
    elif axis == 2:
        cut = Part.makeBox(600, 600, hi - lo, Vector(-100, -100, lo))
    else:
        cut = Part.makeBox(hi - lo, 600, 600, Vector(lo, -100, -100))
    return shape.common(cut)


def fmt(v, dec=2):
    return ("%." + str(dec) + "f") % v


def add_view(sheet, name, shape, direction, x, y, max_w, max_h, label="", scale=None,
             hidden=False):
    vis, hid = project(shape, direction, hidden=hidden)
    mv = sheet.add_view(name, vis, hid, x, y, max_w, max_h, label=label, scale=scale)
    if mv is not None:
        mv["uv"] = view_uv(direction) or (lambda a, b, c: (a, b))
        mv["shape"] = shape
    return mv


def page(mv, x=0.0, y=0.0, z=0.0):
    u, v = mv["uv"](x, y, z)
    return mv["ox"] + u * mv["s"], mv["oy"] + v * mv["s"]


def scale_note(s):
    return "Scale shown per view; the title-block scale applies to the primary view."


# --------------------------------------------------------------------------
# sheets
# --------------------------------------------------------------------------
def sheet_extrusion_machined(shp, g):
    p = g["p"]
    s = DL.Sheet(title="Extrusion - machined", part_no="ACA-ME-001",
                 material="6063-T5 extrusion",
                 finish="bead blast + Type II black anodise 10-15 um; mask Bond_* faces",
                 notes=[
                     "Cut length %s +/-0.1 mm, ends square to 0.2 mm, deburr all edges."
                     % fmt(g["ext_len"], 1),
                     "H1/H2 M3 tapped %s deep in the rib pads; DIN clip M4 tapped %s deep in the "
                     "6.5 mm boss band." % (fmt(p["rib_screw_depth"], 1), fmt(p["din_hole_depth"], 1)),
                     "Keyholes at X %s / %s: slot %s wide, head D%s, slot towards +Y."
                     % (fmt(p["keyhole_x1"], 0), fmt(p["keyhole_x2"], 0),
                        fmt(p["keyhole_d2"], 1), fmt(p["keyhole_d1"], 1)),
                     "4 end-plate corner ports per end, M3 thread-forming, %s deep."
                     % fmt(p["endplate_screw_depth"], 1),
                     "Mask (no anodise): Bond_CoverStrip_L/R, Bond_RibPad_H1/H2, Bond_End_* strips.",
                     "Profile dimensions and tolerance chain: section A-A sheet (2:1).",
                 ])
    s.text(20, 285, "EXTRUSION - MACHINED (cut to length + CNC secondary operations)", size=4.5,
           bold=True)
    mv = add_view(s, "front", shp, (0, 0, 1), 10, 118, 196, 116,
                  label="Front view (cover side) 1:1", scale=1.0)
    mb = add_view(s, "back", shp, (0, 0, -1), 212, 118, 196, 116,
                  label="Back view (DIN rail / wall side) 1:1, mirrored", scale=1.0)
    add_view(s, "top", shp, (0, 1, 0), 12, 42, 110, 52, label="Top view 1:2", scale=0.5)
    add_view(s, "side", shp, (1, 0, 0), 132, 40, 40, 58, label="Side 1:2", scale=0.5, hidden=True)
    add_view(s, "iso", shp, (1, -1, 1), 178, 42, 78, 54, label="Isometric")
    if mv:
        a, b = page(mv, g["outer_x_min"], 0, 0), page(mv, g["outer_x_max"], 0, 0)
        s.dim_h(a[0], b[0], mv["oy"] - 8, "187.0")
        a, b = page(mv, 0, g["ext_y0"], 0), page(mv, 0, g["ext_y1"], 0)
        s.dim_v(a[1], b[1], mv["ox"] - 6, "113.6 +/-0.1")
        a, b = page(mv, 0, p["rib_pad_y1"], 0), page(mv, 0, p["rib_pad_y2"], 0)
        s.dim_v(a[1], b[1], page(mv, p["rib_x1"], 0, 0)[0] + 22, "20.0 (rib pad)")
    if mb:
        for xk, dx in ((p["keyhole_x1"], -34), (p["keyhole_x2"], 16)):
            px, py = page(mb, xk, p["keyhole_y"] + 8.0, 0)
            s.leader(px, py, px + dx, py + 14, "keyhole D%s / slot %s"
                     % (fmt(p["keyhole_d1"], 1), fmt(p["keyhole_d2"], 1)))
        px, py = page(mb, p["board_L"] / 2, p["din_hole_y2"], 0)
        s.leader(px, py, px + 6, py + 18, "2x M4 DIN clip, pitch %s" % fmt(p["din_hole_pitch"], 0))
        px, py = page(mb, p["rib_x1"], p["rib_screw_y"], 0)
        s.text(px, py - 16, "H1", size=2.6, align="center")
        px, py = page(mb, p["rib_x2"], p["rib_screw_y"], 0)
        s.text(px, py - 16, "H2", size=2.6, align="center")
    rows = [["feature", "x", "y", "z", "size", "tol"],
            ["PCB slot", "-", "-", "10.78/12.83", "2.05 wide", "+0.10/0"],
            ["C-channel", "-0.4 / 180.4", "-", "34.6..40.6", "2.6 wide x 6.0 deep", "+/-0.1"],
            ["Rib pad top", "42 / 119", "27..47", "11.00", "8.00 above wall", "+/-0.05"],
            ["Rib relieved", "42 / 119", "rest", "6.00", "3.00 above wall", "+/-0.05"],
            ["End-plate port", "-0.4 / 180.4", "both ends", "6.0 / 32.0", "M3 core 2.5, 6.5 deep", "+/-0.1"],
            ["Keyhole", "30 / 150", "55.0", "through", "D8 / 4.5 slot", "+/-0.2"],
            ["DIN hole", "90.0", "42.5 / 67.5", "0..6.2", "M4 core 3.3", "+/-0.2"]]
    s.table(258, 112, rows, [24, 26, 25, 25, 28, 15], header=True, size=2.3)
    return s, [(shp, (0, 0, 1))]


def sheet_extrusion_profile(shp, g):
    p = g["p"]
    s = DL.Sheet(title="Extrusion - profile section A-A", part_no="ACA-ME-001",
                 material="6063-T5", finish="Type II black anodise", scale="2:1",
                 notes=[
                     "Section at Y = 95 (rib relieved). Between Y 27 and 47 the rib pad stands at "
                     "8.00 +/-0.05.",
                     "Tolerance chain (ISS-044): rib pad +/-0.05 + slot centre +/-0.10 = 0.15 mm "
                     "< 0.175 mm slot float.",
                     "slot_w 2.05 +0.10/0 measured after anodise (ISS-043); board 1.6 +/-0.10.",
                     "Extrusion tolerances EN 755-9: wall +/-0.15, twist <= 0.5 mm/m, straight 0.5/300.",
                     "Rear outer edges R2.0; front outer edges R0.8 (C-channel land is 1.2 mm).",
                 ])
    sec = slab(shp, 1, 95.0, 0.02)
    s.text(20, 285, "SECTION A-A - extrusion profile (scale 2:1)", size=4.5, bold=True)
    mv = add_view(s, "sec", sec, (0, 1, 0), 18, 140, 372, 100,
                  label="Section A-A, rib relieved (Y = 95)", scale=2.0)
    if mv is None:
        return s, []
    for f in sec.Faces:
        if f.Surface.__class__.__name__ == "Plane" and f.BoundBox.YLength < 0.05 \
                and f.BoundBox.XLength > 0.5:
            pts = [page(mv, v.Point.x, 0, v.Point.z) for v in f.OuterWire.Vertexes]
            s.polyline(pts, w=0.2, close=True, fill="grey")
    vis, _ = project(sec, (0, 1, 0))
    for pl in vis:
        s.polyline([(mv["ox"] + u * mv["s"], mv["oy"] + v * mv["s"]) for u, v, _ in pl], w=0.3)

    def px(x):
        return page(mv, x, 0, 0)[0]

    def pz(z):
        return page(mv, 0, 0, z)[1]

    s.dim_h(px(g["outer_x_min"]), px(g["outer_x_max"]), pz(0) - 10, "187.0 +/-0.2")
    s.dim_v(pz(0), pz(p["inner_front_z"]), px(g["outer_x_min"]) - 8, "40.6 +/-0.15")
    s.dim_v(pz(0), pz(p["wall_back"]), px(18), "3.0")
    s.dim_h(px(g["inner_x_min"]), px(g["outer_x_min"]), pz(p["wall_back"]) + 12, "5.0")
    s.dim_v(pz(p["slot_z_min"]), pz(p["slot_z_max"]), px(14), "2.05 +0.10/0")
    s.dim_h(px(p["slot_x_left"]), px(g["inner_x_min"]), pz(p["slot_z_min"]) - 8, "2.5")
    s.dim_h(px(p["rib_x1"] - p["rib_w"] / 2), px(p["rib_x1"] + p["rib_w"] / 2),
            pz(p["rib_relief_top_z"]) + 9, "6.0")
    s.dim_v(pz(p["wall_back"]), pz(p["rib_relief_top_z"]), px(p["rib_x1"] + 16), "3.0 +/-0.05")
    s.dim_h(px(p["din_band_x0"]), px(p["din_band_x1"]), pz(p["din_boss_t"]) + 9, "16.0")
    s.dim_v(pz(0), pz(p["din_boss_t"]), px(p["din_band_x1"] + 12), "6.5")
    x1, y1 = page(mv, p["cover_channel_x_right"], 0, p["cover_channel_z_floor"])
    s.leader(x1, y1, x1 - 78, y1 + 30, "C-channel 2.6 wide x 6.0 deep (M3 thread-forming)")
    x1, y1 = page(mv, p["rib_x1"], 0, p["rib_top_z"])
    s.leader(x1, y1, x1 - 30, y1 + 28, "rib pad at the pads: 8.00 +/-0.05, M3 at H1/H2, mask anodise")
    x1, y1 = page(mv, g["inner_x_min"], 0, p["inner_front_z"])
    s.leader(x1, y1, x1 + 80, y1 - 16, "cover contact strip (mask anodise)")
    return s, []


def sheet_cover(shp, g):
    p = g["p"]
    ped = g["pedestal"]
    s = DL.Sheet(title="Front cover", part_no="ACA-ME-002",
                 material="6061-T6 plate 3.0 mm (machined from 25 mm blank)",
                 finish="bead blast + Type II clear anodise; class A front face",
                 notes=[
                     "Thermal pedestal %s x %s, height %s +/-0.05, flatness 0.05, centred on the CM5 "
                     "SoC (%s, %s)." % (fmt(p["pedestal_xy"], 0), fmt(p["pedestal_xy"], 0),
                                        fmt(ped["height"], 2), fmt(ped["x"], 1), fmt(ped["y"], 1)),
                     "19 light-pipe holes: diameter +0.05/0, true position +/-0.05 (table below).",
                     "8 countersunk cover screws D6.0 x 90 deg on the extrusion C-channel axes.",
                     "Label recess 0.2 mm deep. Pedestal face masked, Ra 1.6, no anodise.",
                     "Pedestal bottom Z = %s; pad 1.0 mm compressed to %s mm (30 pct, check 5)."
                     % (fmt(ped["z_bottom"], 2), fmt(p["pad_installed_t"], 2)),
                 ])
    s.text(20, 285, "FRONT COVER - outside face, thermal pedestal, 19 light-pipe holes", size=4.5,
           bold=True)
    mv = add_view(s, "front", shp, (0, 0, 1), 10, 120, 196, 116,
                  label="Front view (outside) 1:1", scale=1.0, hidden=True)
    add_view(s, "iso", shp, (1, 1, 1), 212, 140, 196, 96, label="Isometric (outside)")
    sec = slab(shp, 1, ped["y"], 0.02)
    ms = add_view(s, "sec", sec, (0, 1, 0), 212, 62, 196, 58,
                  label="Section B-B through the pedestal 1:1", scale=1.0)
    if mv:
        a, b = page(mv, g["outer_x_min"], 0, 0), page(mv, g["outer_x_max"], 0, 0)
        s.dim_h(a[0], b[0], mv["oy"] - 8, "187.0 +/-0.1")
        a, b = page(mv, 0, g["ext_y0"], 0), page(mv, 0, g["ext_y1"], 0)
        s.dim_v(a[1], b[1], mv["ox"] - 6, "113.6 +/-0.1")
        r = g["label_recess"]
        px, py = page(mv, (r["x0"] + r["x1"]) / 2, r["y1"], 0)
        s.leader(px, py, px + 26, py + 14, "label recess 0.2 deep, %.0f x %.0f"
                 % (r["x1"] - r["x0"], r["y1"] - r["y0"]))
        led = g["leds"][0]
        px, py = page(mv, led["x"], led["y"], 0)
        s.leader(px, py, px + 24, py + 16, "light-pipe holes D3.1 / D2.1 (19x, table)")
        px, py = page(mv, p["cover_channel_x_right"], g["ext_y0"] + 25, 0)
        s.leader(px, py, px - 62, py + 34, "8x countersink D6.0 x 90 deg (ISO 14581 M3)")
        px, py = page(mv, ped["x"], ped["y"], 0)
        s.leader(px, py, px + 24, py + 30, "thermal pedestal 22 x 22 x %s (inside)"
                 % fmt(ped["height"], 2))
    if ms:
        a, b = page(ms, 0, 0, ped["z_bottom"]), page(ms, 0, 0, p["inner_front_z"])
        s.dim_v(a[1], b[1], ms["ox"] - 8, "20.80 +/-0.05")
        a, b = page(ms, 0, 0, p["inner_front_z"]), page(ms, 0, 0, p["inner_front_z"] + p["cover_t"])
        s.dim_v(a[1], b[1], ms["ox"] - 22, "3.0")
        a, b = page(ms, ped["x"] - ped["size"] / 2, 0, 0), page(ms, ped["x"] + ped["size"] / 2, 0, 0)
        s.dim_h(a[0], b[0], ms["oy"] + ms["h"] * ms["s"] + 10, "22.0")
    rows = [["ref", "x", "y", "hole D"]]
    for led in g["leds"]:
        rows.append([led["ref"], fmt(led["x"], 2), fmt(led["y"], 1), fmt(led["hole_d"], 2)])
    s.table(12, 106, rows, [40, 24, 22, 24], header=True, size=2.2, row_h=3.4)
    return s, [(shp, (0, 0, 1))]


def sheet_endplate(shp, g, edge):
    p = g["p"]
    pl = g["plate"][edge]
    direction = (0, -1, 0) if edge == "bottom" else (0, 1, 0)
    s = DL.Sheet(title="End plate %s" % edge,
                 part_no="ACA-ME-%s" % ("004" if edge == "bottom" else "003"),
                 material="5052-H32 2.0 mm sheet",
                 finish="bead blast + Type II black anodise; UV-printed white legends",
                 notes=["Flat pattern, outside face shown; X to the right, Z up.",
                        "Every opening = YAML cut-out + 0.30 mm per side (opening_rule).",
                        "Opening positions +/-0.1, sizes +0.1/0; corner countersinks D6.0 x 90 deg.",
                        "Bonding strips 5 mm wide on the extrusion face: mask, no anodise."]
                 + (["4 SMA/RP-SMA D-holes 6.4 x 5.8, >= 4 mm from every plate edge; the D13 "
                     "nut-driver envelope is free (export.py check 10).",
                     "SIM slot 14.6 x 2.8 and 2x M2 clinch nuts (PEM S-M2-0) for the SimCover."]
                    if edge == "top" else []))
    s.text(20, 285, "END PLATE %s - %d connector openings%s"
           % (edge.upper(), len(pl["openings"]),
              ", 4 SMA D-holes and the SIM slot" if edge == "top" else ""), size=4.5, bold=True)
    mv = add_view(s, "outside", shp, direction, 10, 130, 200, 100,
                  label="Outside view 1:1 (from %s)" % ("-Y" if edge == "bottom" else "+Y"),
                  scale=1.0)
    add_view(s, "iso", shp, (1, -1, 1) if edge == "bottom" else (1, 1, 1), 220, 150, 190, 90,
             label="Isometric (outside)")
    if mv:
        a, b = page(mv, g["outer_x_min"], 0, 0), page(mv, g["outer_x_max"], 0, 0)
        s.dim_h(a[0], b[0], mv["oy"] - 8, "187.0 +/-0.1")
        a, b = page(mv, 0, 0, 0), page(mv, 0, 0, p["outer_D"])
        s.dim_v(a[1], b[1], mv["ox"] - 6, "43.6 +/-0.1")
        a = page(mv, g["outer_x_max"] - 6, 0, 0)
        s.text(a[0] - 30, a[1] - 4, "z = PCB top (%.1f) + z_center" % p["pcb_top_z"], size=2.2)
    rows = [["ref", "x", "z", "W", "H", "note"]]
    for o in pl["openings"]:
        rows.append([o["ref"], fmt(o["x"], 2), fmt(o["z"], 2), fmt(o["w"], 2), fmt(o["h"], 2),
                     "cut-out %s x %s" % (fmt(o["cutout_w"], 1), fmt(o["cutout_h"], 1))])
    if edge == "top":
        for a in g["antennas"]:
            rows.append([a["ref"], fmt(a["x"], 2), fmt(a["z"], 2), fmt(p["ant_d_cut_w"], 1),
                         fmt(p["ant_d_cut_h"], 1), "D-cut, " + str(a["label"])])
        rows.append(["J_SIM", fmt(g["sim"]["x"], 2), fmt(g["sim"]["z"], 2),
                     fmt(g["sim"]["slot_w"], 2), fmt(g["sim"]["slot_h"], 2), "SIM slot"])
    s.table(12, 122, rows, [24, 22, 22, 18, 18, 52], header=True, size=2.3)
    return s, [(shp, direction)]


def sheet_simple(shp, g, name, part_no, material, finish, notes, views, leaders, scale_label):
    """Small part: one or two projected views, overall dims taken from the real
    projected bounding box, plus leader callouts."""
    s = DL.Sheet(title=name, part_no=part_no, material=material, finish=finish, notes=notes,
                 scale=scale_label)
    s.text(20, 285, name.upper(), size=4.5, bold=True)
    mvs = []
    x = 20
    for tag, direction, scale in views:
        mvs.append(add_view(s, tag, shp, direction, x, 130, 120, 110, label=tag, scale=scale))
        x += 140
    for i, mv in enumerate(mvs):
        if mv is None:
            continue
        x0 = mv["ox"] + mv["u0"] * mv["s"]
        x1 = mv["ox"] + (mv["u0"] + mv["w"]) * mv["s"]
        y0 = mv["oy"] + mv["v0"] * mv["s"]
        y1 = mv["oy"] + (mv["v0"] + mv["h"]) * mv["s"]
        s.dim_h(x0, x1, y0 - 9 - 5 * i, "%.1f" % mv["w"])
        s.dim_v(y0, y1, x0 - 9 - 5 * i, "%.1f" % mv["h"])
    for vi, pt, off, text in leaders:
        mv = mvs[vi]
        if mv is None:
            continue
        px, py = page(mv, *pt)
        s.leader(px, py, px + off[0], py + off[1], text)
    return s, [(shp, views[0][1])]


def sheet_assembly(doc, g, shapes, exploded=False):
    p = g["p"]
    s = DL.Sheet(title="Assembly - exploded" if exploded else "Assembly",
                 part_no="ACA-ME-000", material="see BOM", finish="see BOM",
                 scale="1:2" if not exploded else "not to scale",
                 notes=[] if exploded else [
                     "Torques: M3 into aluminium 0.8 Nm, M4 1.5 Nm (thread-forming, A2 stainless).",
                     "Order: PCB into the slots, H1/H2 rib screws, bottom plate, SIM cover, top plate, "
                     "bulkheads, thermal pad, cover, light pipes / DIN clip / labels.",
                     "FE path: H1/H2 masked rib pads -> ribs -> back wall; masked cover and end "
                     "strips; 2 serrated washers on diagonal end-plate screws.",
                 ])
    if exploded:
        offs = {"Extrusion": (0, 0, 0), "FrontCover": (0, 0, 95), "EndPlateTop": (0, 65, 0),
                "EndPlateBottom": (0, -65, 0), "SimCover": (0, 100, 0), "PwrPlunger": (0, -105, 0)}
        parts = {}
        for name, off in offs.items():
            sh = shapes[name].copy()
            sh.translate(Vector(*off))
            parts[name] = sh
        comp = Part.makeCompound(list(parts.values()))
        s.text(20, 285, "ASSEMBLY - EXPLODED ISOMETRIC (assembly steps on the next page)",
               size=4.5, bold=True)
        mv = add_view(s, "iso", comp, (1, -1, 1), 15, 50, 258, 220, label="")
        if mv:
            for i, name in enumerate(offs, start=1):
                vis, _ = project(parts[name], (1, -1, 1))
                pts = [pt for pl in vis for pt in pl]
                if not pts:
                    continue
                cu = (min(q[0] for q in pts) + max(q[0] for q in pts)) / 2
                cv = (min(q[1] for q in pts) + max(q[1] for q in pts)) / 2
                px = mv["ox"] + cu * mv["s"]
                py = mv["oy"] + cv * mv["s"]
                s.circle(px, py, 3.2, w=0.3)
                s.text(px, py - 1.1, str(i), size=3.0, align="center")
        rows = [["item", "qty", "part", "material / finish"],
                ["1", "1", "Extrusion", "6063-T5, black anodise"],
                ["2", "1", "FrontCover", "6061-T6, clear anodise"],
                ["3", "1", "EndPlateTop", "5052-H32, black anodise"],
                ["4", "1", "EndPlateBottom", "5052-H32, black anodise"],
                ["5", "1", "SimCover", "5052-H32, black anodise"],
                ["6", "1", "PwrPlunger", "POM"],
                ["7", "8", "SC_COVER M3x8", "A2, ISO 14581"],
                ["8", "8", "SC_ENDPLATE M3x8", "A2, ISO 14581"],
                ["9", "2", "SC_RIB M3x8", "A2 + serrated washer"],
                ["10", "2", "SC_DIN M4x6", "A2, ISO 7380"],
                ["11", "2", "SC_SIM M2x6", "A2 + M2 clinch nut"],
                ["12", "19", "Light pipes D3/D2", "PC, %.1f mm" % g["lp_length"]],
                ["13", "4", "SMA bulkheads", "brass, gold"],
                ["14", "1", "Thermal pad 22x22x1.0", "gap pad 3 W/mK"],
                ["15", "1", "DIN clip TS35", "PA66/POM"],
                ["16", "1", "PCB (EE build)", "Acadia rev-A"]]
        s.table(280, 245, rows, [11, 9, 50, 52], header=True, size=2.2, row_h=4.0)
    else:
        s.text(20, 285, "ASSEMBLY - front, side and top views (PCB placeholder included)",
               size=4.5, bold=True)
        add_view(s, "front", Part.makeCompound([shapes["FrontCover"], shapes["PCB"]]), (0, 0, 1),
                 12, 120, 130, 120, label="Front 1:2", scale=0.5)
        add_view(s, "side", Part.makeCompound(list(shapes.values())), (1, 0, 0),
                 150, 120, 60, 120, label="Side (X+) 1:2", scale=0.5)
        add_view(s, "top", Part.makeCompound(list(shapes.values())), (0, 1, 0),
                 220, 120, 130, 120, label="Top (Y+) 1:2", scale=0.5)
        s.text(12, 100, "Overall 187.0 x 117.6 x 43.6 mm: extrusion 187.0 x 113.6 x 40.6, "
                        "cover 3.0, end plates 2.0 each.", size=2.8)
        s.text(12, 93, "PCB datum: board bottom Z = wall_back + pcb_z = %.1f mm; board top Z = %.1f mm; "
                       "cover inner face Z = %.1f mm."
               % (g["pcb"]["z0"], p["pcb_top_z"], p["inner_front_z"]), size=2.8)
        s.text(12, 86, "PCB source: %s" % ("output/3d/Acadia.step" if os.path.exists(AP.PCB_STEP)
                                           else "placeholder 180 x 110 x 1.6 (EE STEP not present)"),
               size=2.8)
    return s, []


def sheet_assembly_steps(doc, g, shapes):
    p = g["p"]
    s = DL.Sheet(title="Assembly instructions", part_no="ACA-ME-000",
                 material="see BOM", finish="see BOM", notes=[])
    s.text(20, 285, "ASSEMBLY INSTRUCTIONS (rev-A)", size=4.5, bold=True)
    steps = [
        "1   Slide the PCB into the extrusion slots from the +Y end; the board rides on the rib pads.",
        "2   Fit 2x M3x8 ISO 7380 + serrated washers at H1 (42, 37) and H2 (119, 37). Torque 0.8 Nm.",
        "    This is the FE bond: plated H pad on the masked rib pad.",
        "3   Fit the bottom end plate, 4x M3x8 ISO 14581, 0.8 Nm; 2 diagonal screws with serrated",
        "    washers for bonding. Verify the 0.3 mm gap at every connector face.",
        "4   Fit the SimCover with 2x M2x6 if a SIM is used; the latched card stands 0.5 mm proud.",
        "5   Fit the top end plate, 4x M3x8, 0.8 Nm. Push the power plunger in from outside.",
        "6   Fit the 4 SMA/RP-SMA bulkheads with an 8 mm nut driver (D13 envelope, unobstructed).",
        "7   Place the 1.0 mm thermal pad on the CM5 SoC (22 x 22, >= 3 W/mK).",
        "8   Fit the front cover, 8x M3x8 ISO 14581, 0.8 Nm cross pattern; verify the pad is",
        "    compressed to 0.7 mm (30 pct) and the cover seats on the side-wall strips.",
        "9   Press in the light pipes flush with the front face (D3 status, D2 channel).",
        "10  Fit the DIN clip (2x M4x6, 1.5 Nm) and apply the rating, front and end-plate labels.",
    ]
    y = 262.0
    for line in steps:
        s.text(22, y, line, size=3.4)
        y -= 6.2
    y -= 4
    s.text(22, y, "Acceptance: fit check with a real assembled PCB (export.py, 0 failures); IP20 "
                  "D12.5 mm sphere test on every opening;", size=3.2)
    s.text(22, y - 7, "thermocouple test per enclosure/docs/thermal.md (pedestal, cover centre, "
                      "CM5 vcgencmd at 25 and 40 degC ambient, 60 min).", size=3.2)
    s.text(22, y - 16, "Datums: PCB bottom Z = %.1f mm, cover inner face Z = %.1f mm, overall "
                       "187.0 x 117.6 x 43.6 mm." % (p["pcb_origin_z"], p["inner_front_z"]), size=3.2)
    return s


# --------------------------------------------------------------------------
# DXF
# --------------------------------------------------------------------------
def write_techdraw_dxf(path, jobs):
    """DXF R12 from TechDraw's own HLR projection (TechDraw.projectToDXF)."""
    blocks, layers = [], set()
    for shape, direction in jobs:
        txt = TechDraw.projectToDXF(shape, Vector(*direction))
        lines = txt.split("\n")
        out, i = [], 0
        while i + 1 < len(lines):
            code, val = lines[i].strip(), lines[i + 1]
            try:
                icode = int(code)
            except ValueError:
                i += 2
                continue
            if icode == 8:
                layers.add(val.strip())
            out += [code, val]
            i += 2
        blocks += out
    layers = layers or {"sheet_layer"}
    hdr = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "0", "ENDSEC"]
    tables = ["0", "SECTION", "2", "TABLES",
              "0", "TABLE", "2", "LTYPE", "70", "1",
              "0", "LTYPE", "2", "CONTINUOUS", "70", "0", "3", "Solid line",
              "72", "65", "73", "0", "40", "0.0", "0", "ENDTAB",
              "0", "TABLE", "2", "LAYER", "70", str(len(layers))]
    for name in sorted(layers):
        tables += ["0", "LAYER", "2", name, "70", "0", "62", "7", "6", "CONTINUOUS"]
    tables += ["0", "ENDTAB", "0", "ENDSEC"]
    body = ["0", "SECTION", "2", "ENTITIES"] + blocks + ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w", encoding="ascii", errors="replace") as fh:
        fh.write("\n".join(hdr + tables + body) + "\n")


def write_own_dxf(path, views):
    out = ["0", "SECTION", "2", "ENTITIES"]
    for name, vis, hid in views:
        for layer, pls in (("VISIBLE", vis), ("HIDDEN", hid)):
            for pl in pls:
                for i in range(len(pl) - 1):
                    out += ["0", "LINE", "8", layer,
                            "10", "%.4f" % pl[i][0], "20", "%.4f" % pl[i][1], "30", "0.0",
                            "11", "%.4f" % pl[i + 1][0], "21", "%.4f" % pl[i + 1][1], "31", "0.0"]
    out += ["0", "ENDSEC", "0", "EOF"]
    with open(path, "w", encoding="ascii") as fh:
        fh.write("\n".join(out) + "\n")


# --------------------------------------------------------------------------
# labels (1:1 artwork)
# --------------------------------------------------------------------------
def labels(g):
    p = g["p"]
    out = []
    r = g["label_recess"]
    w, h = r["x1"] - r["x0"] + 4, r["y1"] - r["y0"] + 4
    s = DL.Sheet(width=w, height=h, title="Front label 1:1", part_no="ACA-LBL-001",
                 material="polyester 0.2 mm", finish="printed, matte laminate, UL 969", notes=[])
    s.ops = []
    s.rect(0.5, 0.5, w - 0.5, h - 0.5, w=0.2)
    s.text(w / 2, h - 10, "Acadia", size=8.0, align="center", bold=True)
    s.text(w / 2, h - 16, "building automation gateway", size=2.6, align="center")
    for led in g["leds"]:
        x = led["x"] - r["x0"] + 2
        y = led["y"] - r["y0"] + 2
        legend = led["ref"].replace("LED_", "")
        s.circle(x, y, led["hole_d"] / 2 + 0.6, w=0.15)
        s.text(x, y - (3.4 if led["status"] else 3.0), legend,
               size=2.2 if led["status"] else 1.9, align="center")
    out.append((os.path.join(AP.LABEL_DIR, "front-label"), s))

    for edge in ("top", "bottom"):
        pl = g["plate"][edge]
        s = DL.Sheet(width=p["outer_W"], height=p["outer_D"],
                     title="%s end-plate legend 1:1" % edge,
                     part_no="ACA-LBL-002" if edge == "top" else "ACA-LBL-003",
                     material="UV print on anodised 5052", finish="white ink, UL 969", notes=[])
        s.ops = []
        for o in pl["openings"]:
            yy = p["outer_D"] - o["z"] + o["h"] / 2 + 1.4
            if o["ref"] == "J_PWR":
                s.text(o["x"], yy + 3.2, "24 V DC - NO AC", size=2.2, align="center", bold=True)
            if o["ref"] == "SW_PWR":
                s.text(o["x"], yy, "PWR", size=2.0, align="center")
            elif o["ref"] == "SW_SVC":
                s.text(o["x"] + 3.5, yy, "BOOT", size=2.0)
            else:
                s.text(o["x"], yy, (o["label"] or o["ref"]), size=1.7, align="center")
        if edge == "top":
            for a in g["antennas"]:
                s.text(a["x"], p["outer_D"] - a["z"] - p["ant_d_cut_h"] / 2 - 1.6,
                       str(a["label"]), size=1.9, align="center")
            s.text(g["sim"]["x"], p["outer_D"] - g["sim"]["z"] + 4.5, "SIM", size=2.2,
                   align="center")
        else:
            s.text(p["outer_W"] / 2, 3.0, "Acadia rev-A    SN: ____________", size=2.4,
                   align="center")
        out.append((os.path.join(AP.LABEL_DIR, "%s-endplate-legend" % edge), s))

    s = DL.Sheet(width=70, height=32, title="Rating label 1:1", part_no="ACA-LBL-004",
                 material="polyester, laser printable", finish="UL 969", notes=[])
    s.ops = []
    s.rect(0.3, 0.3, 69.7, 31.7, w=0.2)
    lines = [("Acadia  building automation gateway", 3.0, True),
             ("12-30 V DC, 60 W   (24 V AC NOT supported)", 2.4, False),
             ("IP20  |  0-50 degC ambient", 2.4, False),
             ("Full load derates above 25 degC", 2.2, False),
             ("CE  UKCA  FCC  WEEE   [RoHS]", 2.2, False),
             ("Contains FCC ID: ____________", 2.0, False),
             ("Soccentric  |  www.example.com/support", 2.0, False),
             ("SN: ______________  rev A", 2.0, False)]
    y = 28.0
    for text, size, bold in lines:
        s.text(2.0, y, text, size=size, bold=bold)
        y -= 3.3
    out.append((os.path.join(AP.LABEL_DIR, "rating-label"), s))
    return out


# --------------------------------------------------------------------------
def main():
    AP.ensure_dirs()
    g = AP.geometry()
    p = g["p"]
    doc = App.openDocument(AP.FCSTD)
    shapes = {n: doc.getObject(n).Shape for n in MANUFACTURED}
    shapes["PCB"] = doc.getObject("PCB").Shape if doc.getObject("PCB") else Part.makeCompound([])
    plunger_z = [o for o in g["openings"] if o["ref"] == "SW_PWR"][0]["z"]
    print("drawings: model loaded")

    sheets = [
        ("extrusion", sheet_extrusion_machined(shapes["Extrusion"], g)),
        ("extrusion-profile", sheet_extrusion_profile(shapes["Extrusion"], g)),
        ("front-cover", sheet_cover(shapes["FrontCover"], g)),
        ("end-plate-top", sheet_endplate(shapes["EndPlateTop"], g, "top")),
        ("end-plate-bottom", sheet_endplate(shapes["EndPlateBottom"], g, "bottom")),
        ("sim-cover", sheet_simple(
            shapes["SimCover"], g, "SIM cover", "ACA-ME-005", "5052-H32 1.0 mm",
            "bead blast + black anodise",
            ["Card pocket 0.7 mm deep on the inside face; the latched card stands 0.5 mm proud.",
             "2x D2.2 clearance for M2x6 into the clinch nuts in the top plate.",
             "Edge break 0.4 mm all round."],
            [("outside (from +Y)", (0, 1, 0), 5.0), ("section A-A (from +X)", (1, 0, 0), 5.0)],
            [(0, (g["sim"]["x"] + p["simcover_l"] / 2 - 2.0, 0, g["sim"]["z"]),
              (12, 18), "2x D2.2 thru"),
             (1, (0, p["endplate_top_y1"] + p["simcover_t"] / 2, g["sim"]["z"]),
              (10, 20), "card pocket 13 x 4 x 0.7 on the inside face")], "5:1")),
        ("pwr-plunger", sheet_simple(
            shapes["PwrPlunger"], g, "Power plunger", "ACA-ME-006", "POM (acetal)", "natural",
            ["Stem D4.0 through a D4.6 bore (0.30 mm radial gap).",
             "Collar D7.0 x 1.0 inside the plate = captive shoulder.",
             "Nose 0.30 mm from the SW_PWR actuator at rest; switch travel + 0.2 mm available."],
            [("side (from +X)", (1, 0, 0), 6.0), ("end (from -Y)", (0, -1, 0), 6.0)],
            [(0, (0, g["plate"]["bottom"]["outer_face"] + 0.5, plunger_z),
              (14, 22), "collar D%.1f x %.1f (captive)" % (p["plunger_collar_d"],
                                                            p["plunger_collar_t"])),
             (1, (0, 0, plunger_z),
              (10, 26), "stem D%.1f, nose %.1f mm from the switch actuator"
              % (p["plunger_stem_d"], p["plunger_gap"]))], "6:1")),
    ]
    produced = []
    for key, (sheet, dxfjobs) in sheets:
        base = os.path.join(AP.DRAW_DIR, key)
        sheet.save_svg(base + ".svg")
        sheet.save_pdf().save(base + ".pdf")
        produced += [base + ".svg", base + ".pdf"]
        if dxfjobs:
            DXF_JOBS.append((base + ".dxf", dxfjobs))

    for fname, jobs_list in DXF_JOBS:
        try:
            write_techdraw_dxf(fname, jobs_list)
            txt = open(fname, encoding="ascii", errors="replace").read()
            n = sum(txt.count(marker) for marker in ("\nAcDbLine\n", "\nAcDbCircle\n",
                                                     "\nAcDbArc\n", "\nAcDbPolyline\n"))
            if n < 5:
                raise RuntimeError("only %d projected entities" % n)
        except Exception as exc:
            print("  TechDraw DXF failed for %s (%s) - writing projected DXF" % (fname, exc))
            views = [(os.path.basename(fname), *project(sh, d)) for sh, d in jobs_list]
            write_own_dxf(fname, views)
        produced.append(fname)

    asm, _ = sheet_assembly(doc, g, shapes, exploded=False)
    base = os.path.join(AP.DRAW_DIR, "Acadia-assembly")
    asm.save_svg(base + ".svg")
    asm.save_pdf().save(base + ".pdf")
    produced += [base + ".svg", base + ".pdf"]

    ex1, _ = sheet_assembly(doc, g, shapes, exploded=True)
    ex2 = sheet_assembly_steps(doc, g, shapes)
    writer = DL.PdfWriter()
    for sh in (ex1, ex2):
        writer.pages.extend(sh.save_pdf().pages)
    writer.save(os.path.join(AP.DRAW_DIR, "Acadia-assembly-instructions.pdf"))
    ex1.save_svg(os.path.join(AP.DRAW_DIR, "Acadia-assembly-exploded.svg"))
    produced += [os.path.join(AP.DRAW_DIR, "Acadia-assembly-instructions.pdf"),
                 os.path.join(AP.DRAW_DIR, "Acadia-assembly-exploded.svg")]

    for base_path, sheet in labels(g):
        sheet.save_svg(base_path + ".svg")
        sheet.save_pdf().save(base_path + ".pdf")
        produced += [base_path + ".svg", base_path + ".pdf"]

    ok = True
    for f in produced:
        if not os.path.exists(f) or os.path.getsize(f) < 500:
            print("MISSING/EMPTY:", f)
            ok = False
    print("drawings: %d files written, all_present=%s" % (len(produced), ok))
    return 0 if ok else 1


# freecadcmd runs a script with __name__ == the file stem; note that sys.exit()
# drops buffered stdout in freecadcmd, so flush before exiting (the exit code
# still reaches the shell, which is what the CI gate uses).
try:
    _rc = main()
except SystemExit:
    raise
except Exception:
    traceback.print_exc()
    sys.stdout.flush()
    sys.exit(1)
sys.stdout.flush()
sys.exit(_rc)
