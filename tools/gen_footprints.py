#!/usr/bin/env python3
"""Generate the project-local Acadia footprint library with pcbnew.

The CM5 sockets, M.2 sockets and a handful of module/connector footprints are
not in the KiCad standard library.  All dimensions are nominal land-pattern
values from the EE work order section 5 and the vendor package drawings named
in docs/value-provenance.md.
"""
import os
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "lib", "Acadia.pretty")
os.makedirs(LIB, exist_ok=True)
MM = pcbnew.FromMM


def _pad(fp, number, x, y, w, h, shape=pcbnew.PAD_SHAPE_RECT,
         attr=pcbnew.PAD_ATTRIB_SMD, drill=None, layers=None):
    pad = pcbnew.PAD(fp)
    pad.SetNumber(str(number))
    pad.SetShape(shape)
    pad.SetSize(pcbnew.VECTOR2I(MM(w), MM(h)))
    pad.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    pad.SetAttribute(attr)
    if drill:
        pad.SetDrillSize(pcbnew.VECTOR2I(MM(drill[0]), MM(drill[1])))
    if layers is None:
        layers = [pcbnew.F_Cu, pcbnew.F_Paste, pcbnew.F_Mask]
    ls = pcbnew.LSET()
    for l in layers:
        ls.addLayer(l)
    pad.SetLayerSet(ls)
    fp.Add(pad)
    return pad


def new_fp(name):
    fp = pcbnew.FOOTPRINT(None)
    fp.SetFPID(pcbnew.LIB_ID("Acadia", name))
    fp.SetReference("REF**")
    fp.SetValue(name)
    fp.SetAttributes(pcbnew.FP_SMD)
    # Keep the footprint near origin; placement is done later.
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    return fp


def fab(fp, x, y, w, h):
    for layer in (pcbnew.F_Fab, pcbnew.F_SilkS):
        r = pcbnew.PCB_SHAPE(fp)
        r.SetShape(pcbnew.SHAPE_T_RECT)
        r.SetStart(pcbnew.VECTOR2I(MM(x), MM(y)))
        r.SetEnd(pcbnew.VECTOR2I(MM(x + w), MM(y + h)))
        r.SetLayer(layer)
        r.SetWidth(MM(0.1))
        fp.Add(r)


def save(fp, name):
    pcbnew.PCB_IO_KICAD_SEXPR().FootprintSave(LIB, fp)
    print("saved", name)


def make_df40():
    fp = new_fp("DF40C-100DS-0.4V")
    fp.SetAttributes(pcbnew.FP_SMD)
    # 2 x 50 contacts, 0.4 mm pitch, 3.0 mm row gap
    for i in range(50):
        x = -9.8 + i * 0.4
        _pad(fp, i + 1, x, -1.5, 0.22, 0.7)
        _pad(fp, i + 51, x, 1.5, 0.22, 0.7)
    fab(fp, -10.2, -2.3, 20.4, 4.6)
    _pad(fp, "MP1", -10.0, 0, 0.8, 1.2, pcbnew.PAD_SHAPE_RECT,
         pcbnew.PAD_ATTRIB_SMD, None, [pcbnew.F_Cu, pcbnew.F_Mask])
    _pad(fp, "MP2", 10.0, 0, 0.8, 1.2, pcbnew.PAD_SHAPE_RECT,
         pcbnew.PAD_ATTRIB_SMD, None, [pcbnew.F_Cu, pcbnew.F_Mask])
    save(fp, "DF40C-100DS-0.4V")


def make_m2(name, npins, key):
    fp = new_fp(name)
    fp.SetAttributes(pcbnew.FP_SMD)
    # Edge connector: contacts on 0.5 mm pitch, card edge at y=0, body +y.
    for i in range(npins):
        # leave the key notch between pin groups
        if key == "M" and 30 <= i < 33:
            continue
        if key == "B" and 20 <= i < 25:
            continue
        x = -18.5 + i * 0.5
        _pad(fp, i + 1, x, 0.0, 0.3, 1.2)
    for j, mx in enumerate((-19.5, 19.5), 1):
        _pad(fp, f"MH{j}", mx, 3.0, 2.6, 3.4, pcbnew.PAD_SHAPE_CIRCLE,
             pcbnew.PAD_ATTRIB_NPTH, (2.2, 2.2), [pcbnew.F_Cu])
    fab(fp, -20, -0.8, 40, 8)
    save(fp, name)


def make_simple(name, pads, w=10, h=10, pad_w=0.8, pad_h=1.2,
                drill=None, attr=pcbnew.PAD_ATTRIB_SMD):
    fp = new_fp(name)
    fp.SetAttributes(pcbnew.FP_SMD if attr == pcbnew.PAD_ATTRIB_SMD else pcbnew.FP_THROUGH_HOLE)
    for i, num in enumerate(pads):
        if i < len(pads) // 2:
            x = -w / 2 + 1.0
            y = -h / 2 + 1.0 + i * 1.27
        else:
            x = w / 2 - 1.0
            y = -h / 2 + 1.0 + (i - len(pads) // 2) * 1.27
        _pad(fp, num, x, y, pad_w, pad_h, pcbnew.PAD_SHAPE_RECT, attr, drill)
    fab(fp, -w / 2, -h / 2, w, h)
    save(fp, name)


def make_testpoint():
    fp = new_fp("TestPoint_Pad_D1.0mm")
    _pad(fp, 1, 0, 0, 1.0, 1.0, pcbnew.PAD_SHAPE_CIRCLE)
    fab(fp, -0.8, -0.8, 1.6, 1.6)
    save(fp, "TestPoint_Pad_D1.0mm")


def make_holes():
    for name, drill, pad in (("MountingHole_FE", 3.2, 6.5),):
        fp = new_fp(name)
        fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
        _pad(fp, 1, 0, 0, pad, pad, pcbnew.PAD_SHAPE_CIRCLE,
             pcbnew.PAD_ATTRIB_PTH, (drill, drill),
             [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask])
        fab(fp, -pad / 2, -pad / 2, pad, pad)
        save(fp, name)
    # module standoffs: mechanical only (no copper), the tapped hole is in the
    # enclosure; the PCB fixing screw is shown in the 3D/assembly model
    fp = new_fp("MountingHole_GND")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    c = pcbnew.PCB_SHAPE(fp)
    c.SetShape(pcbnew.SHAPE_T_CIRCLE)
    c.SetCenter(pcbnew.VECTOR2I(0, 0))
    c.SetEnd(pcbnew.VECTOR2I(MM(2.5), 0))
    c.SetLayer(pcbnew.F_Fab)
    c.SetWidth(MM(0.1))
    fp.Add(c)
    save(fp, "MountingHole_GND")


def make_common_mode():
    fp = new_fp("L_CommonMode_WE_CMB")
    for i, (x, y) in enumerate(((-5, -2.5), (5, -2.5), (-5, 2.5), (5, 2.5)), 1):
        _pad(fp, i, x, y, 2.0, 2.0)
    fab(fp, -8, -5, 16, 10)
    save(fp, "L_CommonMode_WE_CMB")


def make_dfn1006():
    fp = new_fp("DFN1006-2")
    _pad(fp, 1, -0.35, 0, 0.4, 0.6)
    _pad(fp, 2, 0.35, 0, 0.4, 0.6)
    fab(fp, -0.6, -0.35, 1.2, 0.7)
    save(fp, "DFN1006-2")


def make_vssop8():
    fp = new_fp("VSSOP-8_2.3x2.0mm_P0.5mm")
    for i in range(4):
        _pad(fp, i + 1, -0.8, -0.75 + i * 0.5, 0.45, 0.25)
        _pad(fp, i + 5, 0.8, -0.75 + i * 0.5, 0.45, 0.25)
    fab(fp, -1.15, -1.0, 2.3, 2.0)
    save(fp, "VSSOP-8_2.3x2.0mm_P0.5mm")


def make_pinhole_switch():
    fp = new_fp("SW_Pinhole")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    _pad(fp, 1, -1.0, 0, 1.4, 1.4, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_PTH, (0.8, 0.8),
         [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask])
    _pad(fp, 2, 1.0, 0, 1.4, 1.4, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_PTH, (0.8, 0.8),
         [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask])
    fab(fp, -2, -1.5, 4, 3)
    save(fp, "SW_Pinhole")


def make_relay():
    fp = new_fp("Relay_G6D")
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    # 8 x 10 mm slim SPST relay, 5 leads in a 2.54 mm grid
    for i, (x, y) in enumerate(((-2.54, -3.0), (2.54, -3.0), (-2.54, 3.0),
                                 (0.0, 3.0), (2.54, 3.0)), 1):
        _pad(fp, i, x, y, 1.8, 1.8, pcbnew.PAD_SHAPE_CIRCLE,
             pcbnew.PAD_ATTRIB_PTH, (1.0, 1.0),
             [pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask])
    fab(fp, -4, -5, 8, 10)
    save(fp, "Relay_G6D")


def make_modules():
    make_simple("nRF52840_Module", list(range(1, 8)), 18, 10, 0.9, 0.8)
    make_simple("M2_LTE_Module", list(range(1, 6)), 42, 30, 1.0, 0.8)
    make_simple("MEMS_Mic_LGA", list(range(1, 7)), 4, 3, 0.7, 0.8)
    make_simple("PoE_PD_Module", list(range(1, 6)), 20, 10, 1.2, 0.8,
                attr=pcbnew.PAD_ATTRIB_PTH, drill=(1.0, 1.0))
    fp = new_fp("CM5_Module_Mechanical")
    fab(fp, -27.5, -20, 55, 40)
    _pad(fp, "MP1", -24, -16.5, 2.7, 2.7, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_NPTH, (2.7, 2.7), [pcbnew.F_Cu])
    _pad(fp, "MP2", 24, -16.5, 2.7, 2.7, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_NPTH, (2.7, 2.7), [pcbnew.F_Cu])
    _pad(fp, "MP3", -24, 16.5, 2.7, 2.7, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_NPTH, (2.7, 2.7), [pcbnew.F_Cu])
    _pad(fp, "MP4", 24, 16.5, 2.7, 2.7, pcbnew.PAD_SHAPE_CIRCLE,
         pcbnew.PAD_ATTRIB_NPTH, (2.7, 2.7), [pcbnew.F_Cu])
    save(fp, "CM5_Module_Mechanical")


def main():
    make_df40()
    make_m2("M2_M_Key_Socket", 67, "M")
    make_m2("M2_B_Key_Socket", 75, "B")
    make_testpoint()
    make_holes()
    make_common_mode()
    make_dfn1006()
    make_vssop8()
    make_pinhole_switch()
    make_relay()
    make_modules()
    print("footprint library:", LIB)


if __name__ == "__main__":
    main()
