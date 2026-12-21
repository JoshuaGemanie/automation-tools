"""qetlib command line.

  python -m qetlibrary.cli plc <spec.yaml> [...]      build, check, install, register
  python -m qetlibrary.cli plc all                     every specs/plc/**/*.yaml
  options: --config <QET_Automation config.json>  --dry-run
"""
import argparse
import glob
import json
import os
import sys

from . import check, draw, install, mil_card, preview, profile, spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CONFIG = r"C:\Users\DELL\QET_Automation\config.json"


def find_specs(args, kind_dir="plc"):
    if args == ["all"]:
        return sorted(glob.glob(os.path.join(ROOT, "specs", kind_dir, "**", "*.yaml"), recursive=True))
    return [a if os.path.isabs(a) else os.path.join(ROOT, a) for a in args]


def run_plc(a):
    return run_specs(a, "plc")


def run_specs(a, kind_dir):
    """Build, check, install and register every spec named (or all under specs/<kind_dir>/)."""
    if not os.path.exists(a.config):
        print("config not found: %s" % a.config)
        return 1
    try:
        with open(a.config, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError) as e:
        print("config %s cannot be read: %s" % (a.config, e))
        return 1
    user_collection = cfg.get("user_collection") if isinstance(cfg, dict) else None
    if not user_collection:
        print("config %s has no user_collection" % a.config)
        return 1
    catalogue = os.path.join(os.path.dirname(os.path.abspath(a.config)), "library", "catalogue.csv")
    failed = 0
    for path in find_specs(a.specs, kind_dir):
        try:
            s = spec.load(path)
        except (spec.SpecError, OSError) as e:
            print("FAIL %s: %s" % (os.path.basename(path), e))
            failed += 1
            continue
        try:
            defn = mil_card.build(s) if s.layout == "mil_card" else draw.build(s)
        except ValueError as e:
            print("FAIL %s: %s" % (s.key, e))
            failed += 1
            continue
        res = check.check(defn, cfg.get("qet_version", "0.90"))
        for level, msg in res:
            print("%-4s %s: %s" % (level, s.key, msg))
        problems = install.preflight(s, user_collection, catalogue)
        prof = profile.derive(s, height=defn.get("height"))
        prof_path = profile.path(catalogue, s.key)
        if s.profile:                    # optional: only CPUs QET_Automation should wire have one
            problems += profile.validate(s, prof)
        if s.profile and profile.foreign(prof_path):
            problems.append("%s exists and was not written by QET_Library; move it or choose another key" % prof_path)
        for msg in problems:
            print("FAIL %s: %s" % (s.key, msg))
        if any(l == "FAIL" for l, _ in res) or problems:
            print("not written: %s" % s.key)
            failed += 1
            continue
        if a.dry_run:
            print("ok %s: %d terminals (dry run, nothing written)" % (s.key, len(s.pin_names())))
            continue
        try:
            p = install.write_element(defn, s, user_collection)
            bak = install.register(catalogue, install.catalogue_row(s))
            pp = profile.write(prof_path, prof, os.path.relpath(path, ROOT) if path.startswith(ROOT) else path)                 if s.profile else None
        except (install.InstallError, OSError) as e:
            print("FAIL %s: %s" % (s.key, e))
            failed += 1
            continue
        print("wrote %s" % p)
        print("catalogue: %s (backup %s)" % (s.key, bak))
        if pp:
            print("profile: %s" % pp)
        print("preview %s" % preview.write(defn, os.path.join(ROOT, "output", "preview_%s.svg" % s.key)))
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="qetlib")
    sub = ap.add_subparsers(dest="cmd")
    for name, what in (("plc", "PLC element(s)"), ("io", "I/O card, breakout board and cable element(s)"),
                       ("drive", "drive element(s)")):
        p = sub.add_parser(name, help="generate %s from spec file(s)" % what)
        p.add_argument("specs", nargs="+", help="spec .yaml file(s), or 'all' (every spec under specs/%s)" % name)
        p.add_argument("--config", default=DEFAULT_CONFIG)
        p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd in ("plc", "io", "drive"):
        return run_specs(a, a.cmd)
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
