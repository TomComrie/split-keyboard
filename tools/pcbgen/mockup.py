"""Dimensioned mockup of the left half: every board, module and large part to scale, plus a side section.

Usage (repository root, KiCad's Python):
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/mockup.py

Reads the real board files (outlines, footprint positions) and layouts/features.json, writes
docs/mockup.svg, and prints any overlaps between parts that share the space under the main board.
"""
import json
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from place_main import ORIGIN, REPO, U  # noqa: E402

S = 3.0          # px per mm
M = 40           # margin px

# Proposed module positions (mm, left-half board coordinates) and depth band below the main PCB.
# z ranges are mm below the main PCB's underside (0) down to the case floor; parts whose plan
# outlines overlap AND whose z ranges overlap are reported as conflicts.
STACK = {
    "pcb":          1.6,    # main PCB thickness
    "plate_gap":    5.0,    # PCB top to plate top (MX standard)
    "keycap_top":   15.5,   # plate top to keycap top (DSA/XDA-height)
    "socket":       2.0,    # hot-swap socket below the PCB
    "battery":      8.0,
    "floor":        2.0,
    "header_mated": 6.5,    # 1.27 mm socket + header mated height (generic parts; check the exact pair)
    "microfit_ra":  9.5,    # Micro-Fit right-angle header height above its board (check the part)
    "fader_body":   20.0,   # PSM60 body below its mounting face (verify against the Bourns drawing)
}


def k2mm(x, y):
    return ORIGIN[0] + x * U, ORIGIN[1] + y * U


def board_outline(path):
    b = pcbnew.LoadBoard(path)
    ps = pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(ps, False)
    ol = ps.Outline(0)
    pts = [(pcbnew.ToMM(ol.CPoint(i).x), pcbnew.ToMM(ol.CPoint(i).y)) for i in range(ol.PointCount())]
    return b, pts


def module_size(name):
    b, pts = board_outline(os.path.join(REPO, "pcb", name, name + ".kicad_pcb"))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    parts = 0.0
    for fp in b.GetFootprints():
        bb = fp.GetBoundingBox(False)
        parts += pcbnew.ToMM(bb.GetWidth()) * pcbnew.ToMM(bb.GetHeight())
    return max(xs) - min(xs), max(ys) - min(ys), parts


def rects_overlap(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def main():
    board, outline = board_outline(os.path.join(REPO, "pcb", "main-left", "main-left.kicad_pcb"))
    with open(os.path.join(REPO, "layouts", "features.json"), encoding="utf-8") as f:
        feat = json.load(f)

    def frect(item):
        x, y = k2mm(item["x"], item["y"])
        return (x, y, item["w"] * U, item["h"] * U)

    faders = [frect(f) for f in feat["features"] if f["type"] == "fader"]
    toggles = frect(next(f for f in feat["features"] if f["type"] == "toggles"))
    screen = frect(next(f for f in feat["features"] if f["type"] == "screen"))
    battery = frect(next(c for c in feat["components"] if c["id"] == "battery"))
    fp_pos = {fp.GetReference(): fp for fp in board.GetFootprints()}

    def fp_rect(ref):
        bb = fp_pos[ref].GetBoundingBox(False)
        return (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))

    sizes = {n: module_size(n) for n in ("power", "core", "fader", "audio", "display", "toggles")}

    # Proposed module placements: anchored on the main-board connector each one plugs into.
    jp, jca, jcb = fp_rect("J_PWR"), fp_rect("J_CORE_A"), fp_rect("J_CORE_B")
    pw, ph, _ = sizes["power"]
    cw, ch, _ = sizes["core"]
    aw, ah, _ = sizes["audio"]
    dw, dh, _ = sizes["display"]
    fband = (min(r[0] for r in faders), min(r[1] for r in faders),
             max(r[0] + r[2] for r in faders) - min(r[0] for r in faders),
             max(r[1] + r[3] for r in faders) - min(r[1] for r in faders))
    modules = {
        # name: (rect, z_top, z_bottom, note)
        "Power/USB module": ((jp[0] + jp[2] / 2 - pw / 2, jp[1] - 4, pw, ph),
                             STACK["socket"], STACK["socket"] + STACK["header_mated"] + 1.6 + 3,
                             "hangs below J_PWR"),
        "Core module": ((jca[0] + jca[2] / 2 - cw / 2, jca[1] - 4, cw, ch),
                        0, STACK["header_mated"] + 1.6 + 2, "hangs below J_CORE_A/B"),
        "Display adapter": ((screen[0] + screen[2] / 2 - dw / 2, screen[1] + screen[3] / 2 - dh / 2, dw, dh),
                            0, 1.6 + STACK["microfit_ra"], "under the screen"),
        "Audio module": ((k2mm(0.05, 0.5)[0], k2mm(0.05, 0.5)[1], aw, ah),
                         0, 1.6 + STACK["microfit_ra"], "under the outer columns, jacks on the outer wall"),
        "Fader module": (fband, -STACK["fader_body"], 1.6, "carrier under the fader band (faders above it)"),
        "Battery": (battery, STACK["socket"] + 1, STACK["socket"] + 1 + STACK["battery"], "under the alpha keys"),
    }

    # ---- conflict check (plan overlap + depth overlap) ----
    conflicts = []
    names = list(modules)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ra, za0, za1, _ = modules[a]
            rb, zb0, zb1, _ = modules[b]
            if rects_overlap(ra, rb) and za0 < zb1 and zb0 < za1:
                conflicts.append((a, b))

    # ---- case outline: main board + fader band + toggles, 3 mm wall ----
    pts = list(outline)
    for r in faders + [toggles]:
        pts += [(r[0], r[1]), (r[0] + r[2], r[1]), (r[0], r[1] + r[3]), (r[0] + r[2], r[1] + r[3])]
    minx, maxx = min(p[0] for p in pts) - 3, max(p[0] for p in pts) + 3
    miny, maxy = min(p[1] for p in pts) - 3, max(p[1] for p in pts) + 3

    W = (maxx - minx) * S + 2 * M + 360
    H = (maxy - miny) * S + 2 * M + 330
    X = lambda x: M + (x - minx) * S
    Y = lambda y: M + 30 + (y - miny) * S
    out = []
    a = out.append
    a(f"<svg xmlns='http://www.w3.org/2000/svg' width='{W:.0f}' height='{H:.0f}' viewBox='0 0 {W:.0f} {H:.0f}' "
      "font-family='Segoe UI, Helvetica, Arial, sans-serif' font-size='11'>")
    a("<rect width='100%' height='100%' fill='#ffffff'/>")
    a(f"<text x='{M}' y='{M}' font-size='18' font-weight='700' fill='#1d232a'>Left half: plan view (to scale, mm)</text>")

    def poly(points, **kw):
        attrs = " ".join(f"{k.replace('_', '-')}='{v}'" for k, v in kw.items())
        a("<polygon points='" + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in points) + f"' {attrs}/>")

    def rect(r, label=None, **kw):
        attrs = " ".join(f"{k.replace('_', '-')}='{v}'" for k, v in kw.items())
        a(f"<rect x='{X(r[0]):.1f}' y='{Y(r[1]):.1f}' width='{r[2] * S:.1f}' height='{r[3] * S:.1f}' {attrs}/>")
        if label:
            a(f"<text x='{X(r[0]) + 4:.1f}' y='{Y(r[1]) + 13:.1f}' fill='#1d232a'>{label}</text>")

    # case wall
    a(f"<rect x='{X(minx):.1f}' y='{Y(miny):.1f}' width='{(maxx - minx) * S:.1f}' height='{(maxy - miny) * S:.1f}' "
      "rx='12' fill='#eef1f4' stroke='#8a96a3' stroke-width='1.5' stroke-dasharray='6 4'/>")
    poly(outline, fill="#cfe8d4", stroke="#2f7d4a", stroke_width="1.2")
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("SW") and ref[2:].isdigit():
            p, ang = fp.GetPosition(), math.radians(fp.GetOrientationDegrees())
            cx, cy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            sq = [(-7, -7), (7, -7), (7, 7), (-7, 7)]
            poly([(cx + x * math.cos(ang) + y * math.sin(ang), cy - x * math.sin(ang) + y * math.cos(ang)) for x, y in sq],
                 fill="#ffffff", stroke="#9aa6b2", stroke_width="0.8")
    for r in faders:
        rect(r, None, fill="#2b3138", fill_opacity="0.85")
    rect(fband, "Faders (2 x PSM60)", fill="none", stroke="#2b3138")
    rect(toggles, None, fill="#d33b3b", fill_opacity="0.5")
    rect(screen, "Screen 43x61", fill="#0f1720", fill_opacity="0.75")
    rect(battery, "Battery 100x60x8", fill="#f6d7a7", fill_opacity="0.7", stroke="#b07a2a")

    colours = {"Power/USB module": "#3d8fe8", "Core module": "#8a5cd6", "Display adapter": "#1d9e75",
               "Audio module": "#e8a33d", "Fader module": "#d4537e"}
    for name, (r, z0, z1, note) in modules.items():
        if name == "Battery":
            continue
        col = colours[name]
        rect(r, None, fill=col, fill_opacity="0.18", stroke=col, stroke_width="2")
        a(f"<text x='{X(r[0]) + 4:.1f}' y='{Y(r[1] + r[3]) - 6:.1f}' fill='{col}' font-weight='700'>"
          f"{name} {r[2]:.0f}x{r[3]:.0f}</text>")
    for ref in ("J_PWR", "J_CORE_A", "J_CORE_B", "J_FADER", "J_DISP", "J_AUDIO", "J_TOGGLE"):
        if ref in fp_pos:
            rect(fp_rect(ref), None, fill="#1d232a", fill_opacity="0.8")
            r = fp_rect(ref)
            a(f"<text x='{X(r[0] + r[2]) + 3:.1f}' y='{Y(r[1] + r[3] / 2) + 4:.1f}' font-size='10' fill='#1d232a'>{ref}</text>")

    # overall dimensions
    dy = Y(maxy) + 22
    a(f"<line x1='{X(minx)}' y1='{dy}' x2='{X(maxx)}' y2='{dy}' stroke='#1d232a' marker-start='url(#a)' marker-end='url(#a)'/>")
    a(f"<text x='{(X(minx) + X(maxx)) / 2:.0f}' y='{dy + 15}' text-anchor='middle' font-weight='700'>{maxx - minx:.0f} mm</text>")
    dx = X(maxx) + 20
    a(f"<line x1='{dx}' y1='{Y(miny)}' x2='{dx}' y2='{Y(maxy)}' stroke='#1d232a'/>")
    a(f"<text x='{dx + 6}' y='{(Y(miny) + Y(maxy)) / 2:.0f}' font-weight='700'>{maxy - miny:.0f} mm</text>")

    # notes panel
    nx, ny = X(maxx) + 80, Y(miny)
    a(f"<text x='{nx}' y='{ny}' font-size='14' font-weight='700'>Modules (first-pass packed / parts area)</text>")
    for i, (n, (w, h, area)) in enumerate(sizes.items()):
        a(f"<text x='{nx}' y='{ny + 20 + i * 16}'>{n}: {w:.0f} x {h:.0f} mm packed; parts {area:.0f} mm²</text>")
    cy0 = ny + 20 + len(sizes) * 16 + 20
    a(f"<text x='{nx}' y='{cy0}' font-size='14' font-weight='700' fill='{'#a32d2d' if conflicts else '#2f7d4a'}'>"
      f"{'Conflicts (plan and depth overlap)' if conflicts else 'No conflicts'}</text>")
    for i, (p, q) in enumerate(conflicts):
        a(f"<text x='{nx}' y='{cy0 + 18 + i * 16}' fill='#a32d2d'>{p} vs {q}</text>")

    # side section
    sy = Y(maxy) + 70
    a(f"<text x='{M}' y='{sy}' font-size='18' font-weight='700' fill='#1d232a'>Side section (heights, mm)</text>")
    base = sy + 210
    layers_front = [("Case floor", STACK["floor"], "#b9c0c8"), ("Battery", STACK["battery"], "#f6d7a7"),
                    ("Clearance", 1.0, "#ffffff"), ("Hot-swap socket", STACK["socket"], "#9aa6b2"),
                    ("Main PCB", STACK["pcb"], "#2f7d4a"), ("PCB to plate", STACK["plate_gap"], "#ffffff"),
                    ("Switch + keycap", STACK["keycap_top"], "#e8eaed")]
    layers_back = [("Case floor", STACK["floor"], "#b9c0c8"), ("Fader carrier PCB", 1.6, "#d4537e"),
                   ("Fader body", STACK["fader_body"], "#2b3138"), ("Top panel", 2.0, "#b9c0c8"),
                   ("Fader knob", 9.0, "#e8eaed")]

    def column(x0, layers, title):
        y = base
        a(f"<text x='{x0}' y='{base + 18}' font-weight='700'>{title}</text>")
        total = 0
        for name, h, col in layers:
            y -= h * S
            total += h
            a(f"<rect x='{x0}' y='{y:.1f}' width='120' height='{h * S:.1f}' fill='{col}' stroke='#5f5e5a' stroke-width='0.6'/>")
            a(f"<text x='{x0 + 128}' y='{y + h * S / 2 + 4:.1f}'>{name} {h:g}</text>")
        a(f"<text x='{x0}' y='{y - 8:.1f}' font-weight='700'>Total {total:.1f} mm</text>")
        return total

    front = column(M, layers_front, "Front (through the keys)")
    back = column(M + 330, layers_back, "Back (through the faders)")
    a(f"<text x='{M + 660}' y='{base - 150}' font-size='13'>Module stack below the main PCB:</text>")
    a(f"<text x='{M + 660}' y='{base - 132}'>1.27 mm header + socket mated: ~{STACK['header_mated']:g} mm</text>")
    a(f"<text x='{M + 660}' y='{base - 116}'>Micro-Fit right-angle header: ~{STACK['microfit_ra']:g} mm tall</text>")
    a(f"<text x='{M + 660}' y='{base - 100}'>Space under main PCB at the front: {STACK['battery'] + 1 + STACK['socket']:g} mm</text>")
    a(f"<text x='{M + 660}' y='{base - 84}'>Stacked back-to-back: ~{2 * max(front, back):.0f} mm</text>")
    a("<defs><marker id='a' viewBox='0 0 10 10' refX='5' refY='5' markerWidth='6' markerHeight='6' orient='auto-start-reverse'>"
      "<path d='M0 0L10 5L0 10z' fill='#1d232a'/></marker></defs>")
    a("</svg>")

    path = os.path.join(REPO, "docs", "mockup.svg")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("wrote", os.path.relpath(path, REPO), f"(case {maxx - minx:.0f} x {maxy - miny:.0f} mm)")
    for n, (w, h, area) in sizes.items():
        print(f"  {n:8s} packed {w:5.1f} x {h:5.1f} mm, parts area {area:6.0f} mm2")
    print("conflicts:" if conflicts else "no conflicts", "; ".join(f"{p} vs {q}" for p, q in conflicts))


if __name__ == "__main__":
    main()
