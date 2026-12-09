"""Minimal, dependency-free 2D drawing back end used by drawings.py.

Everything is drawn from real geometry projected out of the FreeCAD model with
TechDraw's hidden-line removal (``TechDraw.projectEx``).  The same primitive
list is emitted twice: as SVG (for the build house / web) and as a small
hand-written PDF (no external converter exists in this image - ``pdftoppm`` can
only rasterise, ``rsvg-convert``/``cairosvg``/``inkscape`` are absent).

Units are millimetres everywhere; the PDF writer puts a 1 mm -> 1/72.27*2.8346
scale on the content stream, so text sizes and line widths are mm too.
"""

from __future__ import annotations

import math
import os

TEXT_REPLACE = {
    "\u2300": "D", "\u2265": ">=", "\u2264": "<=", "\u2248": "~", "\u00b1": "+/-",
    "\u2013": "-", "\u2014": "-", "\u00d7": "x", "\u2192": "->", "\u00b0": "deg",
    "\u00b5": "u", "\u03c6": "D",
}


def _latin1(text):
    for k, v in TEXT_REPLACE.items():
        text = text.replace(k, v)
    return text.encode("latin-1", "replace").decode("latin-1")


def _esc_pdf(text):
    text = _latin1(text)
    return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")


def _esc_xml(text):
    return (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


class PdfWriter:
    """Tiny multi-page PDF writer (vector only, base-14 Helvetica)."""

    def __init__(self):
        self.pages = []

    def add_page(self, width_mm, height_mm, content):
        self.pages.append((width_mm, height_mm, content))

    def save(self, path):
        S = 2.834645669  # mm -> pt
        objs = []
        n_pages = len(self.pages)
        # object numbering: 1 catalog, 2 pages, 3 font, then per page: page, content
        page_ids = [4 + 2 * i for i in range(n_pages)]
        objs.append("<< /Type /Catalog /Pages 2 0 R >>")
        objs.append("<< /Type /Pages /Kids [%s] /Count %d >>"
                    % (" ".join("%d 0 R" % p for p in page_ids), n_pages))
        objs.append("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica "
                    "/Encoding /WinAnsiEncoding >>")
        for i, (w, h, content) in enumerate(self.pages):
            data = ("q %.7f 0 0 %.7f 0 0 cm\n" % (S, S)) + content + "\nQ\n"
            objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.4f %.4f] "
                        "/Resources << /Font << /F1 3 0 R >> /ProcSet [/PDF] >> "
                        "/Contents %d 0 R >>" % (w * S, h * S, page_ids[i] + 1))
            objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(data), data))

        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = []
        for i, body in enumerate(objs, start=1):
            offsets.append(len(out))
            out += ("%d 0 obj\n%s\nendobj\n" % (i, body)).encode("latin-1")
        xref = len(out)
        out += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)).encode("latin-1")
        for off in offsets:
            out += ("%010d 00000 n \n" % off).encode("latin-1")
        out += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
                % (len(objs) + 1, xref)).encode("latin-1")
        with open(path, "wb") as fh:
            fh.write(bytes(out))


class Sheet:
    """One drawing sheet; every primitive goes to both the SVG and the PDF."""

    def __init__(self, width=420.0, height=297.0, title="", part_no="", material="",
                 finish="", scale="1:1", rev="rev-A", sheet="1 / 1", notes=(),
                 tolerance="ISO 2768-mK"):
        self.w, self.h = width, height
        self.title = title
        self.part_no = part_no
        self.material = material
        self.finish = finish
        self.scale = scale
        self.rev = rev
        self.sheet = sheet
        self.notes = list(notes)
        self.tolerance = tolerance
        self.ops = []          # (kind, payload) in sheet mm coordinates, y up
        self.frame()

    # -- primitives -------------------------------------------------------
    def line(self, x1, y1, x2, y2, w=0.25, dash=None, colour=None):
        self.ops.append(("line", (x1, y1, x2, y2, w, dash, colour)))

    def polyline(self, pts, w=0.25, close=False, dash=None, fill=None):
        self.ops.append(("poly", (list(pts), w, close, dash, fill)))

    def circle(self, x, y, r, w=0.25, fill=None):
        self.ops.append(("circle", (x, y, r, w, fill)))

    def rect(self, x0, y0, x1, y1, w=0.25, fill=None):
        self.polyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w=w, close=True, fill=fill)

    def text(self, x, y, s, size=3.0, align="left", bold=False, rotation=0):
        self.ops.append(("text", (x, y, s, size, align, bold, rotation)))

    def arrow(self, x, y, angle, size=1.6):
        a = math.radians(angle)
        p1 = (x + size * math.cos(a + 0.20), y + size * math.sin(a + 0.20))
        p2 = (x + size * math.cos(a - 0.20), y + size * math.sin(a - 0.20))
        self.polyline([(x, y), p1, p2], close=True, w=0.2, fill="k")

    # -- dimension helpers (page coordinates) -----------------------------
    def dim_h(self, x1, x2, y, text, size=2.8, tick=1.2):
        self.line(x1, y, x2, y, w=0.2)
        self.line(x1, y - tick, x1, y + tick, w=0.2)
        self.line(x2, y - tick, x2, y + tick, w=0.2)
        self.arrow(x1, y, 0.0)
        self.arrow(x2, y, 180.0)
        self.text((x1 + x2) / 2, y + 0.9, text, size=size, align="center")

    def dim_v(self, y1, y2, x, text, size=2.8, tick=1.2):
        self.line(x, y1, x, y2, w=0.2)
        self.line(x - tick, y1, x + tick, y1, w=0.2)
        self.line(x - tick, y2, x + tick, y2, w=0.2)
        self.arrow(x, y1, 90.0)
        self.arrow(x, y2, 270.0)
        self.text(x - 0.9, (y1 + y2) / 2, text, size=size, align="center", rotation=90)

    def leader(self, x1, y1, x2, y2, text, size=2.8, align="left"):
        self.line(x1, y1, x2, y2, w=0.2)
        ang = math.degrees(math.atan2(y1 - y2, x1 - x2))
        self.arrow(x1, y1, ang + 180.0)
        self.text(x2 + (0.8 if align == "left" else -0.8), y2 + 0.7, text, size=size, align=align)

    def table(self, x, y, rows, widths, size=2.6, row_h=4.2, header=False):
        """rows: list of lists of strings; y is the top of the table."""
        for i, row in enumerate(rows):
            yy = y - (i + 1) * row_h
            if header and i == 0:
                self.rect(x, yy, x + sum(widths), yy + row_h, w=0.2, fill="grey")
            cx = x
            for j, cell in enumerate(row):
                self.text(cx + 1.0, yy + 0.9, str(cell), size=size)
                cx += widths[j]
            self.line(x, yy, x + sum(widths), yy, w=0.15)
        self.rect(x, y - len(rows) * row_h, x + sum(widths), y, w=0.25)

    # -- frame and title block -------------------------------------------
    def frame(self):
        m = 8.0
        self.rect(m, m, self.w - m, self.h - m, w=0.5)
        # title block bottom right
        bw, bh = 150.0, 42.0
        x0, y0 = self.w - m - bw, m
        self.rect(x0, y0, x0 + bw, y0 + bh, w=0.4)
        self.line(x0, y0 + bh - 9, x0 + bw, y0 + bh - 9, w=0.25)
        self.line(x0, y0 + 22, x0 + bw, y0 + 22, w=0.25)
        self.line(x0 + 100, y0, x0 + 100, y0 + bh - 9, w=0.25)
        self.text(x0 + 2, y0 + bh - 6, "Acadia rev-A / %s" % self.title, size=3.4)
        self.text(x0 + 2, y0 + 17, "Part no.  %s" % self.part_no, size=2.8)
        self.text(x0 + 2, y0 + 12, "Material  %s" % self.material, size=2.6)
        self.text(x0 + 2, y0 + 7, "Finish    %s" % self.finish, size=2.6)
        self.text(x0 + 2, y0 + 2, "Tolerance %s   edge break 0.4 mm" % self.tolerance, size=2.6)
        self.text(x0 + 102, y0 + 17, "Scale %s" % self.scale, size=2.6)
        self.text(x0 + 102, y0 + 12, "Rev %s" % self.rev, size=2.6)
        self.text(x0 + 102, y0 + 7, "Sheet %s" % self.sheet, size=2.6)
        self.text(x0 + 102, y0 + 2, "Drawn  ME agent (script)", size=2.4)
        if self.notes:
            top = self.h - m - 16.0
            self.text(m + 2, top + 4.6, "NOTES", size=2.8, bold=True)
            for i, n in enumerate(self.notes):
                self.text(m + 2, top - i * 4.2, "%d. %s" % (i + 1, n), size=2.4)

    # -- view -------------------------------------------------------------
    def add_view(self, name, visible, hidden, x, y, max_w, max_h, label="",
                 scale=None, dims=None):
        """Place a projected view.  visible/hidden: list of 3D polylines (u,v,w).

        Returns the mapping used (page = origin + (u - u0) * s).
        """
        pts = [p for pl in visible for p in pl]
        if not pts:
            return None
        u0 = min(p[0] for p in pts)
        u1 = max(p[0] for p in pts)
        v0 = min(p[1] for p in pts)
        v1 = max(p[1] for p in pts)
        w, h = max(u1 - u0, 1e-6), max(v1 - v0, 1e-6)
        s = min(max_w / w, max_h / h) if scale is None else scale
        ox = x + (max_w - w * s) / 2 - u0 * s
        oy = y + (max_h - h * s) / 2 - v0 * s
        for pl in visible:
            self.polyline([(ox + p[0] * s, oy + p[1] * s) for p in pl], w=0.35 if not hidden else 0.3)
        for pl in hidden:
            self.polyline([(ox + p[0] * s, oy + p[1] * s) for p in pl], w=0.15, dash=[1.2, 0.8])
        if label:
            self.text(x + max_w / 2, y + max_h + 3.0, label, size=3.0, align="center")
        return {"s": s, "ox": ox, "oy": oy, "u0": u0, "v0": v0, "w": w, "h": h,
                "x": x, "y": y, "mw": max_w, "mh": max_h}

    # -- output -----------------------------------------------------------
    def save_svg(self, path):
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" '
               'viewBox="0 0 %g %g">' % (self.w, self.h, self.w, self.h),
               '<g stroke-linecap="round" stroke-linejoin="round" fill="none" '
               'stroke="black" font-family="Helvetica, Arial, sans-serif">']
        def Y(y):
            return self.h - y
        for kind, pl in self.ops:
            if kind == "line":
                x1, y1, x2, y2, w, dash, colour = pl
                d = ' stroke-dasharray="%s"' % ",".join("%g" % v for v in dash) if dash else ""
                c = ' stroke="%s"' % colour if colour else ""
                out.append('<line x1="%.3f" y1="%.3f" x2="%.3f" y2="%.3f" stroke-width="%g"%s%s/>'
                           % (x1, Y(y1), x2, Y(y2), w, d, c))
            elif kind == "poly":
                pts, w, close, dash, fill = pl
                p = " ".join("%.3f,%.3f" % (x, Y(y)) for x, y in pts)
                tag = "polygon" if close else "polyline"
                d = ' stroke-dasharray="%s"' % ",".join("%g" % v for v in dash) if dash else ""
                f = ' fill="%s"' % ("black" if fill == "k" else "#d8d8d8" if fill == "grey" else fill) \
                    if fill else ' fill="none"'
                out.append('<%s points="%s" stroke-width="%g"%s%s stroke="black"/>'
                           % (tag, p, w, d, f))
            elif kind == "circle":
                x, y, r, w, fill = pl
                f = ' fill="%s"' % fill if fill else ' fill="none"'
                out.append('<circle cx="%.3f" cy="%.3f" r="%.3f" stroke-width="%g"%s stroke="black"/>'
                           % (x, Y(y), r, w, f))
            elif kind == "text":
                x, y, s, size, align, bold, rot = pl
                anchor = {"left": "start", "center": "middle", "right": "end"}[align]
                tr = ' transform="rotate(%g %.3f %.3f)"' % (-rot, x, Y(y)) if rot else ""
                out.append('<text x="%.3f" y="%.3f" font-size="%g" text-anchor="%s"%s%s '
                           'fill="black" stroke="none">%s</text>'
                           % (x, Y(y), size, anchor, ' font-weight="bold"' if bold else "",
                              tr, _esc_xml(s)))
        out.append("</g></svg>")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out))

    def save_pdf(self, writer=None):
        content = []
        for kind, pl in self.ops:
            if kind == "line":
                x1, y1, x2, y2, w, dash, colour = pl
                if dash:
                    content.append("[%s] 0 d" % " ".join("%g" % v for v in dash))
                content.append("%.3f w %.3f %.3f m %.3f %.3f l S"
                               % (w, x1, y1, x2, y2))
                if dash:
                    content.append("[] 0 d")
            elif kind == "poly":
                pts, w, close, dash, fill = pl
                if fill:
                    if fill == "k":
                        content.append("0 0 0 rg")
                    elif fill == "grey":
                        content.append("0.85 0.85 0.85 rg")
                    else:
                        content.append("0.9 0.9 0.9 rg")
                content.append("%.3f w" % w)
                if dash:
                    content.append("[%s] 0 d" % " ".join("%g" % v for v in dash))
                content.append("%.3f %.3f m" % pts[0])
                for pt in pts[1:]:
                    content.append("%.3f %.3f l" % pt)
                content.append("h" if close else "")
                content.append("B" if fill and close else "S")
                if dash:
                    content.append("[] 0 d")
                if fill:
                    content.append("0 0 0 rg")
            elif kind == "circle":
                x, y, r, w, fill = pl
                k = 0.5523 * r
                content.append("%.3f w" % w)
                content.append("%.3f %.3f m" % (x + r, y))
                content.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                               % (x + r, y + k, x + k, y + r, x, y + r))
                content.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                               % (x - k, y + r, x - r, y + k, x - r, y))
                content.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                               % (x - r, y - k, x - k, y - r, x, y - r))
                content.append("%.3f %.3f %.3f %.3f %.3f %.3f c"
                               % (x + k, y - r, x + r, y - k, x + r, y))
                content.append("h S")
            elif kind == "text":
                x, y, s, size, align, bold, rot = pl
                txt = _esc_pdf(s)
                if rot == 90:
                    content.append("BT /F1 %.3f Tf 0 1 -1 0 %.3f %.3f Tm (%s) Tj ET"
                                   % (size, x, y, txt))
                else:
                    adj = 0.0
                    if align == "center":
                        adj = -len(_latin1(s)) * size * 0.28
                    elif align == "right":
                        adj = -len(_latin1(s)) * size * 0.56
                    content.append("BT /F1 %.3f Tf %.3f %.3f Td (%s) Tj ET"
                                   % (size, x + adj, y, txt))
        w = PdfWriter()
        w.add_page(self.w, self.h, "\n".join(content))
        return w
