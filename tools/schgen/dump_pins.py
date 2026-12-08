"""Print the pins of symbols, to write net mappings against.

Usage: python dump_pins.py Lib:Symbol [Lib:Symbol ...]
"""
import sys
import schgen

for lib_id in sys.argv[1:]:
    try:
        schgen.dump(lib_id)
    except KeyError as e:
        print("MISSING", e)
