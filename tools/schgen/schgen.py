"""Schematic generator for the keyboard boards.

Builds KiCad schematics in a "label per pin" style: every symbol pin gets a short
wire stub and a global label carrying its net name. Every pin must be assigned a
net or marked "NC" explicitly; anything left over is an error, so no pin is
forgotten silently.

Run with the Python bundled with KiCad:
    "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/schgen/build.py
"""
import json
import math
import os
import re
import uuid

KICAD_SHARE = os.environ.get("KICAD_SHARE", r"C:\Program Files\KiCad\10.0\share\kicad")
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PROJECT_LIB = os.path.join(REPO, "pcb", "lib", "keyboard.kicad_sym")

FP_DEFAULTS = {}  # lib_id -> footprint, for symbols whose library carries none
GRID = 2.54
STUB = 2.54
NC = "NC"

_lib_cache = {}


def new_uuid():
    return str(uuid.uuid4())


def snap(v, g=1.27):
    return round(round(v / g) * g, 2)


# --------------------------------------------------------------------------
# Library access
# --------------------------------------------------------------------------

def _lib_text(lib):
    if lib not in _lib_cache:
        path = PROJECT_LIB if lib == "keyboard" else os.path.join(KICAD_SHARE, "symbols", lib + ".kicad_sym")
        with open(path, encoding="utf-8") as f:
            _lib_cache[lib] = f.read()
    return _lib_cache[lib]


def _balanced(txt, i):
    depth, j, instr = 0, i, False
    while True:
        ch = txt[j]
        if instr:
            if ch == "\\":
                j += 1
            elif ch == '"':
                instr = False
        elif ch == '"':
            instr = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return txt[i:j + 1]
        j += 1


def _raw_symbol(lib, name):
    txt = _lib_text(lib)
    m = re.search(r'\(symbol "%s"\s' % re.escape(name), txt)
    if not m:
        raise KeyError("symbol %s:%s not found" % (lib, name))
    return _balanced(txt, m.start())


def _top_props(symtxt):
    """Top-level (property ...) blocks of a symbol, keyed by name."""
    out = {}
    for m in re.finditer(r'\n\s*\(property "([^"]+)"', symtxt):
        blk = _balanced(symtxt, m.start() + symtxt[m.start():].index("("))
        out.setdefault(m.group(1), blk)
    return out


def symbol_def(lib_id):
    """Flattened symbol text, renamed to its lib_id, ready for lib_symbols."""
    lib, name = lib_id.split(":", 1)
    raw = _raw_symbol(lib, name)
    ext = re.search(r'\(extends "([^"]+)"\)', raw)
    if ext:
        parent = _raw_symbol(lib, ext.group(1))
        body = parent.replace('_%s_' % ext.group(1), '_%s_' % name)
        body = body.replace('(symbol "%s"_' % ext.group(1), '(symbol "%s_' % name)
        body = re.sub(r'\(symbol "%s_' % re.escape(ext.group(1)), '(symbol "%s_' % name, body)
        child_props = _top_props(raw)
        for pname, pblk in _top_props(parent).items():
            if pname in child_props:
                body = body.replace(pblk, child_props[pname], 1)
        raw = re.sub(r'^\(symbol "%s"' % re.escape(ext.group(1)), '(symbol "%s"' % name, body)
    return re.sub(r'^\(symbol "%s"' % re.escape(name), '(symbol "%s"' % lib_id, raw)


def symbol_pins(lib_id):
    """List of pins: dict(number, name, x, y, angle, unit, type)."""
    text = symbol_def(lib_id)
    pins = []
    for unit_m in re.finditer(r'\(symbol "[^"]*_(\d+)_(\d+)"', text):
        unit = int(unit_m.group(1))
        blk = _balanced(text, unit_m.start())
        for pm in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)', blk):
            pblk = _balanced(blk, pm.start())
            name = re.search(r'\(name "([^"]*)"', pblk).group(1)
            number = re.search(r'\(number "([^"]*)"', pblk).group(1)
            pins.append(dict(number=number, name=name, x=float(pm.group(2)), y=float(pm.group(3)),
                             angle=float(pm.group(4)), unit=unit, type=pm.group(1)))
    return pins


def default_footprint(lib_id):
    m = re.search(r'\(property "Footprint" "([^"]*)"', symbol_def(lib_id))
    return m.group(1) if m else ""


def footprint_exists(fp):
    """True if a footprint reference resolves to a file we can see."""
    if not fp or ":" not in fp:
        return False
    lib, name = fp.split(":", 1)
    roots = [os.path.join(KICAD_SHARE, "footprints", lib + ".pretty")]
    if lib == "keyboard":
        roots = [os.path.join(REPO, "pcb", "lib", "keyboard.pretty")]
    if lib.startswith("PCM_"):
        base = os.path.join(os.path.expanduser("~"), "Documents", "KiCad", "10.0", "3rdparty", "footprints")
        roots = [os.path.join(d, lib[4:] + ".pretty") for d in
                 (os.path.join(base, x) for x in (os.listdir(base) if os.path.isdir(base) else []))]
    return any(os.path.exists(os.path.join(r, name + ".kicad_mod")) for r in roots)


def symbol_units(lib_id):
    units = sorted({p["unit"] for p in symbol_pins(lib_id)} - {0})
    return units or [1]


def dump(lib_id):
    print(lib_id)
    for p in symbol_pins(lib_id):
        print("   unit %d  %-6s %-14s %s" % (p["unit"], p["number"], p["name"], p["type"]))


# --------------------------------------------------------------------------
# Schematic building
# --------------------------------------------------------------------------

def _font(justify=None, hide=False, size=1.27):
    s = "(effects (font (size %s %s))" % (size, size)
    if justify:
        s += " (justify %s)" % justify
    if hide:
        s += " (hide yes)"
    return s + ")"


def _esc(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


class Part:
    def __init__(self, lib_id, ref, value, footprint, nets, fields, unit):
        self.lib_id, self.ref, self.value, self.footprint = lib_id, ref, value, footprint
        self.nets, self.fields, self.unit = nets, fields, unit
        self.pins = [p for p in symbol_pins(lib_id) if p["unit"] in (0, unit)]
        xs = [p["x"] for p in self.pins] or [0]
        ys = [p["y"] for p in self.pins] or [0]
        longest = max([len(n) for n in nets.values() if n != NC] + [3])
        lab = longest * 1.3 + 6
        self.w = (max(xs) - min(xs)) + 2 * (STUB + lab) + 5
        self.h = (max(ys) - min(ys)) + 14
        self.cx = -(min(xs) + max(xs)) / 2
        self.cy = (min(ys) + max(ys)) / 2


class Board:
    def __init__(self, name, title, rev="v0.1", paper="A2"):
        self.name, self.title, self.rev, self.paper = name, title, rev, paper
        self.root = new_uuid()
        self.groups = []
        self.items = []
        self.used_libs = set()
        self.refs = set()
        self.notes = []
        self.warnings = []
        self._pwr = 0
        # merge state: parts from another block are renumbered and some refs are dropped
        self.ref_offset, self.skip, self.no_flags, self.block = 0, set(), False, ""

    def flag(self, net):
        """PWR_FLAG on a net that is fed from a connector or a passive path."""
        if self.no_flags:
            return
        self._pwr += 1
        self.add("power:PWR_FLAG", "#FLG%02d" % self._pwr, "PWR_FLAG", "", {"1": net})

    # ---- definition API ----
    def group(self, title, cols=4):
        self.groups.append(dict(title=(self.block + ": " + title) if self.block else title, cols=cols, parts=[]))

    def add(self, lib_id, ref, value, footprint="", nets=None, unit=None, **fields):
        """Add a symbol. nets maps pin number OR pin name -> net (or NC)."""
        if ref in self.skip:
            return
        if self.ref_offset:
            m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
            if m:
                ref = m.group(1) + str(int(m.group(2)) + self.ref_offset)
        nets = dict(nets or {})
        if not footprint and not ref.startswith("#"):
            footprint = FP_DEFAULTS.get(lib_id) or default_footprint(lib_id)
        if not ref.startswith("#") and not footprint_exists(footprint):
            self.warnings.append("%s: footprint %r not found%s" % (ref, footprint, "" if footprint else " (TBD)"))
        units = symbol_units(lib_id) if unit is None else [unit]
        for u in units:
            p = Part(lib_id, ref, value, footprint, nets, fields, u)
            self.groups[-1]["parts"].append(p)
        self.used_libs.add(lib_id)
        if ref in self.refs:
            raise ValueError("duplicate reference " + ref)
        self.refs.add(ref)

    # Hand-solder pad variants throughout: longer pads leave room for the iron tip
    def R(self, ref, value, a, b, size="0603", **f):
        fp = {"0603": "Resistor_SMD:R_0603_1608Metric_Pad0.98x0.95mm_HandSolder",
              "0805": "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"}[size]
        self.add("Device:R", ref, value, fp, {"1": a, "2": b}, **f)

    def C(self, ref, value, a, b, size="0603", **f):
        fp = {"0603": "Capacitor_SMD:C_0603_1608Metric_Pad1.08x0.95mm_HandSolder",
              "0805": "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder",
              "1206": "Capacitor_SMD:C_1206_3216Metric_Pad1.33x1.80mm_HandSolder",
              "1210": "Capacitor_SMD:C_1210_3225Metric_Pad1.33x2.70mm_HandSolder"}[size]
        self.add("Device:C", ref, value, fp, {"1": a, "2": b}, **f)

    def note(self, text):
        self.notes.append(text)

    # ---- output ----
    def _symbol(self, p, x, y):
        pin_lines = "\n".join('\t\t(pin "%s" (uuid "%s"))' % (pin["number"], new_uuid()) for pin in p.pins)
        is_virtual = p.ref.startswith("#")
        extra = "".join('\n\t\t(property "%s" "%s" (at %s %s 0) %s)' % (k, _esc(str(v)), x, y, _font(hide=True))
                        for k, v in p.fields.items())
        top = y - p.h / 2 + 2
        bot = y + p.h / 2 - 2
        self.items.append(f'''\t(symbol (lib_id "{p.lib_id}") (at {x} {y} 0) (unit {p.unit})
\t\t(exclude_from_sim no) (in_bom {"no" if is_virtual else "yes"}) (on_board {"no" if is_virtual else "yes"}) (dnp no)
\t\t(uuid "{new_uuid()}")
\t\t(property "Reference" "{p.ref}" (at {x} {snap(top)} 0) {_font(hide=is_virtual)})
\t\t(property "Value" "{_esc(p.value)}" (at {x} {snap(bot)} 0) {_font()})
\t\t(property "Footprint" "{p.footprint}" (at {x} {y} 0) {_font(hide=True)})
\t\t(property "Datasheet" "" (at {x} {y} 0) {_font(hide=True)}){extra}
{pin_lines}
\t\t(instances (project "{self.name}" (path "/{self.root}" (reference "{p.ref}") (unit {p.unit}))))
\t)''')

    def _connect(self, p, x, y, errors):
        for pin in p.pins:
            net = p.nets.get(pin["number"], p.nets.get(pin["name"]))
            if net is None:
                errors.append("%s unit %d pin %s (%s) has no net" % (p.ref, p.unit, pin["number"], pin["name"]))
                continue
            px, py = snap(x + pin["x"]), snap(y - pin["y"])
            if net == NC:
                self.items.append(f'\t(no_connect (at {px} {py}) (uuid "{new_uuid()}"))')
                continue
            out = (pin["angle"] + 180) % 360  # direction away from the body
            dx, dy = round(math.cos(math.radians(out))), -round(math.sin(math.radians(out)))
            ex, ey = snap(px + dx * STUB), snap(py + dy * STUB)
            self.items.append(f'\t(wire (pts (xy {px} {py}) (xy {ex} {ey})) (stroke (width 0) (type default)) (uuid "{new_uuid()}"))')
            ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
            just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
            self.items.append(f'''\t(global_label "{_esc(net)}" (shape passive) (at {ex} {ey} {ang}) (fields_autoplaced yes)
\t\t{_font(just)}
\t\t(uuid "{new_uuid()}")
\t\t(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} 0) {_font(just, hide=True)})
\t)''')
        # every net named in the mapping must exist on the symbol
        names = {pin["number"] for pin in p.pins} | {pin["name"] for pin in p.pins}
        for key in p.nets:
            if key not in names and not any(key in {q["number"], q["name"]} for q in symbol_pins(p.lib_id)):
                errors.append("%s: mapping key %r is not a pin of %s" % (p.ref, key, p.lib_id))

    def _text(self, s, x, y, size=1.27):
        self.items.append(f'\t(text "{_esc(s)}" (exclude_from_sim no) (at {x} {y} 0) {_font("left bottom", size=size)} (uuid "{new_uuid()}"))')

    def write(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        errors = []
        paper_w = {"A4": 297, "A3": 420, "A2": 594, "A1": 841, "A0": 1189}[self.paper]
        margin = 20
        y = margin + 10
        self._text(self.title + " " + self.rev, margin, y - 4, 3)
        for n in self.notes:
            y += 6
            self._text(n, margin, y)
        y += 10
        for g in self.groups:
            self._text(g["title"], margin, y, 2)
            y += 6
            x, row_h = margin, 0
            for p in g["parts"]:
                if x + p.w > paper_w - margin and x > margin:
                    x, y, row_h = margin, y + row_h, 0
                ox, oy = snap(x + p.w / 2 + p.cx, GRID), snap(y + p.h / 2 + p.cy, GRID)
                self._symbol(p, ox, oy)
                self._connect(p, ox, oy, errors)
                x += p.w
                row_h = max(row_h, p.h)
            y += row_h + 8
        if errors:
            raise SystemExit("Board %s:\n  " % self.name + "\n  ".join(errors))
        height = y + margin
        paper = '"%s"' % self.paper
        sheet_h = {"A4": 210, "A3": 297, "A2": 420, "A1": 594, "A0": 841}[self.paper]
        if height > sheet_h:
            paper = '"User" %d %d' % (paper_w, int(height) + 10)

        libsyms = "\n".join("\t\t" + symbol_def(l).replace("\n", "\n\t") for l in sorted(self.used_libs))
        sch = f'''(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "9.0")
\t(uuid "{self.root}")
\t(paper {paper})
\t(title_block (title "{_esc(self.title)}") (rev "{self.rev}"))
\t(lib_symbols
{libsyms}
\t)
{chr(10).join(self.items)}
\t(sheet_instances (path "/" (page "1")))
\t(embedded_fonts no)
)
'''
        with open(os.path.join(outdir, self.name + ".kicad_sch"), "w", encoding="utf-8", newline="\n") as f:
            f.write(sch)

        pro_path = os.path.join(outdir, self.name + ".kicad_pro")
        if not os.path.exists(pro_path):
            with open(os.path.join(KICAD_SHARE, "template", "kicad.kicad_pro"), encoding="utf-8") as f:
                pro = json.load(f)
            pro.setdefault("meta", {})["filename"] = self.name + ".kicad_pro"
            with open(pro_path, "w", encoding="utf-8") as f:
                json.dump(pro, f, indent=2)
        for kind, ext in (("sym", "kicad_sym"), ("fp", "pretty")):
            with open(os.path.join(outdir, "%s-lib-table" % kind), "w", encoding="utf-8", newline="\n") as f:
                f.write('(%s_lib_table\n\t(version 7)\n\t(lib (name "keyboard") (type "KiCad") '
                        '(uri "${KIPRJMOD}/../lib/keyboard.%s") (options "") (descr "Shared project library"))\n)\n'
                        % (kind, ext))
        return os.path.join(outdir, self.name + ".kicad_sch")
