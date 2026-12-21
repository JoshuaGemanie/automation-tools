"""Make the one-table SIM tag list: GVL_ALL.csv with every X input moved to its sim M address.

The simulator can't take X inputs over Modbus, so Sim_Line writes the inputs by name and the sim build puts them on
M bits. The addresses come from INPUTS_SIM.CSV + the Inputs_SIM_Update*_Added.csv files in this folder (the same
ones sim_test.py writes). Only the Address column of those rows changes; every other byte of GVL_ALL.csv is kept.

Usage:  python make_gvl_all_sim.py [GVL_ALL.csv] [OUT.csv] [--extra "VAR,name,,WORD,,comment" ...]
Default: ..\\GVL_ALL.csv -> GVL_ALL_SIM.csv here. --extra adds rows a project has beyond the template (CRLF kept).
Import the result into Default_Tag_Table of a COPY of the project (never the live one). Back to the machine:
import GVL_ALL.csv again.
"""
import csv
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def sim_map():
    files = [os.path.join(HERE, "INPUTS_SIM.CSV")] + sorted(glob.glob(os.path.join(HERE, "Inputs_SIM_Update*_Added.csv")))
    m = {}
    for f in files:
        with open(f, encoding="utf-8-sig", errors="replace", newline="") as fh:
            for r in csv.reader(fh):
                if r and r[0] == "VAR" and len(r) > 2:
                    m[r[1]] = r[2]
    return m


def convert(src, out, extra=()):
    m = sim_map()
    data = open(src, "rb").read()
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    lines = data.split(eol)
    changed, seen = [], set()
    for i, ln in enumerate(lines):
        if not ln.startswith(b"VAR,"):
            continue
        f = ln.split(b",", 3)                       # VAR, name, address, rest
        name = f[1].decode("latin-1")
        seen.add(name)
        if name in m and f[2].decode("latin-1") != m[name]:
            changed.append((name, f[2].decode("latin-1"), m[name]))
            f[2] = m[name].encode("latin-1")
            lines[i] = b",".join(f)
    missing = [n for n in m if n not in seen]
    body = eol.join(lines)
    if extra:
        if not body.endswith(eol):
            body += eol
        body += eol.join(e.encode("latin-1") for e in extra) + eol
    open(out, "wb").write(body)
    return changed, missing


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    extra = []
    while "--extra" in args:
        k = args.index("--extra")
        extra.append(args[k + 1])
        del args[k:k + 2]
    src = args[0] if args else os.path.join(HERE, "..", "GVL_ALL.csv")
    out = args[1] if len(args) > 1 else os.path.join(HERE, "GVL_ALL_SIM.csv")
    changed, missing = convert(src, out, extra)
    for n, a, b in changed:
        print(f"{n:28s} {a or '(none)':7s} -> {b}")
    print(f"{len(changed)} addresses moved, {len(extra)} extra rows -> {out}")
    if missing:
        print("in the sim lists but not in", src, ":", ", ".join(missing))
    # any X left means a new input has no sim address yet
    with open(out, encoding="latin-1") as fh:
        xs = [r[1] for r in csv.reader(fh) if r and r[0] == "VAR" and len(r) > 2 and r[2].startswith("X")]
    if xs:
        print("WARNING: still on X (add them to a Inputs_SIM_*_Added.csv):", ", ".join(xs))
        sys.exit(1)
