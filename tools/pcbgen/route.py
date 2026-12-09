"""Autoroute a main board with Freerouting, then add ground pours.

Usage (repository root, KiCad's Python):
    & "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/pcbgen/route.py left [passes]

Steps: net classes into the .kicad_pro, Specctra DSN export, Freerouting (headless), SES import,
GND pours on both layers, zone fill, save. Needs Java 21+ and the Freerouting jar (KiCad's
Freerouting plugin installs one); set FREEROUTING_JAR / JAVA to override the defaults below.
Run this on a freshly placed board (tools/pcbgen/place_main.py); it routes everything unrouted.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

import pcbnew

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HOME = os.path.expanduser("~")
JAR = os.environ.get("FREEROUTING_JAR") or next(iter(sorted(glob.glob(os.path.join(
    HOME, "Documents", "KiCad", "*", "3rdparty", "plugins", "*freerouting*", "jar", "freerouting-*.jar")))), "")
JAVA = os.environ.get("JAVA") or next(iter(sorted(glob.glob(
    r"C:\Program Files\Eclipse Adoptium\jre-2*\bin\java.exe"), reverse=True)), "java")

# Net classes: (name, track, clearance, via diameter, via drill, net patterns). Widths stay narrow enough to
# leave a 0.5 mm-pitch pin without breaking clearance; widen the power runs by hand afterwards where there is room.
CLASSES = [
    ("Power", 0.4, 0.2, 0.7, 0.35, ["VBUS_RAW", "VBUS", "VSYS", "+BATT", "BATT_RAW", "VLED", "VLED_SRC", "PT_VBUS"]),
    ("Supply", 0.3, 0.2, 0.6, 0.3, ["+3V3", "+3V3A", "+10V", "BOOST_VIN", "BOOST_SW", "M1_A", "M1_B", "M2_A",
                                    "M2_B", "VBUS_AUD", "BT_VBAT", "GND", "HUB_3V3", "PCM_VBUS"]),
    ("USB", 0.25, 0.2, 0.6, 0.3, ["USB_IN_DP", "USB_IN_DN", "USB_DP", "USB_DN", "PT_DP", "PT_DN", "AUD_DP", "AUD_DN",
                                 "PCM_DP", "PCM_DM"]),
]


def set_classes(pro_path):
    with open(pro_path, encoding="utf-8") as f:
        pro = json.load(f)
    ns = pro.setdefault("net_settings", {})
    default = next(c for c in ns.get("classes", []) if c["name"] == "Default")
    classes = [default]
    patterns = []
    for name, track, clr, via, drill, nets in CLASSES:
        c = dict(default)
        c.update(name=name, track_width=track, clearance=clr, via_diameter=via, via_drill=drill, priority=len(classes))
        classes.append(c)
        patterns += [{"netclass": name, "pattern": n} for n in nets]
    ns["classes"] = classes
    ns["netclass_patterns"] = patterns
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)


def gnd_pours(board):
    gnd = board.FindNet("GND")
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline, False)
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(pcbnew.FromMM(0.3))
        z.SetMinThickness(pcbnew.FromMM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(pcbnew.FromMM(0.4))
        z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.4))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        z.SetZoneName("GND " + ("top" if layer == pcbnew.F_Cu else "bottom"))
        z.Outline().Append(outline)
        board.Add(z)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())


def main(side, passes="40"):
    proj = os.path.join(REPO, "pcb", "main-" + side)
    pcb = os.path.join(proj, "main-%s.kicad_pcb" % side)
    set_classes(os.path.join(proj, "main-%s.kicad_pro" % side))
    board = pcbnew.LoadBoard(pcb)
    if len(board.GetTracks()):
        raise SystemExit("board already has tracks; re-run place_main.py first")
    work = tempfile.mkdtemp(prefix="route-%s-" % side)
    dsn, ses = os.path.join(work, "board.dsn"), os.path.join(work, "board.ses")
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise SystemExit("DSN export failed")
    print("routing", side, "with", JAR, flush=True)
    subprocess.run([JAVA, "-jar", JAR, "-de", dsn, "-do", ses, "-mp", str(passes), "--gui.enabled=false"],
                   check=True, cwd=work)
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise SystemExit("SES import failed")
    gnd_pours(board)
    board.Save(pcb)
    print("routed %s: %d tracks/vias" % (side, len(board.GetTracks())))


if __name__ == "__main__":
    main(*sys.argv[1:])
