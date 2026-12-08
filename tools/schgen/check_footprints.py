"""Check that every symbol pin has a matching pad on its assigned footprint.

Usage: python check_footprints.py <netlist.xml> [...]
(netlists from: kicad-cli sch export netlist --format kicadxml)
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

from schgen import KICAD_SHARE, REPO


def footprint_file(fp):
    lib, name = fp.split(":", 1)
    if lib == "keyboard":
        return os.path.join(REPO, "pcb", "lib", "keyboard.pretty", name + ".kicad_mod")
    if lib.startswith("PCM_"):
        base = os.path.join(os.path.expanduser("~"), "Documents", "KiCad", "10.0", "3rdparty", "footprints")
        for d in os.listdir(base):
            p = os.path.join(base, d, lib[4:] + ".pretty", name + ".kicad_mod")
            if os.path.exists(p):
                return p
    return os.path.join(KICAD_SHARE, "footprints", lib + ".pretty", name + ".kicad_mod")


def pads(path):
    with open(path, encoding="utf-8") as f:
        return {a or b for a, b in re.findall(r'\(pad (?:"([^"]*)"|([^\s()"]+))', f.read())}


problems = 0
for netlist in sys.argv[1:]:
    root = ET.parse(netlist).getroot()
    pins = {}
    for net in root.iter("net"):
        for node in net.iter("node"):
            pins.setdefault(node.get("ref"), set()).add(node.get("pin"))
    for comp in root.iter("comp"):
        ref = comp.get("ref")
        fp = (comp.findtext("footprint") or "").strip()
        if not fp:
            continue
        path = footprint_file(fp)
        if not os.path.exists(path):
            continue
        missing = sorted(pins.get(ref, set()) - pads(path))
        if missing:
            problems += 1
            print("%s %s (%s): pins %s have no pad" % (os.path.basename(netlist), ref, fp, ", ".join(missing)))
print("footprint check:", "OK" if not problems else "%d parts with mismatches" % problems)
