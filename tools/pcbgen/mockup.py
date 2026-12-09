"""Dimensioned mockup of one half: the board, keys, faders, screen, battery and every underside part, plus a side section.

Usage (repository root, KiCad's Python):
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/mockup.py [left|right]

Reads the real board file and layouts/features.json, writes docs/mockup-<side>.svg, and reports
underside parts that sit over the battery (the space there is only the socket height).
"""
import json
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from place_main import MIRROR_X, ORIGIN, REPO, U  # noqa: E402

S = 3.0          # px per mm
M = 40           # margin px
STACK = {
    "floor": 2.0, "brace": 3.0, "battery": 8.0, "clear": 1.0,   # brace: rib depth under the battery (features.json)
    "socket": 2.0, "pcb": 1.6,
    "plate_gap": 5.0, "keycap": 15.5,            # front, through the keys
    # back, through a fader (Bourns PSM60 datasheet): the motor hangs 11.2 mm below the 23.8 mm body, through the
    # PCB cut-out; the frame screws under the top panel; the lever stands 8.2 mm above the frame (knob adds ~4 mm)
    "motor_below": 9.6, "fader_gap": 1.0, "fader_body": 23.8, "panel": 2.0, "knob": 10.2,
}


def main(side):
    path = os.path.join(REPO, "pcb", "main-" + side, "main-%s.kicad_pcb" % side)
    board = pcbnew.LoadBoard(path)
    ps = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(ps, False)
    ol = ps.Outline(0)
    outline = [(pcbnew.ToMM(ol.CPoint(i).x), pcbnew.ToMM(ol.CPoint(i).y)) for i in range(ol.PointCount())]
    with open(os.path.join(REPO, "layouts", "features.json"), encoding="utf-8") as f:
        feat = json.load(f)

    def frect(item):
        x, w = item["x"], item["w"]
        if side == "right":
            x = MIRROR_X - x - w
        return ORIGIN[0] + x * U, ORIGIN[1] + item["y"] * U, w * U, item["h"] * U

    faders = [frect(f) for f in feat["features"] if f["type"] == "fader"]
    screen = frect(next(f for f in feat["features"] if f["type"] == "screen"))
    toggles = frect(next(f for f in feat["features"] if f["type"] == "toggles")) if side == "left" else None
    battery = frect(next(c for c in feat["components"] if c["id"] == "battery"))

    under, front_parts, over_battery = [], [], []
    for fp in board.GetFootprints():
        bb = fp.GetBoundingBox(False)
        r = (pcbnew.ToMM(bb.GetX()), pcbnew.ToMM(bb.GetY()), pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight()))
        ref = fp.GetReference()
        if fp.IsFlipped():
            under.append((ref, r))
            is_key_part = ref[:3] in ("LED",) or (ref[0] in "DC" and ref[1:].isdigit() and int(ref[1:]) < 100)
            if not is_key_part and r[0] < battery[0] + battery[2] and battery[0] < r[0] + r[2] \
                    and r[1] < battery[1] + battery[3] and battery[1] < r[1] + r[3]:
                over_battery.append(ref)
        else:
            front_parts.append((ref, r, fp))

    xs = [p[0] for p in outline] + [r[0] for r in faders] + [r[0] + r[2] for r in faders]
    ys = [p[1] for p in outline] + [r[1] for r in faders] + [r[1] + r[3] for r in faders]
    minx, maxx, miny, maxy = min(xs) - 3, max(xs) + 3, min(ys) - 3, max(ys) + 3
    W, H = (maxx - minx) * S + 2 * M + 380, (maxy - miny) * S + 2 * M + 340
    X = lambda x: M + (x - minx) * S          # noqa: E731
    Y = lambda y: M + 30 + (y - miny) * S     # noqa: E731
    out = []
    a = out.append
    a(f"<svg xmlns='http://www.w3.org/2000/svg' width='{W:.0f}' height='{H:.0f}' viewBox='0 0 {W:.0f} {H:.0f}' "
      "font-family='Segoe UI, Helvetica, Arial, sans-serif' font-size='11'>")
    a("<rect width='100%' height='100%' fill='#ffffff'/>")
    a(f"<text x='{M}' y='{M}' font-size='18' font-weight='700' fill='#1d232a'>{side.title()} half, single board: plan view (to scale, mm)</text>")

    def rect(r, **kw):
        attrs = " ".join(f"{k.replace('_', '-')}='{v}'" for k, v in kw.items())
        a(f"<rect x='{X(r[0]):.1f}' y='{Y(r[1]):.1f}' width='{r[2] * S:.1f}' height='{r[3] * S:.1f}' {attrs}/>")

    def label(x, y, text, **kw):
        attrs = " ".join(f"{k.replace('_', '-')}='{v}'" for k, v in kw.items())
        a(f"<text x='{X(x):.1f}' y='{Y(y):.1f}' {attrs}>{text}</text>")

    a(f"<rect x='{X(minx):.1f}' y='{Y(miny):.1f}' width='{(maxx - minx) * S:.1f}' height='{(maxy - miny) * S:.1f}' "
      "rx='12' fill='#eef1f4' stroke='#8a96a3' stroke-width='1.5' stroke-dasharray='6 4'/>")
    a("<polygon points='" + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in outline) +
      "' fill='#cfe8d4' stroke='#2f7d4a' stroke-width='1.2'/>")
    rect(battery, fill="#f6d7a7", fill_opacity="0.55", stroke="#b07a2a", stroke_dasharray="5 3")
    label(battery[0] + 2, battery[1] + battery[3] - 3, "Battery 100x60x8 (underneath)", fill="#8a5a17")
    for ref, r in under:
        key_part = ref.startswith("LED") or (ref[0] in "DC" and ref[1:].isdigit() and int(ref[1:]) < 100)
        rect(r, fill="#d4537e" if not key_part else "#c7cdd4", fill_opacity="0.55" if not key_part else "0.4")
    for ref, r, fp in front_parts:
        if ref.startswith("SW") and ref[2:].isdigit() and int(ref[2:]) < 100:
            p, ang = fp.GetPosition(), math.radians(fp.GetOrientationDegrees())
            cx, cy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
            pts = [(cx + x * math.cos(ang) + y * math.sin(ang), cy - x * math.sin(ang) + y * math.cos(ang))
                   for x, y in ((-7, -7), (7, -7), (7, 7), (-7, 7))]
            a("<polygon points='" + " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts) +
              "' fill='#ffffff' fill-opacity='0.85' stroke='#9aa6b2' stroke-width='0.8'/>")
        elif ref in ("J201", "J203", "SW201", "J502", "J503", "SW_ENC"):
            rect(r, fill="#1d232a", fill_opacity="0.85")
            label(r[0] + r[2] + 1, r[1] + r[3] / 2 + 1.5,
                  {"J201": "USB-C host", "J203": "USB-C passthrough", "SW201": "Power", "J502": "3.5 mm",
                   "J503": "Mini-XLR", "SW_ENC": "Encoder"}[ref], font_size="10", fill="#1d232a")
    brace = next(f for f in feat["features"] if f["type"] == "brace")
    for x0, y0, x1, y1 in brace["arms"]:
        if side == "right":
            x0, x1 = MIRROR_X - x0, MIRROR_X - x1
        a(f"<line x1='{X(ORIGIN[0] + x0 * U):.1f}' y1='{Y(ORIGIN[1] + y0 * U):.1f}' x2='{X(ORIGIN[0] + x1 * U):.1f}' "
          f"y2='{Y(ORIGIN[1] + y1 * U):.1f}' stroke='#5b6cb3' stroke-opacity='0.35' stroke-width='{brace['width'] * S:.1f}' "
          "stroke-linecap='round'/>")
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("H") and fp.GetReference()[1:].isdigit():
            p = fp.GetPosition()
            a(f"<circle cx='{X(pcbnew.ToMM(p.x)):.1f}' cy='{Y(pcbnew.ToMM(p.y)):.1f}' r='{2.2 * S:.1f}' fill='#ffffff' "
              "stroke='#1d232a' stroke-width='1.2'/>")
    for r in faders:
        rect(r, fill="#2b3138", fill_opacity="0.8")
    label(faders[0][0] + 2, faders[0][1] + 5, "Faders 2 x PSM60 (under the top panel, cabled; PCB cut-out at the motor end)", fill="#ffffff")
    rect(screen, fill="#0f1720", fill_opacity="0.7")
    label(screen[0] + 2, screen[1] + 6, "Screen 43x61", fill="#7fd1ff")
    if toggles:
        rect(toggles, fill="#d33b3b", fill_opacity="0.45")
        label(toggles[0] + 1, toggles[1] + 6, "Toggles", fill="#7a1f1f")

    dy = Y(maxy) + 22
    a(f"<line x1='{X(minx)}' y1='{dy}' x2='{X(maxx)}' y2='{dy}' stroke='#1d232a'/>")
    a(f"<text x='{(X(minx) + X(maxx)) / 2:.0f}' y='{dy + 15}' text-anchor='middle' font-weight='700'>{maxx - minx:.0f} mm</text>")
    dx = X(maxx) + 20
    a(f"<line x1='{dx}' y1='{Y(miny)}' x2='{dx}' y2='{Y(maxy)}' stroke='#1d232a'/>")
    a(f"<text x='{dx + 6}' y='{(Y(miny) + Y(maxy)) / 2:.0f}' font-weight='700'>{maxy - miny:.0f} mm</text>")

    nx, ny = X(maxx) + 80, Y(miny)
    a(f"<text x='{nx}' y='{ny}' font-size='14' font-weight='700'>Key</text>")
    for i, (col, txt) in enumerate((("#cfe8d4", "Main PCB"), ("#ffffff", "Switches (top)"), ("#d4537e", "Underside parts"),
                                    ("#c7cdd4", "Key LEDs/diodes/caps (underside)"), ("#f6d7a7", "Battery (under the PCB)"),
                                    ("#1d232a", "Edge connectors, encoder (top)"),
                                    ("#aeb6d9", "Cross brace (case floor, under the battery)"),
                                    ("#ffffff", "Mounting holes / brace screw bosses (circles)"))):
        a(f"<rect x='{nx}' y='{ny + 12 + i * 18}' width='12' height='12' fill='{col}' stroke='#8a96a3'/>")
        a(f"<text x='{nx + 18}' y='{ny + 22 + i * 18}'>{txt}</text>")
    cy0 = ny + 176
    ok = not over_battery
    a(f"<text x='{nx}' y='{cy0}' font-size='14' font-weight='700' fill='{'#2f7d4a' if ok else '#a32d2d'}'>"
      f"{'Nothing over the battery' if ok else 'Underside parts over the battery'}</text>")
    for i, ref in enumerate(over_battery[:20]):
        a(f"<text x='{nx}' y='{cy0 + 18 + i * 15}' fill='#a32d2d'>{ref}</text>")
    a(f"<text x='{nx}' y='{cy0 + 40 + len(over_battery[:20]) * 15}'>Underside parts: {len(under)}; top parts: {len(front_parts)}</text>")

    sy = Y(maxy) + 70
    a(f"<text x='{M}' y='{sy}' font-size='18' font-weight='700' fill='#1d232a'>Side section (heights, mm)</text>")
    base = sy + 230

    def column(x0, layers, title):
        y, total = base, 0
        a(f"<text x='{x0}' y='{base + 18}' font-weight='700'>{title}</text>")
        for name, h, col in layers:
            y -= h * S
            total += h
            a(f"<rect x='{x0}' y='{y:.1f}' width='120' height='{h * S:.1f}' fill='{col}' stroke='#5f5e5a' stroke-width='0.6'/>")
            a(f"<text x='{x0 + 128}' y='{y + h * S / 2 + 4:.1f}'>{name} {h:g}</text>")
        a(f"<text x='{x0}' y='{y - 8:.1f}' font-weight='700'>Total {total:.1f} mm</text>")
        return total

    s = STACK
    front = column(M, [("Case floor", s["floor"], "#b9c0c8"), ("Cross brace", s["brace"], "#aeb6d9"),
                       ("Battery", s["battery"], "#f6d7a7"),
                       ("Clearance", s["clear"], "#ffffff"), ("Hot-swap socket", s["socket"], "#9aa6b2"),
                       ("PCB", s["pcb"], "#2f7d4a"), ("PCB to plate", s["plate_gap"], "#ffffff"),
                       ("Switch + keycap", s["keycap"], "#e8eaed")], "Front (through the keys)")
    back = column(M + 330, [("Case floor", s["floor"], "#b9c0c8"), ("Motor below the PCB", s["motor_below"], "#2b3138"),
                            ("PCB (cut-out at the motor)", s["pcb"], "#2f7d4a"), ("Gap", s["fader_gap"], "#ffffff"),
                            ("Fader body", s["fader_body"], "#2b3138"), ("Top panel", s["panel"], "#b9c0c8"),
                            ("Lever + knob above the panel", s["knob"], "#e8eaed")],
                  "Back (through the faders)")
    a(f"<text x='{M + 660}' y='{base - 120}' font-size='13'>Stacked back-to-back: ~{front + back:.0f}-{2 * max(front, back):.0f} mm</text>")
    a(f"<text x='{M + 660}' y='{base - 102}'>Front {front:.1f} mm, back {back:.1f} mm: the case is a gentle wedge</text>")
    a("</svg>")

    out_path = os.path.join(REPO, "docs", "mockup-%s.svg" % side)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("wrote %s: %.0f x %.0f mm; %d underside parts, %s" % (
        os.path.relpath(out_path, REPO), maxx - minx, maxy - miny, len(under),
        ("over the battery: " + ", ".join(over_battery)) if over_battery else "nothing over the battery"))


if __name__ == "__main__":
    for sd in (sys.argv[1:] or ["left", "right"]):
        main(sd)
