#!/usr/bin/env python3
"""Make each wreck's copy of the rules.

    python3 tools/wreck_rules.py GEN NAME SUFFIX

The rules (src/dive.inc) are the same code for every wreck, but each wreck's
squares are numbers in it, written as constants, so that the 6507 never has
to look them up: looking round only just fits its time as it is. So each
wreck has its own copy, in its own slice, with its own constants from
GEN/coretab_NAME.inc in place of the include line. dasm has one name space,
so every label the copy defines gets SUFFIX on the end; the first wreck's copy
keeps the names as they are (SUFFIX ""). Labels it uses from elsewhere, and
local labels, are left alone. Writes GEN/dive_NAME.inc.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LABEL = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\b")


def copy(gen, name, suffix):
    src = open(os.path.join(ROOT, "src", "dive.inc"), encoding="utf-8").read()
    tab = open(os.path.join(gen, f"coretab_{name}.inc"), encoding="utf-8").read()
    line = '        include "coretab.inc"'
    if src.count(line) != 1:
        sys.exit("src/dive.inc must include coretab.inc once")
    text = src.replace(line, tab.rstrip("\n"))
    if suffix:
        defined = {m.group(1) for m in map(LABEL.match, text.splitlines()) if m}
        for label in sorted(defined, key=len, reverse=True):
            text = re.sub(rf"(?<![.\w]){label}\b", label + suffix, text)
    text = f"; Made by tools/wreck_rules.py from src/dive.inc for the {name}. Do not edit.\n" + text
    with open(os.path.join(gen, f"dive_{name}.inc"), "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    copy(sys.argv[1], sys.argv[2], sys.argv[3])
