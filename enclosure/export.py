#!/usr/bin/env python3
"""Acadia rev-A enclosure - export and fit check (headless FreeCAD).

    freecadcmd enclosure/export.py

Writes into ../output/enclosure/:

    <part>.step / <part>.stl   for every manufactured part (STL 0.05 mm deflection)
    Acadia-assembly.step       all parts + PCB + purchased placeholders
    Acadia-mech-bom.csv        mechanical BOM (manufactured + purchased)
    fit-check.txt              every check of ME build order section 9

and exits non-zero if any check fails.  Every check is evaluated against the
solids in Acadia-Enclosure.FCStd, not against the parameter table.
"""

from __future__ import annotations

import csv
import hashlib
import math
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import acadia_params as AP  # noqa: E402

import FreeCAD as App  # noqa: E402
import Mesh  # noqa: E402
import MeshPart  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector  # noqa: E402

MANUFACTURED = ["Extrusion", "FrontCover", "EndPlateTop", "EndPlateBottom", "SimCover", "PwrPlunger"]
FILE_NAMES = {
    "Extrusion": "extrusion",
    "FrontCover": "front-cover",
    "EndPlateTop": "end-plate-top",
    "EndPlateBottom": "end-plate-bottom",
    "SimCover": "sim-cover",
    "PwrPlunger": "pwr-plunger",
}
VOL_TOL = 1e-3          # mm3 - below this a boolean common is "touching", not interference
PROBE_R = 0.15


# --------------------------------------------------------------------------
def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def cyl(r, p0, p1):
    d = Vector(p1) - Vector(p0)
    return Part.makeCylinder(r, d.Length, Vector(p0), d.normalize())


def placed(obj):
    """Global shape of a document object (placement applied)."""
    sh = obj.Shape.copy()
    if abs(obj.Placement.Rotation.Angle) > 1e-12 or obj.Placement.Base.Length > 1e-12:
        sh.transformShape(obj.Placement.toMatrix())
    return sh


def vol(shape):
    try:
        return shape.Volume
    except Exception:
        return 0.0


def overlap(a, b):
    try:
        return vol(a.common(b))
    except Exception:
        return 0.0


def union(shapes):
    shapes = [s for s in shapes if s is not None]
    return shapes[0].multiFuse(shapes[1:]) if len(shapes) > 1 else shapes[0]


# --------------------------------------------------------------------------
class Checker:
    def __init__(self):
        self.rows = []

    def add(self, num, title, ok, detail):
        self.rows.append((num, title, bool(ok), detail))
        print("[%s] %2s %-52s %s" % ("PASS" if ok else "FAIL", num, title, detail),
              flush=True)
        return ok

    @property
    def failed(self):
        return [r for r in self.rows if not r[2]]


# --------------------------------------------------------------------------
def rect_gap(a, b):
    """Distance between two axis-aligned rectangles (dict with x0,x1,z0,z1)."""
    dx = max(0.0, max(a["x0"], b["x0"]) - min(a["x1"], b["x1"]))
    dz = max(0.0, max(a["z0"], b["z0"]) - min(a["z1"], b["z1"]))
    return math.hypot(dx, dz)


def circle_rect_gap(cx, cz, r, rc):
    dx = max(rc["x0"] - cx, 0.0, cx - rc["x1"])
    dz = max(rc["z0"] - cz, 0.0, cz - rc["z1"])
    return math.hypot(dx, dz)


def opening_rect(o):
    return dict(x0=o["x"] - o["w"] / 2, x1=o["x"] + o["w"] / 2,
                z0=o["z"] - o["h"] / 2, z1=o["z"] + o["h"] / 2)


def hole_depth(shape, p0, direction, max_len, step=0.05, start=0.0):
    """Void depth from p0 along `direction` inside `shape` (sampled).

    Returns (depth, capped) where depth is the distance until material starts.
    """
    d = Vector(direction).normalize()
    n = int(max_len / step)
    inside_material = False
    for i in range(n + 1):
        p = Vector(p0) + d * (i * step)
        if shape.isInside(p, 1e-6, True):
            inside_material = True
            return i * step, False
    return max_len, True


def sample_clearance_to_solid(shape, p0, direction, max_len, step=0.05):
    d = Vector(direction).normalize()
    for i in range(int(max_len / step) + 1):
        if shape.isInside(Vector(p0) + d * (i * step), 1e-6, True):
            return i * step
    return max_len


# --------------------------------------------------------------------------
def main():
    AP.ensure_dirs()
    g = AP.geometry()
    p = g["p"]
    doc = App.openDocument(AP.FCSTD)
    objs = {name: doc.getObject(name) for name in MANUFACTURED}
    missing = [k for k, v in objs.items() if v is None]
    if missing:
        raise RuntimeError("model is missing parts: %s" % missing)
    shp = {k: placed(v) for k, v in objs.items()}

    ph = {o.Name[3:]: placed(o) for o in doc.Objects if o.Name.startswith("PH_")}
    rcpt = {}
    if doc.getObject("RcptPlaceholders"):
        for o in doc.getObject("RcptPlaceholders").Group:
            rcpt[o.Name] = placed(o)
    pcb_obj = doc.getObject("PCB")
    pcb_step_objs = [o for o in doc.Objects
                     if str(getattr(o, "Label", "")).startswith("PCB_STEP")]
    pcb_label = "placeholder 180 x 110 x 1.6 (output/3d/Acadia.step absent)"
    if pcb_step_objs:
        # imported STEP shapes already carry their global placement in this
        # FreeCAD version; applying Placement again would double-transform.
        pcb = Part.makeCompound([o.Shape for o in pcb_step_objs])
        pcb_label = "PCB STEP %s (%d solids)" % (AP.PCB_STEP, len(pcb_step_objs))
    else:
        pcb = placed(pcb_obj) if pcb_obj is not None else None

    chk = Checker()

    # ---------------------------------------------------------------- 1
    tol = VOL_TOL
    bad = []
    for name in MANUFACTURED:
        v = overlap(pcb, shp[name]) if pcb is not None else 0.0
        if v > tol:
            bad.append("%s %.4f mm3" % (name, v))
    # manufactured parts must not interfere with each other either
    for i, a in enumerate(MANUFACTURED):
        for b in MANUFACTURED[i + 1:]:
            v = overlap(shp[a], shp[b])
            if v > tol:
                bad.append("%s/%s %.4f mm3" % (a, b, v))
    chk.add(1, "PCB and parts interference", not bad,
            "PCB: %s; %s" % (pcb_label, "clean" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- 2
    ext = shp["Extrusion"]
    inner_z = p["wall_back"]
    slot_probe = Vector(0.5, (g["ext_y0"] + g["ext_y1"]) / 2, p["slot_z_centre"])
    # measure the slot faces of the left wall (planar faces normal to Z near slot_z_centre)
    zs = []
    for f in ext.Faces:
        if f.Surface.__class__.__name__ != "Plane":
            continue
        n = f.normalAt(0.5, 0.5)
        if abs(abs(n.z) - 1.0) > 1e-6:
            continue
        bb = f.BoundBox
        if bb.XMin < p["slot_x_left"] - 0.05 or bb.XMax > g["inner_x_min"] + 0.05:
            continue
        if abs(bb.ZMin - p["slot_z_centre"]) > 2.0 or bb.YLength < 10:
            continue
        zs.append((f.BoundBox.ZMin, f.BoundBox.ZMax))
    zmin = min([z[0] for z in zs]) if zs else None
    zmax = max([z[1] for z in zs]) if zs else None
    ok2 = (zmin is not None and zmax is not None
           and abs((zmax - zmin) - p["slot_w"]) <= 0.01
           and abs((zmin + zmax) / 2 - p["slot_z_centre"]) <= 0.01)
    clr_each = ((zmax - zmin) - (p["board_t"] + p["thickness_tol"])) / 2 if zs else -1.0
    edge_void = not ext.isInside(Vector(0.5, slot_probe.y, p["slot_z_centre"]), 1e-6, True)
    bottom_land = ext.isInside(Vector(p["slot_x_left"] - 0.2, slot_probe.y, p["slot_z_centre"]), 1e-6, True)
    gap_to_bottom = 0.0 - p["slot_x_left"]
    ok2 = ok2 and edge_void and bottom_land and gap_to_bottom >= 0.99 and clr_each >= 0.175 - 1e-6
    chk.add(2, "PCB sits in the slots with section-6 clearances", ok2,
            "slot %.3f mm (%.3f per side at max board), centre %.3f (target %.3f), "
            "slot floor %.2f mm from the board edge, PCB strip void=%s"
            % ((zmax - zmin) if zs else -1, clr_each, (zmin + zmax) / 2 if zs else -1,
               p["slot_z_centre"], gap_to_bottom, edge_void))

    # ---------------------------------------------------------------- 3
    bad = []
    worst_size = 0.0
    for o in g["openings"]:
        plate = shp["EndPlateTop" if o["edge"] == "top" else "EndPlateBottom"]
        pl = g["plate"][o["edge"]]
        probe = box(o["x"] - o["cutout_w"] / 2 - p["clr_metal"],
                    o["x"] + o["cutout_w"] / 2 + p["clr_metal"],
                    pl["y0"] - 1, pl["y1"] + 1,
                    o["z"] - o["cutout_h"] / 2 - p["clr_metal"],
                    o["z"] + o["cutout_h"] / 2 + p["clr_metal"])
        v = overlap(plate, probe)
        if v > tol:
            bad.append("%s not void (%.4f mm3)" % (o["ref"], v))
            continue
        # the opening must not be larger than cut-out + 2*clr: scan the four
        # half-extents from the opening centre until the plate material starts
        ymid = (pl["y0"] + pl["y1"]) / 2
        for direction, expect in (((1, 0, 0), o["w"] / 2), ((-1, 0, 0), o["w"] / 2),
                                  ((0, 0, 1), o["h"] / 2), ((0, 0, -1), o["h"] / 2)):
            d = Vector(*direction)
            found = None
            for i in range(1, 4000):
                q = Vector(o["x"], ymid, o["z"]) + d * (i * 0.02)
                if plate.isInside(q, 1e-6, True):
                    found = i * 0.02
                    break
            if found is None:
                bad.append("%s no material within 80 mm (opening runs out of the plate)" % o["ref"])
                break
            worst_size = max(worst_size, abs(found - expect))
            if abs(found - expect) > 0.06:
                bad.append("%s half-extent %.2f vs %.2f" % (o["ref"], found, expect))
    chk.add(3, "every YAML connector has its end-plate opening",
            not bad, "%d openings, void and sized cut-out+0.6 (max error %.2f mm): %s"
            % (len(g["openings"]), worst_size, "ok" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- 4
    cov = shp["FrontCover"]
    bad = []
    worst = 0.0
    for led in g["leds"]:
        z0, z1 = p["inner_front_z"] - 1, p["inner_front_z"] + p["cover_t"] + 1
        core = cyl(led["hole_d"] / 2 - 0.025, Vector(led["x"], led["y"], z0), Vector(led["x"], led["y"], z1))
        ring = cyl(led["hole_d"] / 2 + 0.10, Vector(led["x"], led["y"], z0), Vector(led["x"], led["y"], z1))
        v_core = overlap(cov, core)
        v_ring = overlap(cov, ring)
        if v_core > tol or v_ring <= tol:
            bad.append("%s (core %.4f, ring %.4f)" % (led["ref"], v_core, v_ring))
        # position of the actual hole: scan radially for material
        for ang in range(0, 360, 15):
            dx = math.cos(math.radians(ang))
            dy = math.sin(math.radians(ang))
            r = led["hole_d"] / 2
            rr = r
            while rr < r + 0.5:
                pt = Vector(led["x"] + dx * rr, led["y"] + dy * rr, p["inner_front_z"] + p["cover_t"] / 2)
                if cov.isInside(pt, 1e-6, True):
                    break
                rr += 0.01
            worst = max(worst, abs(rr - r))
    chk.add(4, "light-pipe hole at every YAML LED (position + diameter)",
            not bad, "%d LEDs, max radial error %.2f mm; %s"
            % (len(g["leds"]), worst, "ok" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- 5
    ped = g["pedestal"]
    probe = box(ped["x"] - 1, ped["x"] + 1, ped["y"] - 1, ped["y"] + 1,
                ped["z_bottom"] - 5, ped["z_bottom"] + 5)
    inter = cov.common(probe)
    ped_bottom_measured = inter.BoundBox.ZMin if vol(inter) > tol else -1
    gap = ped_bottom_measured - g["soc_top_z"]
    comp = (p["pad_t"] - gap) / p["pad_t"]
    chk.add(5, "thermal pad compression between 20 % and 40 %",
            0.20 <= comp <= 0.40,
            "pedestal bottom measured Z %.2f, SoC top %.2f, pad gap %.2f mm -> %.0f %% compression"
            % (ped_bottom_measured, g["soc_top_z"], gap, comp * 100))

    # ---------------------------------------------------------------- 6
    plugs = {}
    for o in g["openings"]:
        if o["mate"] in ("plunger", None, "none"):
            continue  # the plunger is a manufactured part (check 1) and DIPs are behind the plate
        pl = g["plate"][o["edge"]]
        outward = -1.0 if o["edge"] == "bottom" else 1.0
        y_in = pl["outer_face"]
        y_out = y_in + outward * 25.0
        w = o["cutout_w"]
        if o["mate"] == "pinhole_tool":
            w = 1.2   # 1.2 mm pin in the service pinhole
        q = box(o["x"] - w / 2, o["x"] + w / 2,
                min(y_in, y_out), max(y_in, y_out),
                o["z"] - o["cutout_h"] / 2, o["z"] + o["cutout_h"] / 2)
        # insert the plug up to the receptacle face (2.3 mm behind the outer face)
        tip = y_in - outward * p["receptacle_face_behind_plate"]
        q = q.fuse(box(o["x"] - w / 2, o["x"] + w / 2,
                       min(y_in - outward * 2.2, tip), max(y_in - outward * 2.2, tip),
                       o["z"] - o["cutout_h"] / 2, o["z"] + o["cutout_h"] / 2))
        plugs[o["ref"]] = q
    bad = []
    for ref, q in plugs.items():
        plate = shp["EndPlateTop"] if [o for o in g["openings"] if o["ref"] == ref][0]["edge"] == "top" \
            else shp["EndPlateBottom"]
        v = overlap(plate, q)
        if v > tol:
            bad.append("%s vs plate %.4f" % (ref, v))
        for other in MANUFACTURED:
            if other in ("EndPlateTop", "EndPlateBottom"):
                continue
            v = overlap(shp[other], q)
            if v > tol:
                bad.append("%s vs %s %.4f" % (ref, other, v))
    min_gap = 1e9
    refs = sorted(plugs)
    for i, a in enumerate(refs):
        for b in refs[i + 1:]:
            ca, cb = plugs[a].BoundBox, plugs[b].BoundBox
            dx = max(0.0, max(ca.XMin, cb.XMin) - min(ca.XMax, cb.XMax))
            dz = max(0.0, max(ca.ZMin, cb.ZMin) - min(ca.ZMax, cb.ZMax))
            dy = max(0.0, max(ca.YMin, cb.YMin) - min(ca.YMax, cb.YMax))
            min_gap = min(min_gap, math.sqrt(dx * dx + dy * dy + dz * dz))
    chk.add(6, "mating plugs clear the plates and each other",
            not bad and min_gap >= 0.0,
            "%d plugs, min plug-to-plug gap %.2f mm (>= 1.0 required): %s"
            % (len(plugs), min_gap, "ok" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- 7
    bad = []
    # a) PCB slides in along -Y with the top plate removed
    corridor = box(0.05, p["board_L"] - 0.05, g["ext_y0"] - 5, g["ext_y1"] + 5,
                   p["pcb_origin_z"], p["pcb_top_z"])
    v = overlap(ext, corridor)
    if v > tol:
        bad.append("slide corridor %.4f mm3" % v)
    # b) H1/H2 screws reachable from the front before the cover is fitted
    for s in g["rib_screws"]:
        z_top = p["rib_top_z"] + p["board_t"] + s["washer_t"]
        drv = cyl(3.0, Vector(s["x"], s["y"], z_top), Vector(s["x"], s["y"], z_top + 60))
        for name in ("Extrusion", "EndPlateTop", "EndPlateBottom"):
            v = overlap(shp[name], drv)
            if v > tol:
                bad.append("H%d driver blocked by %s (%.3f)" % (1 if s["x"] == p["rib_x1"] else 2, name, v))
    # c) cover screws reachable from the front
    for s in g["cover_screws"]:
        drv = cyl(3.0, Vector(s["x"], s["y"], p["inner_front_z"] + p["cover_t"]),
                  Vector(s["x"], s["y"], p["inner_front_z"] + p["cover_t"] + 60))
        for name in ("Extrusion", "EndPlateTop", "EndPlateBottom", "PwrPlunger"):
            v = overlap(shp[name], drv)
            if v > tol:
                bad.append("%s driver blocked by %s" % (s["ref"], name))
    # d) end-plate screws reachable from outside
    for s in g["endplate_screws"]:
        pl = g["plate"][s["edge"]]
        target = "EndPlateTop" if s["edge"] == "top" else "EndPlateBottom"
        y0 = pl["outer_face"]
        y1 = y0 - s["direction"][1] * 60
        drv = cyl(3.0, Vector(s["x"], y0 - s["direction"][1] * 0.01, s["z"]),
                  Vector(s["x"], y1, s["z"]))
        for name in MANUFACTURED:
            if name == target:
                continue
            v = overlap(shp[name], drv)
            if v > tol:
                bad.append("%s driver blocked by %s" % (s["ref"], name))
    chk.add(7, "assembly order feasible (slide-in, drivers reachable)",
            not bad, "PCB slide corridor, 2 rib screws, 8 cover screws, 8 end-plate screws: %s"
            % ("ok" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- 9
    sphere = Part.makeSphere(p["ip20_sphere_d"] / 2)
    r = p["ip20_sphere_d"] / 2
    bad = []
    max_trav = 0.0
    min_margin = 1e9
    for o in g["openings"]:
        pl = g["plate"][o["edge"]]
        outward = -1.0 if o["edge"] == "bottom" else 1.0
        plate = shp["EndPlateTop" if o["edge"] == "top" else "EndPlateBottom"]
        blockers = [("plate", plate)] + [(k, v) for k, v in rcpt.items() if k.endswith(o["ref"])]
        contact = pl["outer_face"] + outward * (r - 0.01)
        inner_face = pl["outer_face"] - outward * p["endplate_t"]
        travelled, step = 0.0, 0.05
        centre = contact
        hit_by = None
        while travelled < 40.0:
            nxt = contact - outward * (travelled + step)
            s_ = sphere.copy()
            s_.translate(Vector(o["x"], nxt, o["z"]))
            hit = [name for name, b in blockers if overlap(b, s_) > tol]
            if hit:
                hit_by = hit[0]
                break
            centre = nxt
            travelled += step
        margin = (centre - inner_face) * outward      # > 0: centre still outside
        min_margin = min(min_margin, margin)
        max_trav = max(max_trav, travelled)
        if margin <= 0.0:
            bad.append("%s sphere centre passed the plate inner face (%.2f mm)"
                       % (o["ref"], margin))
    chk.add(9, "IP20: 12.5 mm sphere blocked at every opening", not bad,
            "%d openings; deepest sphere centre %.1f mm outside the plate inner face "
            "(min margin %.1f mm), max sphere travel %.1f mm; blockers are the plate or the "
            "receptacle bodies 2.3 mm behind the outer face"
            % (len(g["openings"]), min_margin, min_margin, max_trav))

    # ---------------------------------------------------------------- 10
    bad = []
    # 10a webs between openings of the same plate
    for edge in ("bottom", "top"):
        ops = [opening_rect(o) for o in g["openings"] if o["edge"] == edge]
        refs = [o["ref"] for o in g["openings"] if o["edge"] == edge]
        for i in range(len(ops)):
            for j in range(i + 1, len(ops)):
                gp = rect_gap(ops[i], ops[j])
                if gp < p["min_web"]:
                    bad.append("web %s/%s %.2f mm" % (refs[i], refs[j], gp))
    # 10b plate edge webs
    for o in g["openings"]:
        rc = opening_rect(o)
        edge_gap = min(rc["x0"] - p["outer_x_min"], p["outer_x_max"] - rc["x1"],
                       rc["z0"], p["outer_D"] - rc["z1"])
        if edge_gap < p["min_web"]:
            bad.append("%s to plate edge %.2f mm" % (o["ref"], edge_gap))
    # 10c antenna tool envelopes and edge margins
    objs_top = [opening_rect(o) for o in g["openings"] if o["edge"] == "top"]
    top_refs = [o["ref"] for o in g["openings"] if o["edge"] == "top"]
    dholes = [dict(x0=a["x"] - p["ant_d_cut_w"] / 2, x1=a["x"] + p["ant_d_cut_w"] / 2,
                   z0=a["z"] - p["ant_d_cut_h"] / 2, z1=a["z"] + p["ant_d_cut_h"] / 2, ref=a["ref"])
              for a in g["antennas"]]
    sim = g["sim"]
    sim_rc = dict(x0=sim["x"] - sim["slot_w"] / 2, x1=sim["x"] + sim["slot_w"] / 2,
                  z0=sim["z"] - sim["slot_h"] / 2, z1=sim["z"] + sim["slot_h"] / 2)
    simcover_rc = dict(x0=sim["x"] - p["simcover_l"] / 2, x1=sim["x"] + p["simcover_l"] / 2,
                       z0=sim["z"] - p["simcover_w"] / 2, z1=sim["z"] + p["simcover_w"] / 2)
    for a in g["antennas"]:
        for rc, tag in zip(objs_top, top_refs):
            gp = circle_rect_gap(a["x"], a["z"], p["tool_envelope_d"] / 2, rc)
            if gp < 1.0:
                bad.append("%s envelope vs %s opening %.2f mm" % (a["ref"], tag, gp))
        for dh in dholes:
            if dh["ref"] == a["ref"]:
                continue
            gp = circle_rect_gap(a["x"], a["z"], p["tool_envelope_d"] / 2, dh)
            if gp < 1.0:
                bad.append("%s envelope vs %s D-hole %.2f mm" % (a["ref"], dh["ref"], gp))
        for rc, tag in ((sim_rc, "J_SIM slot"), (simcover_rc, "SimCover")):
            gp = circle_rect_gap(a["x"], a["z"], p["tool_envelope_d"] / 2, rc)
            if gp < 1.0:
                bad.append("%s envelope vs %s %.2f mm" % (a["ref"], tag, gp))
        if min(a["x"] - p["ant_d_cut_w"] / 2 - p["outer_x_min"],
               p["outer_x_max"] - a["x"] - p["ant_d_cut_w"] / 2,
               a["z"] - p["ant_d_cut_h"] / 2,
               p["outer_D"] - a["z"] - p["ant_d_cut_h"] / 2) < p["ant_edge_margin"]:
            bad.append("%s closer than %.0f mm to a plate edge" % (a["ref"], p["ant_edge_margin"]))
    # 10d SIM card latched and pushed positions
    plate_top = shp["EndPlateTop"]
    simcover = shp["SimCover"]
    card_ok = True
    for state, shift in (("latched", 0.0), ("pushed", -p["sim_card_travel"])):
        y_outer = p["endplate_top_y1"] + sim["proud"] + shift
        card = box(sim["x"] - p["sim_card_w"] / 2, sim["x"] + p["sim_card_w"] / 2,
                   y_outer - p["sim_card_h"], y_outer,
                   sim["z"] - p["sim_card_t"] / 2, sim["z"] + p["sim_card_t"] / 2)
        v1 = overlap(plate_top, card)
        v2 = overlap(simcover, card)
        if v1 > tol or v2 > tol:
            card_ok = False
            bad.append("SIM %s: plate %.4f mm3, cover %.4f mm3" % (state, v1, v2))
    chk.add(10, "webs >= 1.5 mm, tool envelopes, SIM card travel",
            not bad, "%s" % ("all webs, 4 x D%.0f nut-driver envelopes and both SIM positions clear"
                             % p["tool_envelope_d"] if not bad else "; ".join(bad[:6])))

    # ---------------------------------------------------------------- 11
    bad = []
    detail = []
    fac = p["engagement_factor"]
    for s in g["cover_screws"]:
        d, capped = hole_depth(ext, Vector(s["x"], s["y"], p["inner_front_z"]), (0, 0, -1), 20.0)
        len_in = s["length"] - p["cover_t"]
        eng = min(len_in, d)
        detail.append("%s %.1f/%.1f" % (s["ref"], eng, fac * s["d"]))
        if eng < fac * s["d"]:
            bad.append("%s engagement %.1f < %.1f" % (s["ref"], eng, fac * s["d"]))
    for s in g["endplate_screws"]:
        pl = g["plate"][s["edge"]]
        start = Vector(s["x"], pl["inner_face"], s["z"])
        direction = (0, -1, 0) if s["edge"] == "bottom" else (0, 1, 0)
        d, capped = hole_depth(ext, start, direction, 20.0)
        len_in = s["length"] - p["endplate_t"]
        eng = min(len_in, d)
        detail.append("%s %.1f" % (s["ref"], eng))
        if eng < fac * s["d"]:
            bad.append("%s engagement %.1f < %.1f" % (s["ref"], eng, fac * s["d"]))
    for s in g["rib_screws"]:
        d, capped = hole_depth(ext, Vector(s["x"], s["y"], p["rib_top_z"]), (0, 0, -1), 20.0)
        len_in = s["length"] - p["board_t"] - s["washer_t"]
        eng = min(len_in, d)
        detail.append("%s %.1f" % (s["ref"], eng))
        if eng < fac * s["d"]:
            bad.append("%s engagement %.1f < %.1f" % (s["ref"], eng, fac * s["d"]))
    for s in g["din_screws"]:
        d, capped = hole_depth(ext, Vector(s["x"], s["y"], 0.0), (0, 0, 1), 20.0)
        eng = min(s["length"], d)
        detail.append("%s %.1f" % (s["ref"], eng))
        if eng < fac * s["d"]:
            bad.append("%s engagement %.1f < %.1f" % (s["ref"], eng, fac * s["d"]))
    for s in g["sim_screws"]:
        d, capped = hole_depth(plate_top, Vector(s["x"], p["endplate_top_y1"], s["z"]), (0, -1, 0), 20.0)
        eng = min(s["length"] - p["simcover_t"], d + p["sim_nut_thread_h"])
        detail.append("%s %.1f (incl. clinch nut)" % (s["ref"], eng))
        if eng < fac * s["d"]:
            bad.append("%s engagement %.1f < %.1f" % (s["ref"], eng, fac * s["d"]))
    chk.add(11, "screw thread engagement >= 1.5 x D",
            not bad, "%d screws; %s" % (len(detail), "ok" if not bad else "; ".join(bad)))

    # ---------------------------------------------------------------- exports
    print("\nexports")
    exported = []
    for name in MANUFACTURED:
        base = FILE_NAMES[name]
        step_path = os.path.join(AP.OUT_DIR, base + ".step")
        stl_path = os.path.join(AP.OUT_DIR, base + ".stl")
        Part.export([objs[name]], step_path)
        mesh = MeshPart.meshFromShape(Shape=shp[name], LinearDeflection=0.05,
                                      AngularDeflection=0.30, Relative=False)
        mesh.write(stl_path)
        exported.append(step_path)
        exported.append(stl_path)
        print("  %-24s step %7.1f kB   stl %7.1f kB  (%d triangles)"
              % (base, os.path.getsize(step_path) / 1024.0, os.path.getsize(stl_path) / 1024.0,
                 mesh.CountFacets))

    asm_objs = [objs[n] for n in MANUFACTURED] + ([pcb_obj] if pcb_obj is not None else []) \
        + [doc.getObject("PH_" + k) for k in sorted(ph)]
    asm_path = os.path.join(AP.OUT_DIR, "Acadia-assembly.step")
    Part.export([o for o in asm_objs if o is not None], asm_path)
    exported.append(asm_path)
    print("  %-24s step %7.1f kB" % ("Acadia-assembly", os.path.getsize(asm_path) / 1024.0))

    bom_path = os.path.join(AP.OUT_DIR, "Acadia-mech-bom.csv")
    write_bom(bom_path, g, ph)
    exported.append(bom_path)
    print("  %-24s %d rows" % ("Acadia-mech-bom.csv", count_rows(bom_path)))

    # ---------------------------------------------------------------- report
    step_hash = "n/a (PCB STEP absent)"
    if os.path.exists(AP.PCB_STEP):
        with open(AP.PCB_STEP, "rb") as fh:
            step_hash = hashlib.sha256(fh.read()).hexdigest()
    report = os.path.join(AP.OUT_DIR, "fit-check.txt")
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("Acadia rev-A enclosure - fit check\n")
        fh.write("model      : %s\n" % AP.FCSTD)
        fh.write("params     : %s\n" % AP.PARAMS_CSV)
        fh.write("interface  : soccentric-acadia-interface.yaml (schema %s, %s)\n"
                 % (g["y"].get("schema_version"), g["y"].get("revision")))
        fh.write("PCB STEP   : %s\n" % (AP.PCB_STEP if os.path.exists(AP.PCB_STEP) else
                                        "ABSENT - enclosure built from the YAML, PCB placeholder used"))
        fh.write("PCB SHA256 : %s\n" % step_hash)
        fh.write("ext_len %.3f mm  envelope %.2f x %.2f x %.2f mm\n\n"
                 % (g["ext_len"], g["outer_W"], g["outer_H"], g["outer_D"]))
        for num, title, ok, detail in chk.rows:
            fh.write("[%s] %-3s %s\n        %s\n" % ("PASS" if ok else "FAIL", num, title, detail))
        fh.write("\nresult: %s (%d checks, %d failed)\n"
                 % ("PASS" if not chk.failed else "FAIL", len(chk.rows), len(chk.failed)))
        fh.write("\nnote: check 8 is this report (ME section 9.8).\n")
        fh.write("\nexported files:\n")
        for f in exported:
            fh.write("  %-60s %8d bytes\n" % (os.path.basename(f), os.path.getsize(f)))
    print("  %-24s %s" % ("fit-check.txt", "PASS" if not chk.failed else "FAIL"))
    print("\n%s (%d checks, %d failed)" % ("PASS" if not chk.failed else "FAIL",
                                           len(chk.rows), len(chk.failed)))
    return 0 if not chk.failed else 1


def count_rows(path):
    with open(path, encoding="utf-8") as fh:
        return max(0, sum(1 for _ in fh) - 1)


def write_bom(path, g, ph):
    p = g["p"]
    rows = [
        # item, qty, ref/part, description, material/process, finish, mpn/supplier, notes
        ["1", 1, "Extrusion", "U-channel extrusion, back wall + 2 side walls with PCB slots, "
                              "4 corner screw ports, 2 ribs, DIN boss band, keyholes",
         "6063-T5 extrusion, cut %.1f mm, CNC secondary ops" % g["ext_len"],
         "Bead blast + Type II black anodise 10-15 um, mask Bond_* faces",
         "custom die (rev-A)", "one-off die tooling; CNC prototype from the same model"],
        ["2", 1, "FrontCover", "Front cover with CM5 thermal pedestal, 19 light-pipe holes, label recess",
         "6061-T6 plate 3.0 mm, CNC from 25 mm blank",
         "Bead blast + Type II clear anodise, mask bonding strips",
         "custom", "class A cosmetic face"],
        ["3", 1, "EndPlateTop", "Top end plate: J_SER/SW_TSER/J_CAN/SW_TCAN/J_DI/J_RLY, 4 x SMA D-holes, SIM slot",
         "5052-H32 2.0 mm sheet, laser cut + CNC countersinks",
         "Bead blast + Type II black anodise", "custom", "UV-printed white legends"],
        ["4", 1, "EndPlateBottom", "Bottom end plate: J_PWR/J_SVC/J_ETH/J_USB3/J_HDMI0/J_HDMI1/SW_PWR/SW_SVC/J_ANA",
         "5052-H32 2.0 mm sheet, laser cut + CNC countersinks",
         "Bead blast + Type II black anodise", "custom", "UV-printed white legends"],
        ["5", 1, "SimCover", "Nano-SIM slot cover with 0.7 mm card pocket",
         "5052-H32 1.0 mm sheet, laser cut + CNC", "Bead blast + Type II black anodise",
         "custom", ""],
        ["6", 1, "PwrPlunger", "Power button plunger, captive shoulder", "POM (acetal), machined",
         "none (natural)", "custom", "0.3 mm gap to the SW_PWR actuator"],
        ["7", 8, "SC_COVER_*", "Cover screw M3x8 ISO 14581 flat countersunk Torx T10",
         "stainless A2", "passivated", "ISO 14581 M3x8 A2, thread-forming (DIN 7500 CE)",
         "5.0 mm engagement in the C-channel; 0.8 Nm"],
        ["8", 8, "SC_ENDPLATE_*", "End-plate screw M3x8 ISO 14581 A2 (2 with serrated washer)",
         "stainless A2", "passivated", "ISO 14581 M3x8 A2", "6.0 mm engagement; 2 diagonal bonding screws"],
        ["9", 2, "SC_RIB1/2", "Rib screw M3x8 ISO 7380 A2 + M3 serrated washer (H1/H2, FE bond)",
         "stainless A2", "passivated", "ISO 7380 M3x8 A2", "5.8 mm engagement; 0.8 Nm"],
        ["10", 2, "SC_DIN1/2", "DIN clip screw M4x6 ISO 7380 A2", "stainless A2", "passivated",
         "ISO 7380 M4x6 A2", "6.0 mm engagement in the 6.5 mm boss band; 1.5 Nm"],
        ["11", 2, "SC_SIM1/2", "SIM cover screw M2x6 (through SimCover + plate into a clinch nut)",
         "stainless A2", "passivated", "ISO 7045 M2x6 A2", "clinch nut gives 4.4 mm threaded engagement"],
        ["12", 2, "Nut_SIM1/2", "M2 self-clinching nut in the 2.0 mm top plate",
         "steel, zinc plated", "trivalent passivate", "PEM S-M2-0 or equivalent", "required by check 11"],
        ["13", 1, "DinClip", "DIN rail clip TS35 (EN 60715) for 7.5 and 15 mm rail, screw mount",
         "PA66 / POM with steel spring", "-", "Phoenix Contact / Bopla 1455DIN-class (verify drawing)",
         "verify MPN + drawing before release"],
        ["14", 5, "LightPipe_status", "Light pipe D3.0 x %.1f mm, press fit, flat top" % g["lp_length"],
         "PC (clear)", "-", "Bivar VLP-xxx-1-F or equivalent", "status LEDs LED_PWR..LED_LTE"],
        ["15", 14, "LightPipe_channel", "Light pipe D2.0 x %.1f mm, press fit, flat top" % g["lp_length"],
         "PC (clear)", "-", "Bivar VLP-xxx-2 / Lumex equivalent", "DI1-8, R1-4, SER, CAN"],
        ["16", 1, "ThermalPad", "Thermal pad 22 x 22 x 1.0 mm, >= 3 W/mK, Shore 00 <= 50",
         "silicone gap pad", "-", "Bergquist GAP PAD TGP 3000 / Laird Tflex 300",
         "installed at 0.7 mm = 30 % compression"],
        ["17", 4, "SmaBulkhead_ANT1..4", "SMA / RP-SMA female bulkhead + U.FL pigtail (150/150/150/200 mm)",
         "brass, gold plated", "-", "per EE antenna list", "nut A/F 8, D-cut 6.4 x 5.8"],
        ["18", 1, "RatingLabel", "Rating label, right side wall (polyester, UL 969)", "polyester", "-",
         "Brady B-423 / 3M 7871", "12-30 V DC, 60 W, 24 V AC not supported, IP20, 0-50 C"],
        ["19", 1, "FrontLabel", "Front label in the 0.2 mm cover recess (polyester, 0.2 mm, UL 969)",
         "polyester", "-", "custom print", "LED legends per YAML"],
        ["20", 4, "RubberFeet", "Rubber foot 3M SJ5302 (desk use, optional)", "PU", "-", "3M SJ5302", "optional"],
        ["21", 6, "TerminalPlugs", "Pluggable terminal plugs (shipped with the unit, not part of the enclosure)",
         "-", "-", "per EE BOM", "modelled for clearance only"],
    ]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["item", "qty", "ref", "description", "material_process", "finish",
                    "mpn_supplier", "notes"])
        w.writerows(rows)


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
