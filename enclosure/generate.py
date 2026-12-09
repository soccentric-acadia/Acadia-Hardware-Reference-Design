#!/usr/bin/env python3
"""Acadia rev-A enclosure - model generator (headless FreeCAD).

    freecadcmd enclosure/generate.py

Builds ``enclosure/Acadia-Enclosure.FCStd`` from an empty document:

    Extrusion      U-channel aluminium profile, cut to ext_len, CNC secondary ops
    FrontCover     3.0 mm plate + CM5 thermal pedestal, light-pipe holes, label recess
    EndPlateBottom 2.0 mm sheet with every bottom-edge opening + plunger/pinhole
    EndPlateTop    2.0 mm sheet with every top-edge opening, 4 SMA D-holes, SIM slot
    SimCover       1.0 mm SIM slot cover with card pocket
    PwrPlunger     POM button plunger

plus purchased-part placeholders, PCB (STEP from the EE build if present, else a
180 x 110 x 1.6 placeholder) and the named bonding-face (anodise mask) groups.

Every number comes from ``params.csv`` or ``soccentric-acadia-interface.yaml``
(see acadia_params.py).  Only Part primitives, booleans/fuses and extrusions of
script-built wires are used - no GUI, no sketches, no magic numbers.
"""

from __future__ import annotations

import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import acadia_params as AP  # noqa: E402

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector  # noqa: E402

EPS = 1e-4
LOG = []


def log(msg):
    LOG.append(msg)
    print(msg)


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def cyl_z(r, x, y, z0, z1):
    return Part.makeCylinder(r, z1 - z0, Vector(x, y, z0), Vector(0, 0, 1))


def cyl_y(r, x, z, y0, y1):
    return Part.makeCylinder(r, y1 - y0, Vector(x, y0, z), Vector(0, 1, 0))


def cyl_x(r, y, z, x0, x1):
    return Part.makeCylinder(r, x1 - x0, Vector(x0, y, z), Vector(1, 0, 0))


def cone_z(r0, r1, z0, h, x, y):
    """Cone from r0 at z0 to r1 at z0+h, axis +Z."""
    return Part.makeCone(r0, r1, h, Vector(x, y, z0), Vector(0, 0, 1))


def cone_y(r0, r1, y0, h, x, z):
    return Part.makeCone(r0, r1, h, Vector(x, y0, z), Vector(0, 1, 0))


def prism(pts_xz, y0, length):
    """Extrude a closed X-Z polygon along +Y."""
    wire = Part.makePolygon([Vector(x, y0, z) for x, z in pts_xz], True)
    return Part.Face(wire).extrude(Vector(0, length, 0))


def fuse(shapes):
    shapes = [s for s in shapes if s is not None and not s.isNull()]
    out = shapes[0].multiFuse(shapes[1:]) if len(shapes) > 1 else shapes[0]
    try:
        out = out.removeSplitter()
    except Exception:
        pass
    return out


def cut(shape, tools):
    tools = [t for t in tools if t is not None and not t.isNull()]
    if not tools:
        return shape
    tool = tools[0].multiFuse(tools[1:]) if len(tools) > 1 else tools[0]
    out = shape.cut(tool)
    try:
        out = out.removeSplitter()
    except Exception:
        pass
    return out


def _line_edges(shape, axis, value, tol=1e-6):
    """Straight edges lying in the plane coord[axis] == value."""
    out = []
    for e in shape.Edges:
        if len(e.Vertexes) != 2:
            continue
        if all(abs(v.Point[axis] - value) < tol for v in e.Vertexes):
            out.append(e)
    return out


def try_fillet(shape, radius, edges, what):
    if not edges:
        log("  [fillet] %s: no edges found - skipped" % what)
        return shape
    try:
        out = shape.makeFillet(radius, edges)
        log("  [fillet] %s: r%.2f on %d edge(s)" % (what, radius, len(edges)))
        return out
    except Exception as exc:  # OCCT refuses, keep the sharp edge
        log("  [fillet] %s FAILED (r%.2f): %s - edge left sharp (logged deviation)"
            % (what, radius, exc))
        return shape


def try_chamfer(shape, size, edges, what):
    if not edges:
        return shape
    try:
        out = shape.makeChamfer(size, edges)
        log("  [chamfer] %s: %.2f on %d edge(s)" % (what, size, len(edges)))
        return out
    except Exception as exc:
        log("  [chamfer] %s FAILED (%.2f): %s - edge left sharp (logged deviation)"
            % (what, size, exc))
        return shape


# --------------------------------------------------------------------------
# 7.2 / 7.3 / 7.4  extrusion
# --------------------------------------------------------------------------
def extrusion_profile_polygon(g):
    p = g["p"]
    ox0, ox1 = p["outer_x_min"], p["outer_x_max"]
    ix0, ix1 = p["inner_x_min"], p["inner_x_max"]
    wb, ifz = p["wall_back"], p["inner_front_z"]
    rt, drt = p["rib_top_z"], p["rib_relief_top_z"]
    r1, r2, rw = p["rib_x1"], p["rib_x2"], p["rib_w"]
    d0, d1, db = p["din_band_x0"], p["din_band_x1"], p["din_boss_t"]
    return [
        (ox0, 0.0), (ox1, 0.0), (ox1, ifz), (ix1, ifz), (ix1, wb),
        (r2 + rw / 2, wb), (r2 + rw / 2, rt), (r2 - rw / 2, rt), (r2 - rw / 2, wb),
        (d1, wb), (d1, db), (d0, db), (d0, wb),
        (r1 + rw / 2, wb), (r1 + rw / 2, rt), (r1 - rw / 2, rt), (r1 - rw / 2, wb),
        (ix0, wb), (ix0, ifz), (ox0, ifz),
    ]


def build_extrusion(g):
    p = g["p"]
    y0, y1 = g["ext_y0"], g["ext_y1"]
    shape = prism(extrusion_profile_polygon(g), y0, p["ext_len"])
    log("  profile extruded: %d edges, %.3f mm long" % (len(shape.Edges), p["ext_len"]))

    # outer radii: 2.0 on the rear (DIN/wall) edges, 0.8 on the front edges
    # (the cover C-channel leaves only a 1.2 mm land at the front - see docs/deviations.md)
    back = _line_edges(shape, 1, y0)[0:0]  # placeholder to keep API symmetrical
    rear = []
    for e in shape.Edges:
        bb = e.BoundBox
        if bb.XLength < EPS and bb.ZLength < EPS and bb.YLength > 1.0:
            if abs(bb.ZMin) < EPS:
                rear.append(e)
    shape = try_fillet(shape, p["fillet_out"], rear, "rear outer edges")
    front = []
    for e in shape.Edges:
        bb = e.BoundBox
        if bb.XLength < EPS and bb.ZLength < EPS and bb.YLength > 1.0:
            if abs(bb.ZMax - p["inner_front_z"]) < EPS:
                front.append(e)
    shape = try_fillet(shape, p["fillet_out_front"], front, "front outer edges")
    del back

    tools = []
    # 7.2 PCB slots
    tools.append(box(p["slot_x_left"], g["inner_x_min"], y0 - 1, y1 + 1,
                     p["slot_z_min"], p["slot_z_max"]))
    tools.append(box(g["inner_x_max"], p["slot_x_right"], y0 - 1, y1 + 1,
                     p["slot_z_min"], p["slot_z_max"]))
    # 7.2 continuous C-channel cover screw port along each side-wall top
    for xc in (p["cover_channel_x_left"], p["cover_channel_x_right"]):
        w = p["screwport_d"]
        tools.append(box(xc - w / 2, xc + w / 2, y0 - 1, y1 + 1,
                         p["cover_channel_arc_z"], p["inner_front_z"] + 1))
        tools.append(cyl_y(w / 2, xc, p["cover_channel_arc_z"], y0 - 1, y1 + 1))
    # 7.4 ribs milled down outside the pads
    for xc in (p["rib_x1"], p["rib_x2"]):
        lo, hi = xc - p["rib_w"] / 2, xc + p["rib_w"] / 2
        tools.append(box(lo, hi, y0 - 1, p["rib_pad_y1"],
                         p["rib_relief_top_z"], p["rib_top_z"] + 1))
        tools.append(box(lo, hi, p["rib_pad_y2"], y1 + 1,
                         p["rib_relief_top_z"], p["rib_top_z"] + 1))
    # 7.4 M3 tapped holes in the rib pads (H1/H2)
    for s in g["rib_screws"]:
        tools.append(cyl_z(s["hole_d"] / 2, s["x"], s["y"],
                           p["rib_top_z"] - s["depth"], p["rib_top_z"] + 1))
    # 7.4 DIN clip M4 tapped holes in the boss band
    for s in g["din_screws"]:
        tools.append(cyl_z(s["hole_d"] / 2, s["x"], s["y"], -1, s["depth"]))
    # 7.4 keyhole slots through the back wall
    for xk in (p["keyhole_x1"], p["keyhole_x2"]):
        tools.append(cyl_z(p["keyhole_d1"] / 2, xk, p["keyhole_y"], -1, p["wall_back"] + 1))
        tools.append(box(xk - p["keyhole_d2"] / 2, xk + p["keyhole_d2"] / 2,
                         p["keyhole_y"], p["keyhole_y"] + p["keyhole_slot_len"],
                         -1, p["wall_back"] + 1))
    # 7.4 plain screw-port ends for the end plates (drilled along Y into the ends)
    for xc in (p["cover_channel_x_left"], p["cover_channel_x_right"]):
        for zc in (p["endplate_screw_z1"], p["endplate_screw_z2"]):
            tools.append(cyl_y(p["tap_drill_M3"] / 2, xc, zc, y0, y0 + p["endplate_screw_depth"]))
            tools.append(cyl_y(p["tap_drill_M3"] / 2, xc, zc, y1 - p["endplate_screw_depth"], y1))
    shape = cut(shape, tools)
    log("  secondary ops: %d cutting tools applied" % len(tools))
    return shape


# --------------------------------------------------------------------------
# 7.5 front cover
# --------------------------------------------------------------------------
def build_front_cover(g):
    p = g["p"]
    z0 = p["inner_front_z"]
    z1 = z0 + p["cover_t"]
    y0, y1 = g["ext_y0"], g["ext_y1"]
    ox0, ox1 = p["outer_x_min"], p["outer_x_max"]

    plate = box(ox0, ox1, y0, y1, z0, z1)
    ped = g["pedestal"]
    hs = ped["size"] / 2
    pedestal = box(ped["x"] - hs, ped["x"] + hs, ped["y"] - hs, ped["y"] + hs,
                   ped["z_bottom"], ped["z_top"])
    shape = fuse([plate, pedestal])
    log("  pedestal %.1f x %.1f x %.2f mm at (%.1f, %.1f)"
        % (p["pedestal_xy"], p["pedestal_xy"], ped["height"], ped["x"], ped["y"]))

    # edge break on the outer perimeter
    edges = []
    for e in shape.Edges:
        bb = e.BoundBox
        if bb.ZLength < EPS and (abs(bb.ZMin - z0) < EPS or abs(bb.ZMin - z1) < EPS) \
                and (bb.XLength > 1.0 or bb.YLength > 1.0):
            if abs(bb.XMin - ox0) < EPS or abs(bb.XMax - ox1) < EPS \
                    or abs(bb.YMin - y0) < EPS or abs(bb.YMax - y1) < EPS:
                edges.append(e)
    shape = try_chamfer(shape, p["edge_break"], edges, "cover outer perimeter")

    tools = []
    # light-pipe holes for every YAML LED
    for led in g["leds"]:
        tools.append(cyl_z(led["hole_d"] / 2, led["x"], led["y"], z0 - 1, z1 + 1))
    # countersunk cover screws over the C-channels
    for s in g["cover_screws"]:
        tools.append(cyl_z(p["cover_screw_d"] / 2, s["x"], s["y"], z0 - 1, z1 + 1))
        tools.append(cone_z(p["cover_screw_d"] / 2, p["cover_csk_d"] / 2,
                            z1 - p["cover_csk_depth"], p["cover_csk_depth"] + 0.01,
                            s["x"], s["y"]))
    # label recess
    r = g["label_recess"]
    tools.append(box(r["x0"], r["x1"], r["y0"], r["y1"], z1 - r["depth"], z1 + 1))
    shape = cut(shape, tools)
    log("  %d light-pipe holes, %d countersunk cover screws, label recess %.0f x %.0f x %.2f"
        % (len(g["leds"]), len(g["cover_screws"]),
           r["x1"] - r["x0"], r["y1"] - r["y0"], r["depth"]))
    return shape


# --------------------------------------------------------------------------
# 7.6 end plates
# --------------------------------------------------------------------------
def build_end_plate(g, edge):
    p = g["p"]
    pl = g["plate"][edge]
    y0, y1 = pl["y0"], pl["y1"]
    shape = box(p["outer_x_min"], p["outer_x_max"], y0, y1, 0, p["outer_D"])
    log("  %s plate %.1f x %.1f x %.2f mm" % (edge, p["outer_W"], p["outer_D"], p["endplate_t"]))

    # edge break on the perimeter
    edges = []
    for e in shape.Edges:
        bb = e.BoundBox
        if bb.YLength < EPS and (bb.XLength > 1.0 or bb.ZLength > 1.0):
            edges.append(e)
    shape = try_chamfer(shape, p["edge_break"], edges, "%s plate perimeter" % edge)

    tools = []
    for o in pl["openings"]:
        tools.append(box(o["x"] - o["w"] / 2, o["x"] + o["w"] / 2, y0 - 1, y1 + 1,
                         o["z"] - o["h"] / 2, o["z"] + o["h"] / 2))
    log("  %d connector openings cut" % len(pl["openings"]))

    # countersunk M3 corner screws onto the extrusion screw ports
    outer_face = pl["outer_face"]
    for s in g["endplate_screws"]:
        if s["edge"] != edge:
            continue
        tools.append(cyl_y(p["endplate_screw_d"] / 2, s["x"], s["z"], y0 - 1, y1 + 1))
        if edge == "bottom":
            tools.append(cone_y(p["endplate_screw_d"] / 2, p["cover_csk_d"] / 2,
                                outer_face + p["cover_csk_depth"], p["cover_csk_depth"] + 0.01,
                                s["x"], s["z"]))
        else:
            tools.append(cone_y(p["endplate_screw_d"] / 2, p["cover_csk_d"] / 2,
                                outer_face - p["cover_csk_depth"], p["cover_csk_depth"] + 0.01,
                                s["x"], s["z"]))

    if edge == "top":
        # antenna bulkhead D-holes (circle 6.4 with two flats 5.8 apart)
        for a in g["antennas"]:
            # D-hole: circle D6.4 truncated by two flats 5.8 apart (across flats)
            disc = cyl_y(p["ant_d_cut_w"] / 2, a["x"], a["z"], y0 - 2, y1 + 2)
            band = box(a["x"] - p["ant_d_cut_w"], a["x"] + p["ant_d_cut_w"], y0 - 2, y1 + 2,
                       a["z"] - p["ant_d_cut_h"] / 2, a["z"] + p["ant_d_cut_h"] / 2)
            tools.append(disc.common(band))
        log("  %d antenna D-holes %.1f x %.1f mm" % (len(g["antennas"]),
                                                     p["ant_d_cut_w"], p["ant_d_cut_h"]))
        # SIM slot + 2 M2 tapped holes with clinch-nut counterbores
        s = g["sim"]
        tools.append(box(s["x"] - s["slot_w"] / 2, s["x"] + s["slot_w"] / 2, y0 - 1, y1 + 1,
                         s["z"] - s["slot_h"] / 2, s["z"] + s["slot_h"] / 2))
        for x in s["nut_x"]:
            tools.append(cyl_y(p["sim_tap_d"] / 2, x, s["z"], y0 - 1, y1 + 1))
            tools.append(cyl_y(p["sim_nut_cb_d"] / 2, x, s["z"],
                               y0, y0 + p["sim_nut_cb_depth"]))
        log("  SIM slot %.1f x %.1f mm + 2 x M2 clinch-nut holes" % (s["slot_w"], s["slot_h"]))
    shape = cut(shape, tools)
    return shape


# --------------------------------------------------------------------------
# 7.7 SIM cover and plunger
# --------------------------------------------------------------------------
def build_sim_cover(g):
    p = g["p"]
    s = g["sim"]
    y0 = p["endplate_top_y1"]
    y1 = y0 + p["simcover_t"]
    z = s["z"]
    shape = box(s["x"] - p["simcover_l"] / 2, s["x"] + p["simcover_l"] / 2,
                y0, y1, z - p["simcover_w"] / 2, z + p["simcover_w"] / 2)
    edges = []
    for e in shape.Edges:
        bb = e.BoundBox
        if bb.YLength < EPS and (bb.XLength > 1.0 or bb.ZLength > 1.0):
            edges.append(e)
    shape = try_chamfer(shape, p["edge_break"], edges, "SimCover perimeter")
    tools = [box(s["x"] - p["sim_pocket_l"] / 2, s["x"] + p["sim_pocket_l"] / 2,
                 y0, y0 + p["sim_pocket_depth"],
                 z - p["sim_pocket_w"] / 2, z + p["sim_pocket_w"] / 2)]
    for x in s["nut_x"]:
        tools.append(cyl_y(p["sim_screw_d"] / 2, x, z, y0 - 1, y1 + 1))
    return cut(shape, tools)


def build_plunger(g):
    p = g["p"]
    o = [c for c in g["openings"] if c["ref"] == "SW_PWR"][0]
    y0 = p["endplate_bottom_y0"]
    nose = p["switch_act_y"] - p["plunger_gap"]
    stem = cyl_y(p["plunger_stem_d"] / 2, o["x"], o["z"], y0, nose)
    collar_y0 = g["plate"]["bottom"]["inner_face"]
    collar = cyl_y(p["plunger_collar_d"] / 2, o["x"], o["z"],
                   collar_y0, collar_y0 + p["plunger_collar_t"])
    return fuse([stem, collar])


# --------------------------------------------------------------------------
# 7.8 purchased-part placeholders (assembly + BOM + clearance checks)
# --------------------------------------------------------------------------
def build_placeholders(g):
    p = g["p"]
    out = {}

    # DIN rail clip, TS35, screw-mount
    out["DinClip"] = box(p["board_L"] / 2 - p["din_clip_w"] / 2, p["board_L"] / 2 + p["din_clip_w"] / 2,
                         (p["ext_y0"] + p["ext_y1"]) / 2 - p["din_clip_l"] / 2,
                         (p["ext_y0"] + p["ext_y1"]) / 2 + p["din_clip_l"] / 2,
                         -p["din_clip_h"], 0.0)

    # light pipes, press-fit, cut to length
    for led in g["leds"]:
        name = "LightPipe_%s" % led["ref"].replace("LED_", "")
        z0 = p["pcb_top_z"] + p["led_h_above_pcb"] + p["lp_bottom_gap"]
        out[name] = cyl_z(led["pipe_d"] / 2, led["x"], led["y"], z0, p["inner_front_z"] + p["cover_t"])

    # SMA / RP-SMA bulkheads (body + nut outside the top plate)
    for a in g["antennas"]:
        y_face = p["endplate_top_y1"]
        body = cyl_y(p["sma_body_d"] / 2, a["x"], a["z"], y_face - p["sma_body_l"], y_face)
        nut = cyl_y(p["ant_nut_d"] / 2, a["x"], a["z"], y_face, y_face + p["ant_nut_h"])
        out["SmaBulkhead_%s" % a["ref"]] = fuse([body, nut])

    # thermal pad (installed thickness)
    ped = g["pedestal"]
    hs = ped["size"] / 2
    out["ThermalPad"] = box(ped["x"] - hs, ped["x"] + hs, ped["y"] - hs, ped["y"] + hs,
                            g["soc_top_z"], g["soc_top_z"] + p["pad_installed_t"])

    # screws
    for s in g["cover_screws"]:
        z1 = p["inner_front_z"] + p["cover_t"]
        out[s["ref"]] = cyl_z(s["model_d"] / 2, s["x"], s["y"], z1 - s["length"], z1)
    for s in g["endplate_screws"]:
        if s["edge"] == "bottom":
            y = p["endplate_bottom_y0"]
            out[s["ref"]] = cyl_y(s["model_d"] / 2, s["x"], s["z"], y, y + s["length"])
        else:
            y = p["endplate_top_y1"]
            out[s["ref"]] = cyl_y(s["model_d"] / 2, s["x"], s["z"], y - s["length"], y)
    for s in g["rib_screws"]:
        z1 = p["rib_top_z"] + p["board_t"] + s["washer_t"]
        out[s["ref"]] = cyl_z(s["model_d"] / 2, s["x"], s["y"], z1 - s["length"], z1)
    for s in g["din_screws"]:
        out[s["ref"]] = cyl_z(s["model_d"] / 2, s["x"], s["y"], -s["length"], 0.0)
    for s in g["sim_screws"]:
        y1 = p["endplate_top_y1"] + p["simcover_t"]
        out[s["ref"]] = cyl_y(s["model_d"] / 2, s["x"], s["z"], y1 - 1.0 - s["length"], y1 + 1.0)
    # receptacle bodies of the PCB-side connectors: the IP20 (check 9) and
    # mating-plug (check 6) blockers, 2.3 mm behind the plate outer face
    rcpt = {}
    for o in g["openings"]:
        pl = g["plate"][o["edge"]]
        outward = -1.0 if o["edge"] == "bottom" else 1.0
        face = pl["outer_face"] - outward * p["receptacle_face_behind_plate"]
        y0, y1 = sorted((face, face - outward * p["receptacle_body_depth"]))
        rcpt["RC_" + o["ref"]] = box(o["x"] - o["cutout_w"] / 2, o["x"] + o["cutout_w"] / 2,
                                     y0, y1,
                                     o["z"] - o["cutout_h"] / 2, o["z"] + o["cutout_h"] / 2)

    # M2 clinch nuts in the top plate
    for i, x in enumerate(g["sim"]["nut_x"], start=1):
        y0 = p["ext_y1"]
        out["Nut_SIM%d" % i] = cyl_y(p["sim_nut_cb_d"] / 2, x, g["sim"]["z"],
                                     y0, y0 + p["sim_nut_cb_depth"])
    # the clinch nuts carry an M2 thread hole (model_d) so the screw probe sees the thread
    for i, x in enumerate(g["sim"]["nut_x"], start=1):
        out["Nut_SIM%d" % i] = out["Nut_SIM%d" % i].cut(
            cyl_y(p["sim_tap_d"] / 2, x, g["sim"]["z"], y0 - 1, y0 + p["sim_nut_cb_depth"] + 1))
    return out, rcpt


# --------------------------------------------------------------------------
# 7.9 bonding faces (anodise masking) - named reference geometry
# --------------------------------------------------------------------------
def build_bonding_faces(g):
    p = g["p"]
    t = 0.02
    y0, y1 = g["ext_y0"], g["ext_y1"]
    ox0, ox1 = p["outer_x_min"], p["outer_x_max"]
    faces = {}
    faces["Bond_CoverStrip_L"] = box(ox0, g["inner_x_min"], y0, y1,
                                    p["inner_front_z"] - t, p["inner_front_z"])
    faces["Bond_CoverStrip_R"] = box(g["inner_x_max"], ox1, y0, y1,
                                    p["inner_front_z"] - t, p["inner_front_z"])
    for i, s in enumerate(g["rib_screws"], start=1):
        faces["Bond_RibPad_H%d" % i] = cyl_z(4.0, s["x"], s["y"],
                                             p["rib_top_z"] - t, p["rib_top_z"])
    for edge in ("bottom", "top"):
        yy = y0 if edge == "bottom" else y1 - t
        tag = edge.capitalize()
        faces["Bond_End_%s_Back" % tag] = box(ox0, ox1, yy, yy + t, 0.0, 5.0)
        faces["Bond_End_%s_Left" % tag] = box(ox0, g["inner_x_min"], yy, yy + t, 0.0, p["inner_front_z"])
        faces["Bond_End_%s_Right" % tag] = box(g["inner_x_max"], ox1, yy, yy + t, 0.0, p["inner_front_z"])
    return faces


# --------------------------------------------------------------------------
# document assembly
# --------------------------------------------------------------------------
def add_solid(doc, name, shape, placement=None, colour=None, group=None):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape
    if placement is not None:
        obj.Placement = placement
    if colour is not None:
        try:
            obj.ViewObject.ShapeColor = colour
        except Exception:
            pass
    if group is not None:
        group.addObject(obj)
    return obj


def add_spreadsheet(doc):
    rows, _ = AP.load_params()
    sheet = doc.addObject("Spreadsheet::Sheet", "params")
    sheet.Label = "params (ME section 4, from params.csv)"
    head = ["group", "alias", "value", "unit", "tolerance", "expression", "source", "description"]
    for col, text in enumerate(head):
        sheet.set("%s1" % chr(ord("A") + col), text)
    for i, r in enumerate(rows, start=2):
        sheet.set("A%d" % i, r["group"])
        sheet.set("B%d" % i, r["alias"])
        val = r["resolved"]
        sheet.set("C%d" % i, ("%.6g" % val) if isinstance(val, float) else str(val))
        sheet.set("D%d" % i, r.get("unit") or "")
        sheet.set("E%d" % i, r.get("tolerance") or "")
        sheet.set("F%d" % i, r.get("expression") or "")
        sheet.set("G%d" % i, r.get("source") or "")
        sheet.set("H%d" % i, r.get("description") or "")
    return sheet


def main():
    AP.ensure_dirs()
    g = AP.geometry()
    for w in AP.check_params_against_yaml(g):
        log("PARAM/YAML MISMATCH: %s" % w)

    doc = App.newDocument("Acadia_Enclosure")
    doc.Label = "Acadia rev-A enclosure"

    log("[1] extrusion")
    ext = build_extrusion(g)
    o_ext = add_solid(doc, "Extrusion", ext, colour=(0.75, 0.75, 0.78, 1.0))
    o_ext.addProperty("App::PropertyString", "Process", "Manufacturing",
                      "6063-T5 custom profile, cut to ext_len, CNC secondary ops")
    o_ext.addProperty("App::PropertyLength", "CutLength", "Manufacturing", "Extrusion cut length")
    o_ext.CutLength = g["ext_len"]

    log("[2] front cover")
    cov = build_front_cover(g)
    o_cov = add_solid(doc, "FrontCover", cov, colour=(0.85, 0.85, 0.85, 1.0))
    o_cov.addProperty("App::PropertyString", "Process", "Manufacturing",
                      "6061-T6 plate 3.0 mm, CNC, machined thermal pedestal")

    log("[3] end plates")
    o_eb = add_solid(doc, "EndPlateBottom", build_end_plate(g, "bottom"),
                     colour=(0.7, 0.7, 0.72, 1.0))
    o_et = add_solid(doc, "EndPlateTop", build_end_plate(g, "top"),
                     colour=(0.7, 0.7, 0.72, 1.0))
    for o in (o_eb, o_et):
        o.addProperty("App::PropertyString", "Process", "Manufacturing",
                      "5052-H32 2.0 mm sheet, laser-cut + CNC countersinks")

    log("[4] SIM cover and power plunger")
    o_sc = add_solid(doc, "SimCover", build_sim_cover(g), colour=(0.7, 0.7, 0.72, 1.0))
    o_pl = add_solid(doc, "PwrPlunger", build_plunger(g), colour=(0.2, 0.2, 0.2, 1.0))
    o_pl.addProperty("App::PropertyString", "Process", "Manufacturing", "POM (acetal), machined")

    log("[5] purchased-part placeholders + connector receptacle bodies")
    holder = {}
    ph_shapes, rcpt_shapes = build_placeholders(g)
    for name, shape in ph_shapes.items():
        holder[name] = add_solid(doc, "PH_" + name, shape, colour=(0.55, 0.55, 0.6, 1.0))
    rcpt_group = doc.addObject("App::DocumentObjectGroup", "RcptPlaceholders")
    rcpt_group.Label = "Connector receptacle bodies (YAML cut-outs, 2.3 mm behind the plate)"
    for name, shape in rcpt_shapes.items():
        add_solid(doc, name, shape, colour=(0.2, 0.45, 0.3, 1.0), group=rcpt_group)

    log("[6] PCB")
    z0 = g["pcb"]["z0"]
    if os.path.exists(AP.PCB_STEP):
        before = set(doc.Objects)
        Part.insert(AP.PCB_STEP, doc.Name)
        new = [o for o in doc.Objects if o not in before]
        for o in new:
            o.Label = "PCB_STEP_%s" % o.Label
            # STEP import brings its own Placement; adjust it once so the
            # PCB lower-left corner lands at enclosure (0, 0, z0).  KiCad's
            # STEP Y axis is flipped relative to the YAML, hence +W.
            o.Placement.Base = o.Placement.Base + Vector(0, g["pcb"]["W"], z0)
        pcb_objs = new
        pcb_obj = new[0] if new else None
        log("  loaded PCB STEP %s (%d object(s)) moved to Z=%.2f" % (AP.PCB_STEP, len(new), z0))
    else:
        p = g["pcb"]
        pcb = box(0, p["L"], 0, p["W"], z0, z0 + p["t"])
        pcb_obj = add_solid(doc, "PCB", pcb, colour=(0.1, 0.35, 0.15, 1.0))
        pcb_objs = [pcb_obj]
        log("  PCB STEP not present - placeholder %.0f x %.0f x %.1f at Z=%.2f"
            % (p["L"], p["W"], p["t"], z0))

    log("[7] bonding faces / anodise mask groups")
    bond = doc.addObject("App::DocumentObjectGroup", "BondingFaces")
    bond.Label = "BondingFaces (mask anodise)"
    for name, shape in build_bonding_faces(g).items():
        add_solid(doc, name, shape, colour=(1.0, 0.4, 0.0, 1.0), group=bond)

    log("[8] assembly")
    asm = doc.addObject("App::Part", "Acadia_Assembly")
    asm.Label = "Acadia_Assembly (enclosure + PCB + purchased)"
    # Imported STEP solids carry their placement in Shape in this FreeCAD
    # version; add one identity-placed compound so the assembly does not
    # apply the placement twice.
    pcb_assembly = doc.addObject("Part::Feature", "PCB_ASSEMBLY")
    pcb_assembly.Label = "PCB_ASSEMBLY"
    pcb_assembly.Shape = Part.makeCompound([o.Shape for o in pcb_objs])
    for obj in [o_ext, o_cov, o_et, o_eb, o_sc, o_pl] + list(holder.values()) + [pcb_assembly]:
        try:
            asm.addObject(obj)
        except Exception as exc:
            log("  assembly group: could not add %s: %s" % (obj.Name, exc))

    add_spreadsheet(doc)
    doc.recompute()
    doc.saveAs(AP.FCSTD)
    log("[9] saved %s (%.1f kB)" % (AP.FCSTD, os.path.getsize(AP.FCSTD) / 1024.0))

    print("\n--- summary ---")
    for name in ("Extrusion", "FrontCover", "EndPlateTop", "EndPlateBottom", "SimCover", "PwrPlunger"):
        o = doc.getObject(name)
        bb = o.Shape.BoundBox
        print("%-15s volume %9.1f mm3  bbox %.1f x %.1f x %.1f  solids %d"
              % (name, o.Shape.Volume, bb.XLength, bb.YLength, bb.ZLength,
                 len(o.Shape.Solids)))
    allbb = Part.makeCompound([doc.getObject(n).Shape for n in
                               ("Extrusion", "FrontCover", "EndPlateTop", "EndPlateBottom")]).BoundBox
    print("enclosure envelope: %.2f (X) x %.2f (Y) x %.2f (Z) mm"
          % (allbb.XLength, allbb.YLength, allbb.ZLength))
    print("total aluminium mass estimate: %.0f g (2.70 g/cm3)"
          % (sum(doc.getObject(n).Shape.Volume for n in
                 ("Extrusion", "FrontCover", "EndPlateTop", "EndPlateBottom", "SimCover")) * 0.0027))
    return 0


# freecadcmd runs a script with __name__ == the file stem, so run unconditionally
try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
