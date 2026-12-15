"""Deterministic KiCad 10 schematic writer.

Writes flat hierarchical sheets: every part is drawn as a rectangular symbol
whose pads come from the real footprint, and every connected pad leaves the
symbol on a 2.54 mm stub to a global label carrying the exact net name from
tools/design.py.  Unconnected pads get a no-connect flag.

The output is intentionally simple and machine-readable; the netlist is the
contract checked by tools/verify_netlist.py.
"""
from __future__ import annotations

import os
import uuid

import pcbnew

KFPATH = "/usr/share/kicad/footprints"
HERE = os.path.dirname(os.path.abspath(__file__))
ACADIA_LIB = os.path.join(HERE, "..", "lib", "Acadia.pretty")


def U():
    return str(uuid.uuid4())


def footprint_pads(fp: str) -> list[str]:
    """Return unique pad numbers for a footprint id (lib:name)."""
    if fp.startswith("Acadia:"):
        lib, name = "Acadia", fp.split(":", 1)[1]
        path = ACADIA_LIB
    else:
        lib, name = fp.split(":", 1)
        path = os.path.join(KFPATH, lib + ".pretty")
    try:
        io = pcbnew.PCB_IO_KICAD_SEXPR()
        mod = io.FootprintLoad(path, name)
        if mod is None:
            raise RuntimeError("not found")
        seen, out = set(), []
        for pad in mod.Pads():
            n = pad.GetNumber()
            if n and n not in seen:
                seen.add(n)
                out.append(n)
        # Natural sort: 1,2,...,10,MP1
        def key(s):
            return (0, int(s)) if s.isdigit() else (1, s)
        return sorted(out, key=key)
    except Exception:
        # Fall back to the pads the intent uses (keeps the build alive if a
        # vendor library is absent); check_libs.py reports the missing model.
        return []


def symbol_def(part: dict, pads: list[str]) -> tuple[str, dict]:
    name = part["ref"].replace("/", "_")
    n = max(len(pads), 1)
    pitch = 2.54
    nleft = (n + 1) // 2
    nright = n - nleft
    height = max(nleft, nright) * pitch + 5.08
    width = 25.4
    top = (max(nleft, nright) - 1) * pitch / 2
    body = f'''(symbol "Acadia:{name}" (pin_names (offset 0.254) hide) (pin_numbers hide)
      (exclude_from_sim no) (in_bom yes) (on_board yes)
      (property "Reference" "{part['ref'][0]}" (at 0 {height/2+2.54:.3f} 0)
        (effects (font (size 1.27 1.27))))
      (property "Value" "{part['value']}" (at 0 {-height/2-2.54:.3f} 0)
        (effects (font (size 1.27 1.27))))
      (property "Footprint" "{part['fp']}" (at 0 0 0)
        (effects (font (size 1.27 1.27)) hide))
      (property "Datasheet" "" (at 0 0 0)
        (effects (font (size 1.27 1.27)) hide))
      (symbol "{name}_0_1"
        (rectangle (start -{width/2:.3f} {-height/2:.3f}) (end {width/2:.3f} {height/2:.3f})
          (stroke (width 0) (type default)) (fill (type background)))
      )
      (symbol "{name}_1_1"
'''
    pins = {}
    for i, pnum in enumerate(pads):
        if i < nleft:
            px = -width / 2 - 2.54
            py = top - i * pitch
            orient = 0
            side = "L"
        else:
            px = width / 2 + 2.54
            py = top - (i - nleft) * pitch
            orient = 180
            side = "R"
        net = part["pads"].get(pnum, "")
        pname = net if net else "NC"
        body += (f'        (pin passive line (at {px:.3f} {py:.3f} {orient}) (length 2.54)\n'
                 f'          (name "{pname}" (effects (font (size 1.016 1.016))))\n'
                 f'          (number "{pnum}" (effects (font (size 1.016 1.016)))))\n')
        pins[pnum] = (px, py, side, net)
    body += "      )\n    )\n"
    return body, pins


def part_instance(part: dict, pads: list[str], pins: dict, at_x: float, at_y: float) -> str:
    name = part["ref"].replace("/", "_")
    s = f'''  (symbol (lib_id "Acadia:{name}") (at {at_x:.3f} {at_y:.3f} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp {'yes' if part['dnp'] else 'no'})
    (uuid "{U()}")
    (property "Reference" "{part['ref']}" (at {at_x:.3f} {at_y - 2.54:.3f} 0)
      (effects (font (size 1.27 1.27))))
    (property "Value" "{part['value']}" (at {at_x:.3f} {at_y + 2.54:.3f} 0)
      (effects (font (size 1.27 1.27))))
    (property "Footprint" "{part['fp']}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.27 1.27)) hide))
    (property "Datasheet" "{part.get('datasheet','')}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.27 1.27)) hide))
    (property "Alias" "{part.get('alias','')}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.0 1.0)) hide))
    (property "MPN" "{part['mpn']}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.0 1.0)) hide))
    (property "Manufacturer" "{part['manufacturer']}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.0 1.0)) hide))
    (property "Variant" "{part['variant']}" (at {at_x:.3f} {at_y:.3f} 0)
      (effects (font (size 1.0 1.0)) hide))
'''
    for pnum in pads:
        s += f'    (pin "{pnum}" (uuid "{U()}"))\n'
    s += (f'    (instances (project "Acadia" (path "/{{ROOT}}" '
          f'(reference "{part["ref"]}") (unit 1))))\n  )\n')
    return s


def graphics_for(part: dict, pins: dict, at_x: float, at_y: float) -> str:
    """Stub wires + global labels / no-connect flags for every pin."""
    out = []
    for pnum, (px, py, side, net) in pins.items():
        gx = at_x + px
        gy = at_y - py
        if net:
            if side == "L":
                ex = gx - 2.54
                rot = 180
                just = "right"
            else:
                ex = gx + 2.54
                rot = 0
                just = "left"
            out.append(f'  (wire (pts (xy {gx:.3f} {gy:.3f}) (xy {ex:.3f} {gy:.3f}))\n'
                       f'    (stroke (width 0) (type default)) (uuid "{U()}"))\n')
            out.append(f'  (global_label "{net}" (shape input) (at {ex:.3f} {gy:.3f} {rot})\n'
                       f'    (fields_autoplaced) (effects (font (size 1.016 1.016)) (justify {just}))\n'
                       f'    (uuid "{U()}"))\n')
        else:
            out.append(f'  (no_connect (at {gx:.3f} {gy:.3f}) (uuid "{U()}"))\n')
    return "".join(out)


def write_sheet(path: str, title: str, parts: list[dict], root_uuid: str,
                page: str = "2", paper: str = "A1") -> None:
    # Build symbols and pack parts into columns.
    all_syms = []
    layouts = []
    for p in parts:
        pads = footprint_pads(p["fp"])
        if not pads:
            pads = sorted(p["pads"].keys(), key=lambda s: (not s.isdigit(), s))
        sdef, pins = symbol_def(p, pads)
        all_syms.append(sdef)
        layouts.append((p, pads, pins, max(len(pads), 1)))

    # simple packing: columns, tallest first within a column
    margin_x, margin_y = 20.0, 20.0
    col_w = 70.0
    x = margin_x
    y = margin_y
    placements = []
    col_height = 560.0
    for p, pads, pins, n in layouts:
        nleft = (n + 1) // 2
        height = max(nleft, n - nleft) * 2.54 + 5.08 + 8.0
        if y + height > margin_y + col_height:
            x += col_w
            y = margin_y
        placements.append((p, pads, pins, x, y + 2.54))
        y += height + 6.0

    body = []
    for p, pads, pins, ax, ay in placements:
        body.append(part_instance(p, pads, pins, ax, ay))
        body.append(graphics_for(p, pins, ax, ay))

    txt = f'''(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")
  (uuid "{U()}")
  (paper "{paper}")
  (title_block
    (title "Acadia rev-A — {title}")
    (date "2026-12-08")
    (rev "rev-A")
    (company "SoCcentric")
    (comment 1 "Designed by: LLM agent")
    (comment 2 "Reviewed by: —")
    (comment 3 "Sheet {page}: {title}")
  )
  (lib_symbols
{"".join(all_syms)}  )
{"".join(body)}  (sheet_instances (path "/" (page "{page}")))
)
'''
    with open(path, "w") as f:
        f.write(txt)
    print("wrote", path, f"({len(parts)} parts)")


def write_root(path: str, root_uuid: str, sheets: list[tuple[str, str, str]]) -> None:
    """sheets = [(page, sheetname, filename)]"""
    body = []
    x, y = 30.0, 30.0
    for i, (page, name, fname) in enumerate(sheets):
        body.append(f'''  (sheet (at {x} {y}) (size 60 30) (fields_autoplaced)
    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000))
    (uuid "{U()}")
    (property "Sheetname" "{name}" (at {x} {y-2} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
    (property "Sheetfile" "{fname}" (at {x} {y+32} 0) (effects (font (size 1.27 1.27)) (justify left top)))
    (instances (project "Acadia" (path "/" (page "{page}"))))
  )
''')
        x += 75.0
        if x > 760:
            x = 30.0
            y += 55.0
    txt = f'''(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0")
  (uuid "{root_uuid}")
  (paper "A2")
  (title_block
    (title "Acadia rev-A — CM5 carrier board")
    (date "2026-12-08")
    (rev "rev-A")
    (company "SoCcentric")
    (comment 1 "Designed by: LLM agent")
    (comment 2 "Reviewed by: —")
    (comment 3 "DIN-rail building-automation gateway")
  )
  (lib_symbols)
{"".join(body)}  (sheet_instances (path "/" (page "1")))
)
'''
    with open(path, "w") as f:
        f.write(txt)
    print("wrote", path)
