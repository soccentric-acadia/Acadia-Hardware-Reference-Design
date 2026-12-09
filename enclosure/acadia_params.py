"""Acadia rev-A enclosure: shared parameter / interface reader.

Single entry point for every number the generator, the exporter and the
drawing producer are allowed to use:

  * ``params.csv``   - every value of ME build order section 4 plus the derived
                       values and the engineering constants (aliases, values,
                       tolerances, expressions, source of truth, description).
  * ``soccentric-acadia-interface.yaml`` - the EE/ME geometry contract
                       (positions of connectors, LEDs, antennas, SIM, ribs).

No feature code is allowed to contain a literal dimension; it reads this
module.  Nothing here imports FreeCAD, so the module is also usable from the
host python3 for a quick look at the parameter table.
"""

from __future__ import annotations

import csv
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                       # Acadia-Hardware-Reference-Design
OUT_DIR = os.path.join(ROOT, "output", "enclosure")
DRAW_DIR = os.path.join(OUT_DIR, "drawings")
LABEL_DIR = os.path.join(OUT_DIR, "labels")
PARAMS_CSV = os.path.join(HERE, "params.csv")
FCSTD = os.path.join(HERE, "Acadia-Enclosure.FCStd")
PCB_STEP = os.path.join(ROOT, "output", "3d", "Acadia.step")

_YAML_CANDIDATES = [
    os.path.join(ROOT, "soccentric-acadia-interface.yaml"),
    os.path.join(ROOT, "docs", "soccentric-acadia-interface.yaml"),
    os.path.join(os.path.dirname(ROOT), "soccentric-acadia-interface.yaml"),
]


# --------------------------------------------------------------------------
# parameters
# --------------------------------------------------------------------------
def _num(text):
    try:
        return float(text)
    except (TypeError, ValueError):
        return text


def _eval(expr, env):
    """Evaluate a params.csv expression: names, numbers, + - * / ( ) and the
    functions min/max/round/abs.  No other builtins are reachable."""
    allow = {k: v for k, v in env.items() if isinstance(v, (int, float))}
    allow.update({"min": min, "max": max, "round": round, "abs": abs})
    return float(eval(expr, {"__builtins__": {}}, allow))  # noqa: S307 - authored file


def load_params(path=None):
    """Return (ordered rows, flat {alias: value}) from params.csv."""
    path = path or PARAMS_CSV
    rows, env = [], {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            alias = row["alias"].strip()
            value = (row.get("value") or "").strip()
            expr = (row.get("expression") or "").strip()
            if expr:
                val = _eval(expr, env)
                row["computed"] = repr(val)
            elif value:
                val = _num(value)
            else:
                raise ValueError("param %s has neither value nor expression" % alias)
            env[alias] = val
            row["resolved"] = val
            rows.append(row)
    return rows, env


_CACHE = {}


def P():
    """Flat alias -> value dict (cached)."""
    if "p" not in _CACHE:
        _CACHE["p"] = load_params()[1]
    return _CACHE["p"]


def load_yaml(path=None):
    import yaml  # PyYAML ships with FreeCAD and is present on the host

    for cand in ([path] if path else []) + _YAML_CANDIDATES:
        if cand and os.path.exists(cand):
            with open(cand, "r", encoding="utf-8") as fh:
                return yaml.safe_load(fh)
    raise FileNotFoundError("soccentric-acadia-interface.yaml not found (looked in %s)"
                            % ", ".join(_YAML_CANDIDATES))


# --------------------------------------------------------------------------
# geometry shared by generate.py / export.py / drawings.py
# --------------------------------------------------------------------------
def _openings(y, plate_t):
    """Finish every YAML edge connector opening: cut-out + clearance per side."""
    p = P()
    clr = p["clr_metal"]
    out = []
    for edge, signs in (("bottom", -1.0), ("top", +1.0)):
        for c in y["edge_connectors"][edge]:
            z = p["pcb_top_z"] + float(c["z_center"])
            out.append(dict(
                ref=c["ref"], edge=edge, side=signs, x=float(c["x"]), z=z,
                cutout_w=float(c["cutout_w"]), cutout_h=float(c["cutout_h"]),
                w=float(c["cutout_w"]) + 2 * clr, h=float(c["cutout_h"]) + 2 * clr,
                mate=c.get("mate"), label=c.get("label"), desc=c.get("desc"),
                mpn=c.get("mpn"), basis=c.get("cutout_basis"),
            ))
    return out


def geometry():
    """Every position the model, the exporter and the drawings share."""
    p = P()
    y = load_yaml()
    g = {"p": p, "y": y}

    # ---- profile / extrusion frame -------------------------------------
    g.update(
        ext_y0=p["ext_y0"], ext_y1=p["ext_y1"], ext_len=p["ext_len"],
        outer_x_min=p["outer_x_min"], outer_x_max=p["outer_x_max"],
        inner_x_min=p["inner_x_min"], inner_x_max=p["inner_x_max"],
        outer_W=p["outer_W"], outer_D=p["outer_D"], outer_H=p["outer_H"],
        inner_front_z=p["inner_front_z"],
    )

    # ---- plates ---------------------------------------------------------
    g["plate"] = {
        "bottom": dict(edge="bottom", y0=p["endplate_bottom_y0"], y1=p["ext_y0"],
                       outer_face=p["endplate_bottom_y0"], inner_face=p["ext_y0"]),
        "top": dict(edge="top", y0=p["ext_y1"], y1=p["endplate_top_y1"],
                    outer_face=p["endplate_top_y1"], inner_face=p["ext_y1"]),
    }

    # ---- openings -------------------------------------------------------
    g["openings"] = _openings(y, p["endplate_t"])
    for plate in g["plate"].values():
        plate["openings"] = [o for o in g["openings"] if o["edge"] == plate["edge"]]

    # ---- antennas -------------------------------------------------------
    ants = []
    for a in y["end_plate_items"]["top"]:
        ants.append(dict(ref=a["ref"], x=float(a["x"]),
                         z=p["pcb_top_z"] + float(a["z_center"]),
                         z_center=float(a["z_center"]), label=a.get("label"),
                         desc=a.get("desc")))
    g["antennas"] = ants

    # ---- SIM ------------------------------------------------------------
    s = y["end_plate_items"]["top_pcb_access"][0]
    g["sim"] = dict(
        ref=s["ref"], x=float(s["x"]), z=p["pcb_top_z"] + float(s["z_center"]),
        z_center=float(s["z_center"]), travel=float(s.get("card_travel", p["sim_card_travel"])),
        proud=float(s.get("latched_card_proud_of_plate", p["sim_card_proud"])),
        insert_dir=s.get("card_insert_direction", "-Y"),
        slot_w=p["sim_hole_w"], slot_h=p["sim_hole_h"],
        nut_x=[float(s["x"]) - p["sim_screw_x_offset"],
               float(s["x"]) + p["sim_screw_x_offset"]],
    )

    # ---- LEDs / light pipes --------------------------------------------
    leds = []
    for led in y["leds"]:
        # status row lives at y = 22 (5 LEDs), channel row at y = 84
        status = float(led["y"]) < 50.0
        hole = p["lp_hole_d_status"] if status else p["lp_hole_d_chan"]
        pipe = p["lp_d_status"] if status else p["lp_d_chan"]
        leds.append(dict(ref=led["ref"], x=float(led["x"]), y=float(led["y"]),
                         color=led["color"], meaning=led.get("meaning", ""),
                         status=status, hole_d=hole, pipe_d=pipe))
    g["leds"] = leds
    g["lp_length"] = p["lp_length"]

    # ---- screws ---------------------------------------------------------
    cs = []
    for k in range(int(p["cover_screw_count"])):
        yy = p["cover_screw_y1"] + k * p["cover_screw_pitch_actual"]
        for x, tag in ((p["cover_channel_x_left"], "L"), (p["cover_channel_x_right"], "R")):
            cs.append(dict(ref="SC_COVER_%s%d" % (tag, k + 1), x=x, y=yy,
                           thread="M3", d=p["M3_d"], length=8.0,
                           model_d=p["screwport_d"] - 0.1,
                           head="ISO 14581 M3x8 A2", engagement_face=p["inner_front_z"],
                           direction=(0, 0, -1)))
    g["cover_screws"] = cs

    eps = []
    for edge, yy, ln in (("bottom", p["ext_y0"], 1.0), ("top", p["ext_y1"], -1.0)):
        for x, tag in ((p["cover_channel_x_left"], "L"), (p["cover_channel_x_right"], "R")):
            for z, ztag in ((p["endplate_screw_z1"], "lo"), (p["endplate_screw_z2"], "hi")):
                eps.append(dict(ref="SC_%s_%s_%s" % (edge.upper(), tag, ztag), x=x, z=z,
                                edge=edge, thread="M3", d=p["M3_d"], length=8.0,
                                model_d=p["tap_drill_M3"],
                                head="ISO 14581 M3x8 A2",
                                direction=(0, ln, 0), plate_t=p["endplate_t"]))
    g["endplate_screws"] = eps

    ribs = []
    for i, x in enumerate((p["rib_x1"], p["rib_x2"]), start=1):
        ribs.append(dict(ref="SC_RIB%d" % i, x=x, y=p["rib_screw_y"], z=p["rib_top_z"],
                         thread="M3", d=p["M3_d"], length=8.0,
                         model_d=p["tap_drill_M3"],
                         head="ISO 7380 M3x8 A2 + serrated washer",
                         washer_t=0.6, depth=p["rib_screw_depth"],
                         hole_d=p["rib_screw_hole_d"]))
    g["rib_screws"] = ribs

    g["din_screws"] = [
        dict(ref="SC_DIN%d" % i, x=p["board_L"] / 2, y=yy, thread="M4", d=p["M4_d"],
             length=6.0, head="ISO 7380 M4x6 A2", depth=p["din_hole_depth"],
             hole_d=p["tap_drill_M4"], model_d=p["tap_drill_M4"])
        for i, yy in enumerate((p["din_hole_y1"], p["din_hole_y2"]), start=1)]

    g["sim_screws"] = [
        dict(ref="SC_SIM%d" % i, x=x, z=g["sim"]["z"], thread="M2", d=p["M2_d"],
             length=6.0, head="ISO 7045 M2x6 A2", model_d=p["sim_tap_d"],
             nut_thread_h=p["sim_nut_thread_h"], hole_d=p["sim_tap_d"])
        for i, x in enumerate(g["sim"]["nut_x"], start=1)]

    # ---- thermal --------------------------------------------------------
    cm5 = [h for h in y["heat_sources"] if h["ref"] == "U_CM5"][0]
    g["pedestal"] = dict(x=float(cm5["x"]), y=float(cm5["y"]),
                         size=p["pedestal_xy"], height=p["pedestal_h"],
                         z_top=p["inner_front_z"], z_bottom=p["inner_front_z"] - p["pedestal_h"])
    g["soc_top_z"] = p["pcb_top_z"] + p["cm5_h_above_pcb"]

    # ---- PCB ------------------------------------------------------------
    g["pcb"] = dict(L=p["board_L"], W=p["board_W"], t=p["board_t"],
                    z0=p["pcb_origin_z"])

    # ---- label recess ---------------------------------------------------
    xs = [l["x"] for l in leds]
    ys = [l["y"] for l in leds]
    g["label_recess"] = dict(
        x0=min(xs) - p["label_recess_margin"], x1=max(xs) + p["label_recess_margin"],
        y0=min(ys) - p["label_recess_margin"], y1=max(ys) + p["label_recess_margin"],
        depth=p["label_recess_depth"])
    return g


# --------------------------------------------------------------------------
# small helpers used by all three scripts
# --------------------------------------------------------------------------
def ensure_dirs():
    for d in (OUT_DIR, DRAW_DIR, LABEL_DIR):
        os.makedirs(d, exist_ok=True)


def check_params_against_yaml(g):
    """Cross-check the duplicated YAML values.  Returns a list of warnings."""
    p, y, warn = g["p"], g["y"], []
    pairs = [
        ("board_L", y["board"]["size_x"]), ("board_W", y["board"]["size_y"]),
        ("board_t", y["board"]["thickness"]),
        ("thickness_tol", y["board"]["thickness_tol"]),
        ("side_gap", y["enclosure_reference"]["pcb_slot_engagement"]),
        ("pcb_z", y["enclosure_reference"]["pcb_bottom_z_in_enclosure"]),
        ("pcb_to_cover", y["enclosure_reference"]["inner_front_wall_z_from_pcb_bottom"]),
        ("rib_relief_h", y["enclosure_reference"]["rib_relief_height"]),
        ("clr_metal", y["opening_rule"]["clearance_per_side"]),
        ("min_web", y["opening_rule"]["min_web_after_clearance"]),
        ("receptacle_face_behind_plate", y["enclosure_reference"]["receptacle_face_behind_plate_outer"]),
        ("bottom_overhang", y["board"]["edge_connector_overhang_max"]),
        ("top_overhang", y["board"]["edge_connector_overhang_max"]),
        ("tool_envelope_d", y["end_plate_items"]["tool_envelope_d"]),
        ("lp_d_status", y["light_pipe"]["diameter_status_leds"]),
        ("lp_d_chan", y["light_pipe"]["diameter_channel_leds"]),
        ("lp_bottom_gap", y["light_pipe"]["pipe_bottom_gap_to_led"]),
    ]
    for alias, yval in pairs:
        if abs(float(p[alias]) - float(yval)) > 1e-9:
            warn.append("params.csv %s=%s differs from YAML %s" % (alias, p[alias], yval))
    for h in y["mounting_holes"]:
        alias = "rib_x1" if h["ref"] == "H1" else "rib_x2"
        if abs(float(p[alias]) - float(h["x"])) > 1e-9:
            warn.append("params.csv %s=%s differs from YAML %s.x" % (alias, p[alias], h["ref"]))
        if abs(float(p["rib_h"]) - float(h["rib_height_from_back_wall"])) > 1e-9:
            warn.append("params.csv rib_h=%s differs from YAML %s.rib_height_from_back_wall"
                        % (p["rib_h"], h["ref"]))
        if abs(float(p["rib_screw_y"]) - float(h["y"])) > 1e-9:
            warn.append("params.csv rib_screw_y=%s differs from YAML %s.y" % (p["rib_screw_y"], h["ref"]))
    for r in y["enclosure_reference"]["support_ribs"]:
        if abs(p["rib_x1"] - float(r["x_center"])) > 1e-9 and abs(p["rib_x2"] - float(r["x_center"])) > 1e-9:
            warn.append("YAML support_ribs x_center %s not in params" % r["x_center"])
        if abs(p["rib_pad_y1"] - float(r["pad_y1"])) > 1e-9:
            warn.append("params.csv rib_pad_y1 differs from YAML support_ribs.pad_y1")
        if abs(p["rib_pad_y2"] - float(r["pad_y2"])) > 1e-9:
            warn.append("params.csv rib_pad_y2 differs from YAML support_ribs.pad_y2")
        if abs(p["rib_w"] - float(r["width"])) > 1e-9:
            warn.append("params.csv rib_w differs from YAML support_ribs.width")
    return warn


if __name__ == "__main__":
    rows, env = load_params()
    print("%d parameters" % len(env))
    for r in rows:
        if r.get("expression"):
            print("  %-30s = %-10s  (%s)" % (r["alias"], r["resolved"], r["expression"]))
    g = geometry()
    print("ext_len=%.3f outer=%.2f x %.2f x %.2f" %
          (g["ext_len"], g["outer_W"], g["outer_H"], g["outer_D"]))
    print("openings=%d leds=%d antennas=%d" % (len(g["openings"]), len(g["leds"]), len(g["antennas"])))
    for w in check_params_against_yaml(g):
        print("WARN", w)
