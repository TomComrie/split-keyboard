"""Give an imported symbol proper electrical pin types (LCSC imports mark every pin 'unspecified').

Usage: python fix_pin_types.py SymbolName
Power pins (VCC, VDD, VDH, GND, VSS) become power_in; everything else becomes bidirectional.
"""
import re
import sys

from schgen import PROJECT_LIB

POWER_IN = {"VCC", "VDD", "VDH", "GND", "VSS"}


def main(name):
    with open(PROJECT_LIB, encoding="utf-8") as f:
        t = f.read()
    i = t.index('(symbol "%s"' % name)
    depth, j = 0, i
    while True:
        if t[j] == "(":
            depth += 1
        elif t[j] == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    blk = t[i:j + 1]
    changed = [0]

    def fix(m):
        pin_name = re.search(r'\(name "([^"]*)"', m.group(0)).group(1)
        kind = "power_in" if pin_name in POWER_IN else "bidirectional"
        changed[0] += 1
        return m.group(0).replace("(pin unspecified", "(pin " + kind, 1)

    new = re.sub(r'\(pin unspecified.*?\(name "[^"]*"', fix, blk, flags=re.S)
    with open(PROJECT_LIB, "w", encoding="utf-8", newline="\n") as f:
        f.write(t[:i] + new + t[j + 1:])
    print("%s: %d pins typed" % (name, changed[0]))


if __name__ == "__main__":
    main(sys.argv[1])
