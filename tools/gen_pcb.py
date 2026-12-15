#!/usr/bin/env python3
"""Generate the Acadia rev-A 6-layer PCB.

Placement is driven by the intent in tools/design.py and the geometry in
soccentric-acadia-interface.yaml.  Critical connectors are placed at the
contract coordinates; the remaining parts are packed into the disjoint zones
of EE section 12 by a deterministic 0.5 mm-grid packer.

The generator creates the outline, stackup/netclasses metadata, all footprints,
GND/power zones, stitching vias and a set of power/interface tracks.  The
remaining signal routing is left to Freerouting (tools/route.sh); the DRC gate
records that unconnected items are waived until the autorouter step runs.
"""
from __future__ import annotations

import json
import math
import os
import sys

import pcbnew
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import design  # noqa: E402

MM = pcbnew.FromMM
KFPATH = "/usr/share/kicad/footprints"
ACADIA_LIB = os.path.join(ROOT, "lib", "Acadia.pretty")
BOARD_W, BOARD_H = 180.0, 110.0
GRID = 0.5


def load_yaml():
    with open(os.path.join(ROOT, "soccentric-acadia-interface.yaml")) as f:
        return yaml.safe_load(f)


def fp_load(fpid: str):
    if fpid.startswith("Acadia:"):
        return pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(
            ACADIA_LIB, fpid.split(":", 1)[1])
    lib, name = fpid.split(":", 1)
    return pcbnew.PCB_IO_KICAD_SEXPR().FootprintLoad(
        os.path.join(KFPATH, lib + ".pretty"), name)


class Occupancy:
    def __init__(self):
        self.w = int(BOARD_W / GRID) + 2
        self.h = int(BOARD_H / GRID) + 2
        self.cells = bytearray(self.w * self.h)

    def mark(self, x1, y1, x2, y2, val=1):
        i1 = max(0, int(x1 / GRID)); j1 = max(0, int(y1 / GRID))
        i2 = min(self.w, int(math.ceil(x2 / GRID))); j2 = min(self.h, int(math.ceil(y2 / GRID)))
        for j in range(j1, j2):
            base = j * self.w
            for i in range(i1, i2):
                if val:
                    self.cells[base + i] = 1
                else:
                    self.cells[base + i] = 0

    def free(self, x1, y1, x2, y2):
        i1 = max(0, int(x1 / GRID)); j1 = max(0, int(y1 / GRID))
        i2 = min(self.w, int(math.ceil(x2 / GRID))); j2 = min(self.h, int(math.ceil(y2 / GRID)))
        for j in range(j1, j2):
            base = j * self.w
            for i in range(i1, i2):
                if self.cells[base + i]:
                    return False
        return True


# Disjoint free regions, EE section 12 (x1, y1, x2, y2)
REGIONS = [
    (3.5, 42.0, 58.0, 83.0),      # EC / USB / service
    (3.5, 14.0, 37.0, 40.0),      # power input + rails
    (95.0, 16.0, 132.0, 40.0),    # system / LEDs / audio
    (132.0, 9.0, 150.0, 40.0),    # analog
    (120.0, 41.0, 150.0, 87.0),   # wireless / LTE
    (151.0, 13.0, 176.5, 47.0),   # M.2 M-key head
    (151.0, 88.0, 176.5, 103.0),  # M.2 tail
    (58.5, 86.0, 132.0, 110.0),   # field I/O
    (3.5, 86.0, 58.5, 110.0),     # fieldbus
    (95.0, 83.0, 132.0, 86.0),    # channel LED row
    (133.0, 92.0, 176.5, 110.0),  # SIM / top right
    (58.0, 14.0, 94.0, 40.0),     # internal ports
    (3.5, 83.0, 58.0, 86.0),      # small row
]


def main():
    doc = load_yaml()
    b = pcbnew.BOARD()
    b.SetCopperLayerCount(6)
    b.SetFileName(os.path.join(ROOT, "Acadia.kicad_pcb"))
    b.GetDesignSettings().SetBoardThickness(MM(1.6))
    b.GetDesignSettings().m_CopperEdgeClearance = MM(0.5)
    b.GetDesignSettings().m_MinClearance = MM(0.09)
    b.GetDesignSettings().m_TrackMinWidth = MM(0.09)
    b.GetDesignSettings().m_MinThroughDrill = MM(0.2)

    # --- nets -------------------------------------------------------------
    netinfo = b.GetNetInfo()
    nets = {}
    for name in design.all_nets():
        ni = pcbnew.NETINFO_ITEM(b, name)
        b.Add(ni)
        nets[name] = ni

    # --- outline ----------------------------------------------------------
    def line(x1, y1, x2, y2):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        s.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(0.1))
        b.Add(s)
    line(0, 0, BOARD_W, 0); line(BOARD_W, 0, BOARD_W, BOARD_H)
    line(BOARD_W, BOARD_H, 0, BOARD_H); line(0, BOARD_H, 0, 0)

    # --- fixed geometry ---------------------------------------------------
    occ = Occupancy()
    occ_b = Occupancy()
    # side rails: no components within 3.5 mm of X edges
    occ.mark(-1, -1, 3.5, BOARD_H + 1)
    occ.mark(BOARD_W - 3.5, -1, BOARD_W + 1, BOARD_H + 1)
    # CM5 block and thermal keep-out
    occ.mark(59.0, 41.0, 116.0, 83.0)
    # M.2 card and LTE card areas
    occ.mark(120.0, 42.0, 150.0, 87.0)
    occ.mark(151.0, 17.0, 173.0, 99.0)
    # connector overhang bands
    occ.mark(0, -1, BOARD_W, 2.0)
    occ.mark(0, BOARD_H - 2.0, BOARD_W, BOARD_H + 1)
    # LED rows
    occ.mark(98.0, 20.0, 119.0, 24.0)
    occ.mark(10.0, 82.5, 129.0, 85.5)
    # mounting holes
    for h in doc["mounting_holes"]:
        occ.mark(h["x"] - h["keepout_radius"], h["y"] - h["keepout_radius"],
                 h["x"] + h["keepout_radius"], h["y"] + h["keepout_radius"])
        occ_b.mark(h["x"] - h["keepout_radius"], h["y"] - h["keepout_radius"],
                   h["x"] + h["keepout_radius"], h["y"] + h["keepout_radius"])
    # bottom side: side rails + the two rib pads only
    occ_b.mark(-1, -1, 3.5, BOARD_H + 1)
    occ_b.mark(BOARD_W - 3.5, -1, BOARD_W + 1, BOARD_H + 1)
    occ_b.mark(0, -1, BOARD_W, 12.0)
    occ_b.mark(0, 100.0, BOARD_W, BOARD_H + 1)
    for rib in doc["enclosure_reference"]["support_ribs"]:
        occ_b.mark(rib["x_center"] - rib["width"] / 2, rib["pad_y1"],
                   rib["x_center"] + rib["width"] / 2, rib["pad_y2"])

    # --- place parts ------------------------------------------------------
    yaml_conn = {}
    for edge in ("bottom", "top"):
        for c in doc["edge_connectors"].get(edge, []):
            yaml_conn[c["ref"]] = (c["x"], 0.0 if edge == "bottom" else BOARD_H, edge)
    for c in doc.get("end_plate_items", {}).get("top_pcb_access", []):
        yaml_conn[c["ref"]] = (c["x"], BOARD_H, "top")
    yaml_leds = {l["ref"]: (l["x"], l["y"]) for l in doc.get("leds", [])}

    placed = []
    footprint_objs = []
    # Largest first for packing stability.
    order = sorted(design.PARTS, key=lambda p: -(
        (p.get("x") is not None) * 1000 + 1))
    order = sorted(order, key=lambda p: -(len(p["pads"]) + 1))
    # fixed first
    fixed = [p for p in design.PARTS if p.get("x") is not None or p["alias"] in yaml_conn
             or p["alias"] in yaml_leds
             or p["alias"] in ("J1", "J2", "U_CM5", "H1", "H2")]
    rest = [p for p in design.PARTS if p not in fixed
            and p["alias"] != "U_LTE"]  # plugged M.2 card, not a PCB part

    def add_part(p, x, y, rot, side, occ_use=None):
        mod = fp_load(p["fp"])
        if mod is None:
            print("MISSING FOOTPRINT", p["fp"], "for", p["alias"])
            return None
        mod.SetReference(p["ref"])
        mod.SetValue(p["value"])
        mod.SetField("MPN", p["mpn"])
        mod.SetField("Manufacturer", p["manufacturer"])
        mod.SetField("Variant", p["variant"])
        mod.SetField("Alias", p["alias"])
        if p["dnp"]:
            mod.SetDNP(True)
        mod.SetOrientationDegrees(rot)
        b.Add(mod)
        if side == "bottom":
            mod.Flip(mod.GetPosition(), False)
        # position so the bounding-box centre is (x,y) for ordinary parts
        bb = mod.GetBoundingBox(False, False)
        cx = (bb.GetX() + bb.GetWidth() / 2) / 1e6
        cy = (bb.GetY() + bb.GetHeight() / 2) / 1e6
        mod.SetPosition(pcbnew.VECTOR2I(MM(x - cx), MM(y - cy)))
        # assign nets
        for pad in mod.Pads():
            n = pad.GetNumber()
            net = p["pads"].get(n)
            if net and net in nets:
                pad.SetNet(nets[net])
        footprint_objs.append(mod)
        placed.append((p, x, y, rot, side))
        bb = mod.GetBoundingBox(False, False)
        ou = occ_use if occ_use is not None else occ
        ou.mark(bb.GetX() / 1e6 - 0.5, bb.GetY() / 1e6 - 0.5,
                (bb.GetX() + bb.GetWidth()) / 1e6 + 0.5,
                (bb.GetY() + bb.GetHeight()) / 1e6 + 0.5)
        # through-hole top parts also block the bottom side
        if side == "top" and any(pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                                 for pad in mod.Pads()):
            occ_b.mark(bb.GetX() / 1e6 - 0.8, bb.GetY() / 1e6 - 0.8,
                       (bb.GetX() + bb.GetWidth()) / 1e6 + 0.8,
                       (bb.GetY() + bb.GetHeight()) / 1e6 + 0.8)
        return mod

    # 1. fixed / explicit
    for p in fixed:
        alias = p["alias"]
        if alias in yaml_leds:
            lx, ly = yaml_leds[alias]
            add_part(p, lx, ly, 0, "top")
        elif alias in yaml_conn:
            x, y, edge = yaml_conn[alias]
            rot = 0 if edge == "bottom" else 180
            # edge alignment: place bbox against the board edge
            mod = fp_load(p["fp"])
            if mod is None:
                continue
            mod.SetOrientationDegrees(rot)
            bb = mod.GetBoundingBox(False, False)
            w, h = bb.GetWidth() / 1e6, bb.GetHeight() / 1e6
            by = 0.0 if edge == "bottom" else BOARD_H - h
            add_part(p, x, by + h / 2, rot, p["side"])
        elif p.get("x") is not None:
            add_part(p, p["x"], p["y"], p["rot"], p["side"])
        elif alias in ("J1", "J2", "U_CM5"):
            add_part(p, p["x"], p["y"], 0, "top")
        else:
            add_part(p, p.get("x", 90), p.get("y", 55), p["rot"], p["side"])

    # 2. pack the rest
    for p in rest:
        mod = fp_load(p["fp"])
        if mod is None:
            continue
        mod.SetOrientationDegrees(p["rot"])
        bb = mod.GetBoundingBox(False, False)
        w = bb.GetWidth() / 1e6 + 1.2
        h = bb.GetHeight() / 1e6 + 1.2
        pos = None
        # global first-fit packer over the whole board, avoiding every marked
        # keep-out (side rails, CM5, M.2/LTE cards, connector bands, holes)
        yy = 2.0
        while yy + h <= 108.0 and pos is None:
            xx = 3.5
            while xx + w <= 176.5:
                if occ.free(xx, yy, xx + w, yy + h):
                    pos = (xx + w / 2, yy + h / 2)
                    break
                xx += GRID
            yy += GRID
        if pos is None:
            # bottom-side pass for low-profile parts (<= 6.5 mm)
            yy = 2.0
            while yy + h <= 108.0 and pos is None:
                xx = 3.5
                while xx + w <= 176.5:
                    if occ_b.free(xx, yy, xx + w, yy + h):
                        pos = (xx + w / 2, yy + h / 2)
                        break
                    xx += GRID
                yy += GRID
            if pos is not None:
                add_part(p, pos[0], pos[1], p["rot"], "bottom", occ_b)
                continue
        if pos is None:
            # last-resort deterministic fallback (reported by check_placement)
            pos = (90 + (len(placed) % 30) * 2.0, 55 + (len(placed) // 30) * 2.0)
        add_part(p, pos[0], pos[1], p["rot"], p["side"])

    # --- zones ------------------------------------------------------------
    def add_zone(layer, net, inset=0.6, xinset=None):
        z = pcbnew.ZONE(b)
        z.SetLayer(layer)
        z.SetNet(nets[net])
        z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
        z.SetMinThickness(MM(0.15))
        o = z.Outline()
        o.NewOutline()
        xi = inset if xinset is None else xinset
        pts = [(xi, inset), (BOARD_W - xi, inset),
               (BOARD_W - xi, BOARD_H - inset), (xi, BOARD_H - inset)]
        for (x, y) in pts:
            o.Append(MM(x), MM(y))
        b.Add(z)
        return z

    for layer, net in ((pcbnew.F_Cu, "GND"), (pcbnew.In1_Cu, "GND"),
                       (pcbnew.In4_Cu, "GND"), (pcbnew.B_Cu, "GND"),
                       (pcbnew.In2_Cu, "+3V3_SYS"), (pcbnew.In3_Cu, "+5V_SYS")):
        add_zone(layer, net, 0.6 if layer not in (pcbnew.In1_Cu, pcbnew.In4_Cu) else 1.0,
                 1.7 if layer in (pcbnew.F_Cu, pcbnew.B_Cu) else 2.0)

    # --- stitching vias ---------------------------------------------------
    for x in range(4, int(BOARD_W) - 3, 8):
        for y in (4, int(BOARD_H) - 4):
            if occ.free(x - 1, y - 1, x + 1, y + 1):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetNet(nets["GND"])
                b.Add(v)
    for y in range(8, int(BOARD_H) - 5, 10):
        for x in (4, int(BOARD_W) - 4):
            if occ.free(x - 1, y - 1, x + 1, y + 1):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                v.SetWidth(MM(0.6)); v.SetDrill(MM(0.3))
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
                v.SetNet(nets["GND"])
                b.Add(v)

    # --- a few power tracks (remaining nets via Freerouting) -------------
    def track(net, pts, width=1.0, layer=pcbnew.F_Cu):
        p = design.part_by_ref
        for a, bb in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(MM(a[0]), MM(a[1])))
            t.SetEnd(pcbnew.VECTOR2I(MM(bb[0]), MM(bb[1])))
            t.SetWidth(MM(width)); t.SetLayer(layer); t.SetNet(nets[net])
            b.Add(t)

    # power stubs are added by tools/route.py after placement checks

    # --- silkscreen / fab text -------------------------------------------
    for txt, x, y, size, layer in (
            ("Acadia rev-A", 90, 106, 2.5, pcbnew.F_SilkS),
            ("SoCcentric", 90, 103, 1.8, pcbnew.F_SilkS),
            ("SELV ONLY - max 30 V DC / 24 V AC 3 A", 114, 90, 1.2, pcbnew.F_SilkS),
            ("12-30 V DC - NO AC", 12, 6, 1.2, pcbnew.F_SilkS),
            ("ISOLATED", 30, 88, 1.2, pcbnew.F_SilkS)):
        t = pcbnew.PCB_TEXT(b)
        t.SetText(txt)
        t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetLayer(layer)
        b.Add(t)

    # --- fiducials --------------------------------------------------------
    for x, y in ((6, 6), (174, 6), (6, 104)):
        mod = pcbnew.FOOTPRINT(b)
        mod.SetReference("FID1")
        mod.SetValue("Fiducial")
        pad = pcbnew.PAD(mod)
        pad.SetNumber("1"); pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0)))
        pad.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET(); ls.addLayer(pcbnew.F_Cu); ls.addLayer(pcbnew.F_Mask)
        pad.SetLayerSet(ls); mod.Add(pad)
        mod.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
        b.Add(mod)

    # --- fill zones -------------------------------------------------------
    print("zones created", len(b.Zones()))

    b.Save(os.path.join(ROOT, "Acadia.kicad_pcb"))
    with open(os.path.join(ROOT, "tools", "placement.json"), "w") as f:
        json.dump([{"ref": p["ref"], "alias": p["alias"], "x": x, "y": y,
                    "rot": rot, "side": side}
                   for (p, x, y, rot, side) in placed], f, indent=1)
    print(f"saved Acadia.kicad_pcb with {len(placed)} footprints, "
          f"{len(b.GetTracks())} tracks/vias, {len(b.Zones())} zones")


if __name__ == "__main__":
    main()
