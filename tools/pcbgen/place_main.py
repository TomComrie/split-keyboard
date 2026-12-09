"""Create the main-board PCB with every key part placed from the KLE layout.

Usage (repository root, KiCad's Python):
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/place_main.py left
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/place_main.py right

Reads pcb/main-<side>/main-<side>.kicad_sch (via a kicad-cli netlist export),
layouts/layout-<side>.json and layouts/features.json, and writes
pcb/main-<side>/main-<side>.kicad_pcb.

Placed: switches (hot-swap sockets on the back), key diodes, reverse-mount LEDs
and their capacitors, the encoder, edge connectors, the board outline and
mounting holes (most on the case's cross-brace arms). Everything else goes on
the underside in zones per block, each IC followed by its own passives with a
2 mm gap for the iron; anything that doesn't fit is parked beside the board.
Footprints carry the schematic symbol paths, so "Update PCB from Schematic"
recognises them.
"""
import json
import math
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
KICAD = r"C:\Program Files\KiCad\10.0"
FP_ROOT = os.path.join(KICAD, "share", "kicad", "footprints")
PCM_ROOT = os.path.join(os.path.expanduser("~"), "Documents", "KiCad", "10.0", "3rdparty", "footprints")
U = 19.05                      # key unit, mm
ORIGIN = (40.0, 70.0)          # board position of KLE (0, 0), mm
MIRROR_X = 11.5                # features.json mirror axis, key units

# Offsets in the switch footprint's own frame (mm). In that frame the hot-swap
# socket sits north and the switch LED window south; the switch is turned 180
# degrees on the board so the LED ends up at the top of each key (north-facing).
LED_OFFSET = (0.0, 4.7)
DIODE_OFFSET = (-5.9, 3.6)     # stood vertically between the alignment-peg hole and the key edge
CAP_OFFSET = (4.6, 4.7)       # stood vertically, clear of the LED pads (which reach x = 3.4)


def mm(x, y):
    return pcbnew.VECTOR2I_MM(x, y)


def rotate(x, y, deg):
    """Rotate a local offset counter-clockwise on screen (KiCad convention, y down)."""
    t = math.radians(deg)
    return x * math.cos(t) + y * math.sin(t), -x * math.sin(t) + y * math.cos(t)


def footprint_lib_dir(lib):
    if lib == "keyboard":
        return os.path.join(REPO, "pcb", "lib", "keyboard.pretty")
    if lib.startswith("PCM_"):
        for d in os.listdir(PCM_ROOT):
            p = os.path.join(PCM_ROOT, d, lib[4:] + ".pretty")
            if os.path.isdir(p):
                return p
    return os.path.join(FP_ROOT, lib + ".pretty")


def kle_keys(path):
    """(row, col) -> (centre_x_mm, centre_y_mm, kicad_angle)."""
    out = {}
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    r = 0.0
    for row in data:
        if not isinstance(row, list):
            continue
        p, label = row[0], row[1]
        if "r" in p:
            r = float(p["r"])
        rx, ry = float(p.get("rx", 0)), float(p.get("ry", 0))
        x, y = rx + float(p.get("x", 0)), ry + float(p.get("y", 0))
        w, h = float(p.get("w", 1)), float(p.get("h", 1))
        cx, cy = x + w / 2, y + h / 2
        t = math.radians(r)  # KLE: clockwise on screen about (rx, ry)
        dx, dy = cx - rx, cy - ry
        cx, cy = rx + dx * math.cos(t) - dy * math.sin(t), ry + dx * math.sin(t) + dy * math.cos(t)
        rc = tuple(int(v) for v in label.split("\n")[3].split(","))
        out[rc] = (ORIGIN[0] + cx * U, ORIGIN[1] + cy * U, -r)
    return out


def hull(points):
    pts = sorted(set(points))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def poly(points):
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in points:
        chain.Append(pcbnew.VECTOR2I(int(x * 1e6), int(y * 1e6)))
    chain.SetClosed(True)
    ps = pcbnew.SHAPE_POLY_SET()
    ps.AddOutline(chain)
    return ps


def rect_pts(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def pads_box(fp):
    """Extent of a footprint's pads as (left, top, right, bottom) in internal units."""
    boxes = [pad.GetBoundingBox() for pad in fp.Pads()]
    return (min(b.GetLeft() for b in boxes), min(b.GetTop() for b in boxes),
            max(b.GetRight() for b in boxes), max(b.GetBottom() for b in boxes))


def main(side):
    proj = os.path.join(REPO, "pcb", "main-" + side)
    sch = os.path.join(proj, "main-%s.kicad_sch" % side)
    netxml = os.path.join(proj, "main-%s.net.xml" % side)
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "sch", "export", "netlist",
                    "--format", "kicadxml", "--output", netxml, sch], check=True, capture_output=True)
    root = ET.parse(netxml).getroot()
    os.remove(netxml)

    board = pcbnew.BOARD()
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(1.6))
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.2)  # see the .kicad_dru: 0.3 mm except LED cut-outs

    nets, pin_net = {}, {}
    for n in root.iter("net"):
        name = n.get("name")
        if name.startswith(("unconnected-(", "Net-(")):
            name = name.replace("/", "{slash}")   # KiCad escapes pin names inside generated net names
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        nets[name] = ni
        for node in n.iter("node"):
            pin_net[(node.get("ref"), node.get("pin"))] = ni

    comps = {}
    for c in root.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        comps[c.get("ref")] = dict(fp=(c.findtext("footprint") or "").strip(), value=c.findtext("value") or "",
                                   tstamp=(c.findtext("tstamps") or "").split()[0], fields=fields,
                                   no_bom=any(p.get("name") == "exclude_from_bom" for p in c.iter("property")))

    def make(ref):
        info = comps[ref]
        lib, name = info["fp"].split(":", 1)
        fp = pcbnew.FootprintLoad(footprint_lib_dir(lib), name)
        if fp is None:
            raise SystemExit("cannot load footprint %s for %s" % (info["fp"], ref))
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(info["value"])
        fp.SetExcludedFromBOM(info["no_bom"])   # follow the symbol, not the library footprint's default
        for k, v in info["fields"].items():
            if k not in ("Reference", "Value", "Footprint", "Datasheet", "Description") and not fp.HasField(k):
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH("/" + info["tstamp"]))
        for pad in fp.Pads():
            ni = pin_net.get((ref, pad.GetNumber()))
            if ni is not None:
                pad.SetNet(ni)
        return fp

    def put(fp, x, y, angle, back=False, centred=False):
        board.Add(fp)  # must be on the board before flipping (needs the layer stack)
        fp.SetPosition(mm(x, y))
        fp.SetOrientationDegrees(angle)
        if back:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            fp.SetOrientationDegrees(angle)
        if centred:
            # Many footprints are anchored at pin 1, not their middle: shift so the body centre lands on (x, y)
            c = fp.GetBoundingBox(False).GetCenter()
            fp.Move(pcbnew.VECTOR2I(mm(x, y).x - c.x, mm(x, y).y - c.y))

    keys = kle_keys(os.path.join(REPO, "layouts", "layout-%s.json" % side))
    placed = set()
    outline_pts = []

    # ---- keys: switch, diode, LED, LED capacitor ----
    sw_refs = sorted((r for r in comps if re.fullmatch(r"SW\d+", r) and "Matrix" in comps[r]["fields"]),
                     key=lambda r: int(r[2:]))
    for ref in sw_refs:
        n = int(ref[2:])
        rc = tuple(int(v) for v in comps[ref]["fields"]["Matrix"].split(","))
        cx, cy, ang = keys[rc]
        sw_ang = ang + 180
        put(make(ref), cx, cy, sw_ang)
        for part, off, back in (("D%d" % n, DIODE_OFFSET, True), ("LED%d" % n, LED_OFFSET, True),
                                ("C%d" % (10 + n), CAP_OFFSET, True)):
            ox, oy = rotate(off[0], off[1], sw_ang)
            put(make(part), cx + ox, cy + oy, sw_ang + (0 if part.startswith("LED") else 90), back)
            placed.add(part)
        placed.add(ref)
        for kx, ky in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            ox, oy = rotate(kx * U / 2, ky * U / 2, ang)
            outline_pts.append((cx + ox, cy + oy))

    # ---- features (left coordinates, mirrored for the right half) ----
    with open(os.path.join(REPO, "layouts", "features.json"), encoding="utf-8") as f:
        feat = json.load(f)

    def to_mm(x, y):
        return ORIGIN[0] + x * U, ORIGIN[1] + y * U

    def feature_rect(item):
        x, w = item["x"], item["w"]
        if side == "right":
            x = MIRROR_X - x - w
        return to_mm(x, item["y"]) + (w * U, item["h"] * U)

    enc = next(f for f in feat["features"] if f["type"] == "encoder")
    ex = enc["cx"] if side == "left" else MIRROR_X - enc["cx"]
    exm, eym = to_mm(ex, enc["cy"])
    put(make("SW_ENC"), exm, eym, 0, centred=True)
    placed.add("SW_ENC")
    put(make("D_ENC"), exm, eym - 9.0, 0, back=True)
    placed.add("D_ENC")
    for a in range(0, 360, 30):
        outline_pts.append((exm + 12 * math.cos(math.radians(a)), eym + 12 * math.sin(math.radians(a))))

    # ---- outline: keys + encoder hull, plus screen, back tab, core area, fader band (and toggles/jacks on the left) ----
    margin = 1.0
    grown = []
    for x, y in hull(outline_pts):
        for a in range(0, 360, 45):
            grown.append((x + margin * math.cos(math.radians(a)), y + margin * math.sin(math.radians(a))))
    shape = poly(hull(grown))

    def krect(x, y, w, h):
        return feature_rect(dict(x=x, y=y, w=w, h=h))

    screen = next(f for f in feat["features"] if f["type"] == "screen")
    sx, sy, sw, sh = feature_rect(screen)
    tab = krect(6.95, -2.55, 1.75, 3.2)          # back edge: USB-C ports and power switch
    cz = krect(8.2, -0.4, 2.45, 1.7)             # above the screen, inner edge: nRF52840
    faders = [feature_rect(f) for f in feat["features"] if f["type"] == "fader"]
    fx0 = min(r[0] for r in faders) - 2
    fy0 = min(r[1] for r in faders) - 2
    fx1 = max(r[0] + r[2] for r in faders) + 2
    fy1 = max(r[1] + r[3] for r in faders) + 4   # overlaps the key area so the band joins the board
    extra = [rect_pts(sx - 2, sy - 2, sw + 4, sh + 4), rect_pts(*tab), rect_pts(*cz),
             rect_pts(fx0, fy0, fx1 - fx0, fy1 - fy0)]
    # Inner edge below the screen: the left half's ports. Added on both halves so the outlines stay mirrored for stacking.
    ports = feature_rect(next(f for f in feat["features"] if f["type"] == "ports"))
    extra.append(rect_pts(*ports))
    if side == "left":
        tg = feature_rect(next(f for f in feat["features"] if f["type"] == "toggles"))
        extra.append(rect_pts(tg[0] - 2, tg[1] - 2, tg[2] + 4, tg[3] + 4))
        extra.append(rect_pts(*krect(-0.1, -0.3, 2.0, 1.0)))   # fills the corner between the toggles, fader band and keys
    for pts in extra:
        shape.BooleanAdd(poly(pts))
    # Round every corner: close (rounds inside corners) then open (rounds outside corners)
    r = pcbnew.FromMM(3)
    rnd = pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS
    err = pcbnew.FromMM(0.02)
    shape.Inflate(r, rnd, err)
    shape.Inflate(-r, rnd, err)
    r2 = pcbnew.FromMM(1)
    shape.Inflate(-r2, rnd, err)
    shape.Inflate(r2, rnd, err)
    shape.Simplify()   # removes slivers and self-intersections left by the boolean and rounding steps
    if shape.OutlineCount() != 1:
        raise SystemExit("board outline is in %d pieces" % shape.OutlineCount())
    # Rebuild from a cleaned point list: drop near-duplicate vertices that KiCad reads as a self-intersection
    ol, pts = shape.Outline(0), []
    for i in range(ol.PointCount()):
        p = ol.CPoint(i)
        if not pts or abs(p.x - pts[-1][0]) > 2000 or abs(p.y - pts[-1][1]) > 2000:   # 2 um
            pts.append((p.x, p.y))
    if len(pts) > 1 and abs(pts[0][0] - pts[-1][0]) <= 2000 and abs(pts[0][1] - pts[-1][1]) <= 2000:
        pts.pop()
    shape = poly([(x / 1e6, y / 1e6) for x, y in pts])
    if shape.IsSelfIntersecting():
        raise SystemExit("board outline still self-intersects")
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_POLY)
    edge.SetPolyShape(shape)
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(pcbnew.FromMM(0.1))
    edge.SetFilled(False)
    board.Add(edge)

    # ---- fader cut-outs: the PSM60's motor hangs 11 mm below its body and its snap-in connector hangs below the body
    # from about 46 mm in from the motor end, so the PCB is cut away under the outer 50 mm of each fader ----
    CUT_LEN, CUT_W = 50.0, 16.0
    fader_ends = []   # (outer-end x, inward direction, centre y) per fader
    for fr in faders:
        outer_x, inward = (fr[0], 1) if side == "left" else (fr[0] + fr[2], -1)
        cyf = fr[1] + fr[3] / 2
        fader_ends.append((outer_x, inward, cyf))
        xa, xb = sorted((outer_x + inward * 0.5, outer_x + inward * CUT_LEN))
        cut = pcbnew.PCB_SHAPE(board)
        cut.SetShape(pcbnew.SHAPE_T_RECT)
        cut.SetStart(mm(xa, cyf - CUT_W / 2))
        cut.SetEnd(mm(xb, cyf + CUT_W / 2))
        cut.SetLayer(pcbnew.Edge_Cuts)
        cut.SetWidth(pcbnew.FromMM(0.1))
        board.Add(cut)

    no_footprint = sorted(r for r in comps if not comps[r]["fp"] and not r.startswith("#"))
    placed.update(no_footprint)

    # ---- edge parts on the top side ----
    # Back edge of both halves: power switch and the USB-C host port (keyboard to PC, facing the computer).
    # Passthrough USB-C: the left half's on its inner edge below the screen with the headset jacks,
    # the right half's beside its host port.
    # Footprint origins and mouths: USB4105 origin at the body centre, mouth at +y, front face 3.73 mm out;
    # PJ-320D mouth at -x, body front 6.4 mm out (the barrel sticks out a further 2 mm, through the case wall).
    tx, ty, tw, th = tab
    put(make("SW201"), tx + 27.5, ty + 4.0, 0, centred=True)
    # USB-C mouth faces the back edge (the footprint opens towards +y, so turn it 180 degrees)
    put(make("J201"), tx + 6.0, ty + 4.0, 180, centred=True)
    placed.update(("SW201", "J201"))
    if side == "left":
        ex = ports[0] + ports[2]                 # inner edge, mm
        y0 = ports[1] + 10.0                     # first port clear of the screen above
        put(make("J203"), ex + 0.3 - 3.73, y0, 90)            # mouth faces +x; front 0.3 mm past the edge
        put(make("J502"), ex - 6.4, y0 + 13.0, 180)           # 3.5 mm jack, mouth faces +x
        put(make("J503"), ex - 4.0, y0 + 25.0, 0, centred=True)   # header to the panel-mount mini-XLR in the case wall
    else:
        put(make("J203"), tx + 17.0, ty + 4.0, 180, centred=True)
    placed.update(("J203", "J502", "J503") if side == "left" else ("J203",))

    # ---- fader cable headers (JST XH, underside) just inward of each cut-out: track (7-way) then motor (2-way) ----
    for (outer_x, inward, cyf), (jt, jm) in zip(fader_ends, (("J402", "J405"), ("J403", "J406"))):
        x0 = outer_x + inward * (CUT_LEN + 3)
        put(make(jt), x0 + inward * 10.5, cyf, 0, back=True, centred=True)
        put(make(jm), x0 + inward * 26.0, cyf, 0, back=True, centred=True)
        placed.update((jt, jm))

    # ---- toggles (left): evenly along the outer strip, levers flipping front/back ----
    if side == "left":
        tg = feature_rect(next(f for f in feat["features"] if f["type"] == "toggles"))
        for i, ref in enumerate(("SW701", "SW702", "SW703", "SW704")):
            put(make(ref), tg[0] + tg[2] / 2, tg[1] + (i + 0.5) * tg[3] / 4, 90, centred=True)
            placed.add(ref)

    # ---- display FPC sockets (placeholders until the panel is chosen): top side, just above the screen ----
    put(make("J602"), sx + 9.0, sy - 4.5, 0, centred=True)
    put(make("J603"), sx + 24.0, sy - 4.5, 0, centred=True)
    placed.update(("J602", "J603"))

    # ---- nRF52840 module (underside), antenna end at the inner board edge with a no-copper keep-out ----
    inner = 1 if side == "left" else -1
    edge_x = cz[0] + cz[2] if side == "left" else cz[0]
    mod = make("U301")
    best = None
    for ang in (0, 90, 180, 270):          # find the rotation that points the antenna (pad-free end) inward
        put(mod, 0, 0, ang, back=True)
        bb = mod.GetBoundingBox(False)
        pl_, pt_, pr_, pb_ = pads_box(mod)
        dx = pcbnew.ToMM(bb.GetCenter().x - (pl_ + pr_) / 2)
        if best is None or dx * inner > best[1]:
            best = (ang, dx * inner)
        board.Remove(mod)
    put(mod, 0, 0, best[0], back=True)
    bb = mod.GetBoundingBox(False)
    shift_x = edge_x - pcbnew.ToMM(bb.GetRight() if side == "left" else bb.GetLeft()) - inner * 0.3
    shift_y = cz[1] + cz[3] / 2 - pcbnew.ToMM(bb.GetCenter().y)
    mod.Move(pcbnew.VECTOR2I(pcbnew.FromMM(shift_x), pcbnew.FromMM(shift_y)))
    placed.add("U301")
    mb = mod.GetBoundingBox(False)
    pads_edge = max(pcbnew.ToMM(p.GetBoundingBox().GetRight()) for p in mod.Pads()) if side == "left" else \
        min(pcbnew.ToMM(p.GetBoundingBox().GetLeft()) for p in mod.Pads())
    ka, kb = sorted((pads_edge + inner * 0.5, edge_x + inner * 1.0))
    ky0, ky1 = pcbnew.ToMM(mb.GetTop()) - 2.0, pcbnew.ToMM(mb.GetBottom()) + 2.0
    keep = pcbnew.ZONE(board)
    keep.SetIsRuleArea(True)
    keep.SetDoNotAllowTracks(True)
    keep.SetDoNotAllowVias(True)
    keep.SetDoNotAllowZoneFills(True)
    keep.SetDoNotAllowPads(False)
    keep.SetDoNotAllowFootprints(False)
    ls = pcbnew.LSET()
    ls.AddLayer(pcbnew.F_Cu)
    ls.AddLayer(pcbnew.B_Cu)
    keep.SetLayerSet(ls)
    keep.SetZoneName("antenna keep-out")
    kol = keep.Outline()
    kol.NewOutline()
    for x, y in ((ka, ky0), (kb, ky0), (kb, ky1), (ka, ky1)):
        kol.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
    board.Add(keep)
    antenna_keepout = (ka, ky0, kb, ky1)
    mod_inner = pcbnew.ToMM(mb.GetLeft()) if side == "left" else pcbnew.ToMM(mb.GetRight())

    # ---- everything else: shelf-packed on the underside, each block in its own zone(s) ----
    # fader band: only the inner part, clear of the cut-outs and cable headers
    fz0, fz1 = (fx0 + 2 + CUT_LEN + 36, fx1 - 2) if side == "left" else (fx0 + 2, fx1 - 2 - CUT_LEN - 36)
    czx0, czx1 = (cz[0] + 0.4, mod_inner - 1.0) if side == "left" else (mod_inner + 1.0, cz[0] + cz[2] - 0.4)
    zones = {
        "tab":    krect(7.0, -2.0, 1.2, 2.45),     # stops where the core zone starts
        "fader":  (fz0, fy0 + 2, fz1 - fz0, fy1 - fy0 - 8),
        "core":   (czx0, cz[1] + 0.4, czx1 - czx0, cz[3] - 0.8),   # beside the nRF52840 module
        "screen": krect(8.35, 1.45, 2.15, 3.0),
        "gap":    krect(3.05, 5.85, 1.9, 0.85),
        "outer":  krect(-0.05, 0.75, 0.36, 4.8),   # under the toggle strip (left half), clear of the toggle pins
        "io":     krect(8.25, 4.72, 1.6, 1.53),    # inner edge, below the screen: beside the ports, clear of the thumb sockets
    }
    cursor = {z: [r[0], r[1], 0.0] for z, r in zones.items()}   # x, y, row height
    if side == "left":   # host USB and power parts at the back tab; passthrough and audio parts by the inner-edge ports
        order = {0: ["screen", "core", "gap"], 2: ["tab", "io", "fader", "core", "screen"], 3: ["core", "screen"],
                 4: ["fader", "tab"], 5: ["io", "screen", "fader", "outer", "tab"], 6: ["screen", "core"], 7: ["screen"]}
    else:
        order = {0: ["screen", "core", "gap"], 2: ["tab", "fader", "core", "io"], 3: ["core", "screen"],
                 4: ["fader", "tab"], 6: ["screen", "core", "io"]}
    for zl in order.values():   # overflow: anywhere with room left
        zl.extend(z for z in ("fader", "screen", "io", "gap", "tab", "core") if z not in zl)

    def block_of(ref):
        m = re.fullmatch(r"[A-Z]+(\d+)", ref)
        return int(m.group(1)) // 100 if m and int(m.group(1)) >= 200 else 0

    # Hand assembly: each IC is followed by the parts that share the most signal nets with it, so its
    # decoupling capacitors and resistors land next to it, and every part keeps a 2 mm gap for the iron tip.
    nets_of = {}
    for (r, _pin), ni in pin_net.items():
        if ni.GetNetname() != "GND":
            nets_of.setdefault(r, set()).add(ni.GetNetname())
    rest = [r for r in comps if r not in placed and not r.startswith("#") and not re.fullmatch(r"H\d+", r)]
    ics = sorted((r for r in rest if r[0] == "U"), key=lambda r: (block_of(r), r))
    owner = {}
    for r in rest:
        if r[0] != "U":
            score = [(len(nets_of.get(r, set()) & nets_of.get(u, set())), u) for u in ics if block_of(u) == block_of(r)]
            best = max(score, default=(0, None), key=lambda s: s[0])
            owner[r] = best[1] if best[0] else None
    seq = []
    for blk in sorted({block_of(r) for r in rest}):
        for u in (u for u in ics if block_of(u) == blk):
            seq.append(u)
            seq.extend(sorted((r for r in rest if owner.get(r) == u), key=lambda r: (r[0] not in "JQ", r)))
        seq.extend(sorted((r for r in rest if r[0] != "U" and block_of(r) == blk and owner[r] is None),
                          key=lambda r: (r[0] not in "J", r)))
    GAP = 2.0
    # ---- free-space placement: the BM83 first (antenna at a board edge), later any part that didn't fit a zone ----
    # Occupancy grid (1 mm): outside the board or within 1 mm of its edge, the battery, fader cut-outs,
    # the antenna keep-out, underside parts and through-hole pads of top-side parts are all taken.
    def place_free(refs):
        RES = 1.0
        obb = shape.BBox()
        gx0, gy0 = pcbnew.ToMM(obb.GetLeft()), pcbnew.ToMM(obb.GetTop())
        nx, ny = int(pcbnew.ToMM(obb.GetWidth()) / RES) + 1, int(pcbnew.ToMM(obb.GetHeight()) / RES) + 1
        occ = [[0] * nx for _ in range(ny)]

        def block_rect(x0, y0, x1, y1, pad=0.0):
            for j in range(max(0, int((y0 - pad - gy0) / RES)), min(ny, int((y1 + pad - gy0) / RES) + 1)):
                row = occ[j]
                for i in range(max(0, int((x0 - pad - gx0) / RES)), min(nx, int((x1 + pad - gx0) / RES) + 1)):
                    row[i] = 1

        inside = [[shape.Contains(mm(gx0 + i * RES, gy0 + j * RES)) for i in range(nx)] for j in range(ny)]
        for j in range(ny):
            for i in range(nx):
                if not all(inside[jj][ii] for jj in (j - 1, j, j + 1) for ii in (i - 1, i, i + 1)
                           if 0 <= jj < ny and 0 <= ii < nx) or j in (0, ny - 1) or i in (0, nx - 1):
                    occ[j][i] = 1
        bat = feature_rect(next(c for c in feat["components"] if c["id"] == "battery"))
        block_rect(bat[0], bat[1], bat[0] + bat[2], bat[1] + bat[3], 1.0)
        for fr in faders:
            block_rect(fr[0], fr[1] + fr[3] / 2 - CUT_W / 2, fr[0] + fr[2], fr[1] + fr[3] / 2 + CUT_W / 2, 1.0)
        block_rect(*antenna_keepout)
        for f in board.GetFootprints():
            crt = f.GetCourtyard(pcbnew.B_CrtYd)   # back-side courtyards, e.g. hot-swap sockets of top-side switches
            if crt.OutlineCount():
                b2 = crt.BBox()
                block_rect(pcbnew.ToMM(b2.GetLeft()), pcbnew.ToMM(b2.GetTop()), pcbnew.ToMM(b2.GetRight()),
                           pcbnew.ToMM(b2.GetBottom()), GAP / 2)
            if f.IsFlipped():
                b2 = f.GetBoundingBox(False)
                block_rect(pcbnew.ToMM(b2.GetLeft()), pcbnew.ToMM(b2.GetTop()), pcbnew.ToMM(b2.GetRight()),
                           pcbnew.ToMM(b2.GetBottom()), GAP / 2)
            else:
                for pad in f.Pads():
                    if pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                        b2 = pad.GetBoundingBox()
                        block_rect(pcbnew.ToMM(b2.GetLeft()), pcbnew.ToMM(b2.GetTop()), pcbnew.ToMM(b2.GetRight()),
                                   pcbnew.ToMM(b2.GetBottom()), 1.0)

        def anchor(ref):
            own = owner.get(ref)
            f = board.FindFootprintByReference(own) if own else None
            if f is None:   # centroid of the block's placed parts
                pts = [f2.GetPosition() for f2 in board.GetFootprints()
                       if f2.GetReference() in placed and block_of(f2.GetReference()) == block_of(ref)]
                if pts:
                    return (sum(pcbnew.ToMM(p.x) for p in pts) / len(pts), sum(pcbnew.ToMM(p.y) for p in pts) / len(pts))
                return (gx0 + nx * RES / 2, gy0 + ny * RES / 2)
            return (pcbnew.ToMM(f.GetPosition().x), pcbnew.ToMM(f.GetPosition().y))

        def free_sat():   # summed-area table of the occupancy grid
            sat = [[0] * (nx + 1) for _ in range(ny + 1)]
            for j in range(ny):
                acc, row, prev, cur = 0, occ[j], sat[j], sat[j + 1]
                for i in range(nx):
                    acc += row[i]
                    cur[i + 1] = prev[i + 1] + acc
            return sat

        def is_out(i, j):
            return not (0 <= i < nx and 0 <= j < ny) or not inside[j][i]

        nrf = board.FindFootprintByReference("U301").GetPosition()
        nrf = (pcbnew.ToMM(nrf.x), pcbnew.ToMM(nrf.y))
        fader_boxes = [(fr[0], fr[1], fr[0] + fr[2], fr[1] + fr[3]) for fr in faders]
        RADIO = {"U504"}   # BM83: antenna end at a board edge, clear of the fader frames, far from the nRF52840
        still = []
        for ref in sorted(refs, key=lambda r: r not in RADIO):
            fp = make(ref)
            best = None
            why = {"free": 0, "edge": 0, "fader": 0}
            for ang in ((0, 90, 180, 270) if ref in RADIO else (0,)):
                fp = make(ref)
                put(fp, 0, 0, ang, back=True)
                b2 = fp.GetBoundingBox(False)
                cw = int((pcbnew.ToMM(b2.GetWidth()) + GAP) / RES) + 1
                ch = int((pcbnew.ToMM(b2.GetHeight()) + GAP) / RES) + 1
                adir = None
                if ref in RADIO:   # antenna direction: where the outline extends furthest beyond the pads
                    pl_, pt_, pr_, pb_ = pads_box(fp)
                    ext = {(-1, 0): pl_ - b2.GetLeft(), (1, 0): b2.GetRight() - pr_,
                           (0, -1): pt_ - b2.GetTop(), (0, 1): b2.GetBottom() - pb_}
                    adir = max(ext, key=ext.get)
                board.Remove(fp)
                sat = free_sat()
                ax, ay = anchor(ref)
                for j in range(0, ny - ch):
                    for i in range(0, nx - cw):
                        if sat[j + ch][i + cw] - sat[j][i + cw] - sat[j + ch][i] + sat[j][i]:
                            continue
                        cx_, cy_ = gx0 + (i + cw / 2) * RES, gy0 + (j + ch / 2) * RES
                        if adir:
                            # cells just past the antenna end must be outside the board
                            if adir[0]:
                                ie = i + cw + 2 if adir[0] > 0 else i - 3
                                edge_cells = [(ie, jj) for jj in range(j + 2, j + ch - 2)]
                            else:
                                je = j + ch + 2 if adir[1] > 0 else j - 3
                                edge_cells = [(ii, je) for ii in range(i + 2, i + cw - 2)]
                            why["free"] += 1
                            if sum(is_out(*c) for c in edge_cells) < 0.8 * len(edge_cells):
                                continue
                            why["edge"] += 1
                            x0, y0, x1, y1 = gx0 + i * RES, gy0 + j * RES, gx0 + (i + cw) * RES, gy0 + (j + ch) * RES
                            if any(x0 < fb[2] and fb[0] < x1 and y0 < fb[3] and fb[1] < y1 for fb in fader_boxes):
                                continue
                            d = -((cx_ - nrf[0]) ** 2 + (cy_ - nrf[1]) ** 2)   # as far from the nRF as possible
                        else:
                            d = (cx_ - ax) ** 2 + (cy_ - ay) ** 2
                        if best is None or d < best[0]:
                            best = (d, i, j, cx_, cy_, ang, cw, ch)
            if best is None:
                still.append(ref)
                continue
            _, i, j, cx_, cy_, ang, cw, ch = best
            fp = make(ref)     # fresh copy: the trial one was already flipped
            put(fp, 0, 0, ang, back=True)
            c = fp.GetBoundingBox(False).GetCenter()
            fp.Move(pcbnew.VECTOR2I(mm(cx_, cy_).x - c.x, mm(cx_, cy_).y - c.y))
            for jj in range(j, j + ch):
                for ii in range(i, i + cw):
                    occ[jj][ii] = 1
            placed.add(ref)
        return still

    blocked = []
    if side == "left":
        if place_free(["U504"]):
            raise SystemExit("no edge position for the BM83 (U504)")
        b2 = board.FindFootprintByReference("U504").GetBoundingBox(False)
        blocked.append((pcbnew.ToMM(b2.GetLeft()) - GAP, pcbnew.ToMM(b2.GetTop()) - GAP,
                        pcbnew.ToMM(b2.GetRight()) + GAP, pcbnew.ToMM(b2.GetBottom()) + GAP))
        placed.add("U504")
        # no copper under its antenna (the part of the module outline beyond its pads), both layers
        bm = board.FindFootprintByReference("U504")
        b2 = bm.GetBoundingBox(False)
        pl_, pt_, pr_, pb_ = pads_box(bm)
        sides = {"l": pl_ - b2.GetLeft(), "r": b2.GetRight() - pr_, "t": pt_ - b2.GetTop(), "b": b2.GetBottom() - pb_}
        s = max(sides, key=sides.get)
        L, T, R, B = (pcbnew.ToMM(v) for v in (b2.GetLeft(), b2.GetTop(), b2.GetRight(), b2.GetBottom()))
        pl, pt, pr, pbm = (pcbnew.ToMM(v) for v in (pl_, pt_, pr_, pb_))
        area = {"l": (L - 2, T - 2, pl - 0.5, B + 2), "r": (pr + 0.5, T - 2, R + 2, B + 2),
                "t": (L - 2, T - 2, R + 2, pt - 0.5), "b": (L - 2, pbm + 0.5, R + 2, B + 2)}[s]
        kz = pcbnew.ZONE(board)
        kz.SetIsRuleArea(True)
        kz.SetDoNotAllowTracks(True)
        kz.SetDoNotAllowVias(True)
        kz.SetDoNotAllowZoneFills(True)
        kz.SetDoNotAllowPads(False)
        kz.SetDoNotAllowFootprints(False)
        kz.SetLayerSet(ls)
        kz.SetZoneName("BM83 antenna keep-out")
        ko = kz.Outline()
        ko.NewOutline()
        for x, y in ((area[0], area[1]), (area[2], area[1]), (area[2], area[3]), (area[0], area[3])):
            ko.Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
        board.Add(kz)
    seq = [r for r in seq if r not in placed]
    parked = []
    zone_of = {}
    for ref in seq:
        zlist = ["gap"] if ref in ("BZ1", "J_LRA") else order.get(block_of(ref), ["screen"])
        if side == "left" and ref in ("U206", "U207", "R225", "C229", "C230", "C231"):
            zlist = ["io"] + zlist   # passthrough controller and its ESD beside the inner-edge passthrough port
        if owner.get(ref) in zone_of:   # same zone as its IC first
            zlist = [zone_of[owner[ref]]] + [z for z in zlist if z != zone_of[owner[ref]]]
        fp = make(ref)
        put(fp, 0, 0, 0, back=True)
        bb = fp.GetBoundingBox(False)
        w, h = pcbnew.ToMM(bb.GetWidth()) + GAP, pcbnew.ToMM(bb.GetHeight()) + GAP
        for z in zlist:
            zx, zy, zw, zh = zones[z]
            x, y, row_h = cursor[z]
            if x + w > zx + zw and x > zx:
                x, y, row_h = zx, y + row_h, 0.0
            for bx0, by0, bx1, by1 in blocked:   # step past anything already placed in the zone
                if x < bx1 and bx0 < x + w and y < by1 and by0 < y + h:
                    x = bx1
                    if x + w > zx + zw:
                        x, y, row_h = zx, max(y + row_h, by1), 0.0
            if y + h > zy + zh or x + w > zx + zw:
                continue
            c = fp.GetBoundingBox(False).GetCenter()
            fp.Move(pcbnew.VECTOR2I(mm(x + w / 2, y + h / 2).x - c.x, mm(x + w / 2, y + h / 2).y - c.y))
            cursor[z] = [x + w, y, max(row_h, h)]
            placed.add(ref)
            zone_of[ref] = z
            break
        else:
            board.Remove(fp)
            parked.append(ref)

    if parked:
        parked = place_free(parked)
    hole_refs = sorted((r for r in comps if re.fullmatch(r"H\d+", r)), key=lambda r: int(r[1:]))

    # ---- case mounting holes: largest free gaps inside the outline ----
    keepouts = []   # physical extent of each part: its courtyards (front and back)
    for fp in board.GetFootprints():
        for layer in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            crt = fp.GetCourtyard(layer)
            if crt.OutlineCount():
                bb = crt.BBox()
                keepouts.append((pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop()), pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())))
    keepouts.append(antenna_keepout)
    for fr in faders:   # fader bodies sit just above the board (and the cut-outs are inside these)
        keepouts.append((fr[0], fr[1] + fr[3] / 2 - CUT_W / 2, fr[0] + fr[2], fr[1] + fr[3] / 2 + CUT_W / 2))
    bbox = shape.BBox()
    bx0, by0 = pcbnew.ToMM(bbox.GetX()), pcbnew.ToMM(bbox.GetY())
    bx1, by1 = bx0 + pcbnew.ToMM(bbox.GetWidth()), by0 + pcbnew.ToMM(bbox.GetHeight())
    ol = shape.Outline(0)
    segs = [(pcbnew.ToMM(ol.CPoint(i).x), pcbnew.ToMM(ol.CPoint(i).y),
             pcbnew.ToMM(ol.CPoint((i + 1) % ol.PointCount()).x), pcbnew.ToMM(ol.CPoint((i + 1) % ol.PointCount()).y))
            for i in range(ol.PointCount())]

    def edge_dist(px, py):
        best = 1e9
        for ax, ay, bx, by in segs:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy or 1e-9)))
            best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
        return best

    cands = []
    yy = by0
    while yy < by1:
        xx = bx0
        while xx < bx1:
            p = pcbnew.VECTOR2I(int(xx * 1e6), int(yy * 1e6))
            if shape.Contains(p) and edge_dist(xx, yy) >= 3.5:
                d = min(math.hypot(max(k[0] - xx, 0, xx - k[2]), max(k[1] - yy, 0, yy - k[3])) for k in keepouts)
                if d >= 2.6:   # M2 pad radius 2.2 mm + 0.4 mm
                    cands.append((xx, yy))
            xx += 1.0
        yy += 1.0
    # Most holes go on the cross brace arms (screw bosses), clear of the battery; the rest spread over the board
    brace = next(f for f in feat["features"] if f["type"] == "brace")
    arms = []
    for x0, y0, x1, y1 in brace["arms"]:
        if side == "right":
            x0, x1 = MIRROR_X - x0, MIRROR_X - x1
        arms.append(to_mm(x0, y0) + to_mm(x1, y1))
    bat = feature_rect(next(c for c in feat["components"] if c["id"] == "battery"))

    def arm_dist(px, py):
        best = 1e9
        for ax, ay, bx, by in arms:
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
            best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
        return best

    def off_battery(p):
        return not (bat[0] - 4 < p[0] < bat[0] + bat[2] + 4 and bat[1] - 4 < p[1] < bat[1] + bat[3] + 4)

    on_brace = [p for p in cands if arm_dist(*p) <= brace["width"] / 2 - 1.5 and off_battery(p)]
    chosen = []
    for i, ref in enumerate(hole_refs):
        pool = on_brace if i < 6 and on_brace else cands
        if not pool:
            parked.append(ref)
            continue
        pick = max(pool, key=lambda p: min([((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) for q in chosen] or [1e9]))
        chosen.append(pick)
        put(make(ref), pick[0], pick[1], 0)
        placed.add(ref)
        cands = [p for p in cands if (p[0] - pick[0]) ** 2 + (p[1] - pick[1]) ** 2 > 8 ** 2]
        on_brace = [p for p in on_brace if (p[0] - pick[0]) ** 2 + (p[1] - pick[1]) ** 2 > 8 ** 2]

    # ---- anything that didn't fit: parked beside the board ----
    x, y, row_h = bx1 + 40, by0, 0
    for ref in parked:
        fp = make(ref)
        put(fp, x, y, 0)
        x += 15

    # Project-level design rules (KiCad keeps these in the .kicad_pro, not the board file)
    pro_path = os.path.join(proj, "main-%s.kicad_pro" % side)
    with open(pro_path, encoding="utf-8") as f:
        pro = json.load(f)
    rules = pro.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {})
    rules.update({"min_hole_clearance": 0.15,  # JLCPCB limit; the USB-C footprint locating holes sit at 0.19 mm
                  "min_copper_edge_clearance": 0.2,  # 0.3 everywhere except LED cut-outs, via the .kicad_dru
                  "min_clearance": 0.2, "min_track_width": 0.2,
                  "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3})
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)

    out = os.path.join(proj, "main-%s.kicad_pcb" % side)
    board.Save(out)
    with open(out, encoding="utf-8") as f:   # bigger drawing sheet so the board and parked parts fit inside the frame
        txt = f.read()
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(re.sub(r'\(paper "[^"]*"\)', '(paper "A2")', txt, count=1))
    print("wrote %s: %d footprints, %d parked%s; no footprint yet: %s"
          % (os.path.relpath(out, REPO), len(board.GetFootprints()), len(parked),
             (" (" + ", ".join(parked) + ")") if parked else "", ", ".join(no_footprint) or "none"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "left")
