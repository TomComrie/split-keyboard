"""First-pass placement for a module board: every footprint packed onto a board, to get its size.

Usage (repository root, KiCad's Python):
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/place_module.py power [core fader ...]

Board-to-board and cable connectors go along one edge (the edge that faces the main board),
mounting holes in the corners, everything else is shelf-packed by size. The result is a
sizing pass: parts are grouped compactly, not yet arranged for best routing.
"""
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from place_main import KICAD, REPO, footprint_lib_dir, mm  # noqa: E402

# Target board width (mm) and which connectors line the connector edge
MODULES = {
    "power":   dict(width=60, edge=["J_PWR"], side_parts=["J1", "J3", "SW1", "J2"]),
    "core":    dict(width=34, edge=["J_CORE_A", "J_CORE_B"], side_parts=[]),
    "fader":   dict(width=60, edge=["J1"], side_parts=[]),
    "audio":   dict(width=60, edge=["J1"], side_parts=["J2", "J3"]),
    "display": dict(width=44, edge=["J1"], side_parts=[]),
    "toggles": dict(width=19, edge=["J1"], side_parts=[]),
}
GAP = 1.5          # mm between parts
EDGE = 2.0         # mm from board edge
HOLE = 3.5         # mm from board edge to hole centre


def build(name):
    cfg = MODULES[name]
    proj = os.path.join(REPO, "pcb", name)
    sch = os.path.join(proj, name + ".kicad_sch")
    netxml = os.path.join(proj, name + ".net.xml")
    subprocess.run([os.path.join(KICAD, "bin", "kicad-cli.exe"), "sch", "export", "netlist", "--format",
                    "kicadxml", "--output", netxml, sch], check=True, capture_output=True)
    root = ET.parse(netxml).getroot()
    os.remove(netxml)

    board = pcbnew.BOARD()
    board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.6))
    pin_net = {}
    for n in root.iter("net"):
        ni = pcbnew.NETINFO_ITEM(board, n.get("name"))
        board.Add(ni)
        for node in n.iter("node"):
            pin_net[(node.get("ref"), node.get("pin"))] = ni

    fps, skipped = {}, []
    for c in root.iter("comp"):
        ref = c.get("ref")
        fpname = (c.findtext("footprint") or "").strip()
        if ref.startswith("#"):
            continue
        if not fpname:
            skipped.append(ref)
            continue
        lib, fn = fpname.split(":", 1)
        fp = pcbnew.FootprintLoad(footprint_lib_dir(lib), fn)
        fp.SetReference(ref)
        fp.SetValue(c.findtext("value") or "")
        fp.SetPath(pcbnew.KIID_PATH("/" + (c.findtext("tstamps") or "").split()[0]))
        for pad in fp.Pads():
            ni = pin_net.get((ref, pad.GetNumber()))
            if ni is not None:
                pad.SetNet(ni)
        board.Add(fp)
        fps[ref] = fp

    def extent(fp):
        """Everything physical: pads, body graphics and courtyard (some imported footprints have no courtyard)."""
        bb = fp.GetBoundingBox(False)
        crt = fp.GetCourtyard(pcbnew.F_CrtYd)
        if crt.OutlineCount():
            bb.Merge(crt.BBox())
        return bb

    def size(fp):
        bb = extent(fp)
        return pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())

    def place_at(fp, x, y):
        """Put the footprint's body (courtyard) top-left corner at (x, y)."""
        fp.SetPosition(mm(x, y))
        bb = extent(fp)
        fp.Move(pcbnew.VECTOR2I(mm(x, y).x - bb.GetX(), mm(x, y).y - bb.GetY()))

    holes = sorted(r for r in fps if re.fullmatch(r"H\d+", r))

    def simulate(W):
        """Board height for a given width, using the same packing as below."""
        x, y, row_h = EDGE + 2 * HOLE, EDGE + (2 * HOLE if holes else 0), 0
        for ref in cfg["edge"]:
            w, h = size(fps[ref])
            if x + w > W - EDGE:
                return None
            x += w + 3
            row_h = max(row_h, h)
        y = max(y, EDGE + row_h + 3)
        x, row_h = EDGE, 0
        for ref in sorted((r for r in fps if r not in cfg["edge"] and r not in holes),
                          key=lambda r: -size(fps[r])[0] * size(fps[r])[1]):
            w, h = size(fps[ref])
            if w > W - 2 * EDGE:
                return None
            if x + w > W - EDGE and x > EDGE:
                x, y, row_h = EDGE, y + row_h + GAP, 0
            x += w + GAP
            row_h = max(row_h, h)
        return y + row_h + EDGE + (2 * HOLE if holes else 0)

    # Smallest-area width between the minimum and the configured maximum (aspect ratio at most 3:1)
    best = None
    for W in range(int(cfg["width"] * 0.5), int(cfg["width"]) + 1):
        H = simulate(W)
        if H is None or max(W, H) / min(W, H) > 3:
            continue
        if best is None or W * H < best[0] * best[1]:
            best = (W, H)
    W = best[0] if best else cfg["width"]
    y = EDGE + (2 * HOLE if holes else 0)

    # 1. connector edge (top)
    x = EDGE + 2 * HOLE
    row_h = 0
    for ref in cfg["edge"]:
        fp = fps[ref]
        w, h = size(fp)
        if x + w > W - EDGE:
            x, y = EDGE, y + row_h + GAP
            row_h = 0
        place_at(fp, x, EDGE + (2 * HOLE if holes else 0))
        x += w + 3
        row_h = max(row_h, h)
    y = EDGE + (2 * HOLE if holes else 0) + row_h + 3

    # 2. everything else, largest first, shelf packed
    rest = [r for r in fps if r not in cfg["edge"] and r not in holes]
    rest.sort(key=lambda r: -size(fps[r])[0] * size(fps[r])[1])
    x, row_h = EDGE, 0
    for ref in rest:
        w, h = size(fps[ref])
        if x + w > W - EDGE and x > EDGE:
            x, y, row_h = EDGE, y + row_h + GAP, 0
        place_at(fps[ref], x, y)
        x += w + GAP
        row_h = max(row_h, h)
    H = y + row_h + EDGE + (2 * HOLE if holes else 0)

    # 3. holes in the corners (diagonal for 2, all four for 4)
    corners = [(HOLE, HOLE), (W - HOLE, H - HOLE), (W - HOLE, HOLE), (HOLE, H - HOLE)]
    for ref, (hx, hy) in zip(holes, corners):
        fps[ref].SetPosition(mm(hx, hy))

    # 4. rounded-rectangle outline
    r = 2.0
    ps = pcbnew.SHAPE_POLY_SET()
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for px, py in ((r, r), (W - r, r), (W - r, H - r), (r, H - r)):
        chain.Append(pcbnew.VECTOR2I(int(px * 1e6), int(py * 1e6)))
    chain.SetClosed(True)
    ps.AddOutline(chain)
    ps.Inflate(pcbnew.FromMM(r), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, pcbnew.FromMM(0.02))
    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_POLY)
    edge.SetPolyShape(ps)
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(pcbnew.FromMM(0.1))
    edge.SetFilled(False)
    board.Add(edge)

    out = os.path.join(proj, name + ".kicad_pcb")
    board.Save(out)
    pro = os.path.join(proj, name + ".kicad_pro")
    with open(pro, encoding="utf-8") as f:
        p = json.load(f)
    p.setdefault("board", {}).setdefault("design_settings", {}).setdefault("rules", {}).update(
        {"min_copper_edge_clearance": 0.3, "min_clearance": 0.15, "min_hole_clearance": 0.15, "min_track_width": 0.2,  # JLCPCB limits; vendor footprints sit below the 0.2/0.25 defaults
         "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3})
    for cls in p.setdefault("net_settings", {}).get("classes", []):
        if cls.get("name") == "Default":
            cls["clearance"] = 0.15
    with open(pro, "w", encoding="utf-8") as f:
        json.dump(p, f, indent=2)
    print("%-8s %5.1f x %5.1f mm, %d parts%s" % (name, W, H, len(fps),
          ("; no footprint yet: " + ", ".join(sorted(skipped))) if skipped else ""))
    return W, H


if __name__ == "__main__":
    sizes = {n: build(n) for n in (sys.argv[1:] or list(MODULES))}
    with open(os.path.join(REPO, "pcb", "module-sizes.json"), "w", encoding="utf-8") as f:
        json.dump({k: {"w": round(v[0], 1), "h": round(v[1], 1)} for k, v in sizes.items()}, f, indent=2)
