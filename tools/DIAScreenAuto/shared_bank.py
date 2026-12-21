"""Put several screens' pictures into as few picture banks as possible, each identical picture only once.

stitch2table gives every screen its own import list, so the same lamp or button picture is imported again
for every screen, and each bank holds at most 20 pictures. This tool reads the screens' import lists, keeps
one copy of each identical picture (compared by content, not by name), packs whole screens into banks of at
most --max pictures, and writes for each bank a folder with its files and a sorted import list. A screen's
build needs one bank, so a screen is never split.

    python shared_bank.py svg_out/conv1/conv1_pictures.txt svg_out/conv2/conv2_pictures.txt --bank Line --out banks

Then run the printed commands: one import_pictures.py per bank, one build_screen.py per screen.
Where two different pictures have the same name, the later screen's one is renamed <screen>__<name>, and that
screen's build table is changed to match (the old table is kept as <screen>_table.before_shared_bank.xlsx).
A picture that is the same as an earlier one under another name takes the earlier name, also in the table.

Raw stitch2table screens often need more than 20 pictures each (every button has a normal and a pressed
picture). --invisible-buttons drops the button pictures and gives those rows Style Invisible: the background
already shows the buttons. That usually leaves the background and a few lamps per screen.
"""
import argparse
import hashlib
import re
import shutil
import sys
from pathlib import Path

PICTURE_COLUMNS = ("picture 0", "picture 1", "picture 2")
BUTTON_PICTURE = re.compile(r"_button(_pressed)?\.(svg|png)$", re.I)   # stitch2table: E09_<id>_button[_pressed]


def _find(name, list_path):
    d = list_path.parent
    for folder in (d, d / "elements", d.parent):
        if (folder / name).is_file():
            return folder / name
    return None


def _screen_name(list_path):
    return list_path.name.removesuffix("_pictures.txt")


def pack(screens, limit):
    """[[screen, ...] per bank]: whole screens, first fit in the order given, each bank <= limit pictures."""
    banks = []                                           # [(set of pictures, [screens])]
    for name, pics in screens.items():
        if len(pics) > limit:
            raise SystemExit(f"{name} needs {len(pics)} pictures: more than a bank holds ({limit}); "
                             "split the screen's pictures by hand")
        for have, members in banks:
            if len(have | pics) <= limit:
                have |= pics
                members.append(name)
                break
        else:
            banks.append((set(pics), [name]))
    return [members for _, members in banks]


def plan_banks(lists, bank, limit=20, invisible_buttons=False):
    """{'banks': [{name, files: {shared name: source path}}], 'screens': {screen: {bank, rename, list, table,
    background}}}."""
    by_hash, taken, screens, sets, missing = {}, {}, {}, {}, []
    for lp in map(Path, lists):
        if lp.name.endswith("_missing_pictures.txt"):     # stitch2table's to-draw note, not an import list
            continue
        sname = _screen_name(lp)
        names = [x.strip() for x in lp.read_text(encoding="utf-8").splitlines() if x.strip()]
        rename, pics, dropped = {}, {}, set()
        for n in names:
            if invisible_buttons and BUTTON_PICTURE.search(n):
                dropped.add(n)                               # the background already shows the button
                continue
            src = _find(n, lp)
            if src is None:
                missing.append(f"{sname}: {n}")
                continue
            h = hashlib.sha1(src.read_bytes()).hexdigest()
            if h in by_hash:
                shared = by_hash[h]
            elif n in taken:                                 # same name, other picture
                shared = f"{sname}__{n}"
            else:
                shared = n
            by_hash.setdefault(h, shared)
            taken.setdefault(shared, src)
            if shared != n:
                rename[n] = shared
            pics[shared] = taken[shared]
        bg = f"{sname}.svg"
        screens[sname] = dict(rename=rename, dropped=dropped, list=lp, pictures=pics,
                              table=lp.with_name(f"{sname}_table.xlsx"),
                              background=rename.get(bg, bg) if bg in names else None)
        sets[sname] = set(pics)
    if missing:
        raise SystemExit("Pictures in the import lists but not found next to them:\n  " + "\n  ".join(missing))
    banks = []
    for i, members in enumerate(pack(sets, limit), 1):
        name = f"{bank}{i}"
        files = {}
        for s in members:
            screens[s]["bank"] = name
            files.update(screens[s]["pictures"])
        banks.append(dict(name=name, files=files, screens=members))
    return dict(banks=banks, screens=screens)


def _fix_table(table, rename, dropped=()):
    """Rename pictures in the build table; rows that lose button pictures (dropped) get Style Invisible."""
    if not (rename or dropped) or not table.exists():
        return False
    from openpyxl import load_workbook
    wb = load_workbook(table)
    ws = wb["Screen"] if "Screen" in wb.sheetnames else wb.active
    head = {str(c.value or "").strip().lower(): c.column for c in ws[1]}
    cols = [head[h] for h in PICTURE_COLUMNS if h in head]
    changed = False
    for n in range(2, ws.max_row + 1):
        lost = False
        for col in cols:
            v = str(ws.cell(row=n, column=col).value or "").strip()
            if v in dropped:
                ws.cell(row=n, column=col).value = None     # cell(value=None) would leave it unchanged
                changed = lost = True
            elif v in rename:
                ws.cell(row=n, column=col, value=rename[v])
                changed = True
        if lost:
            if "style" not in head:
                head["style"] = ws.max_column + 1
                ws.cell(row=1, column=head["style"], value="Style")
            ws.cell(row=n, column=head["style"], value="Invisible")
    if changed:
        shutil.copyfile(table, table.with_name(table.stem + ".before_shared_bank.xlsx"))
        try:
            wb.save(table)
        except PermissionError:
            raise SystemExit(f"{table} is open in Excel: close it and run again") from None
    return changed


def write_banks(plan, out):
    """Write each bank's folder (files + sorted <bank>.txt) and fix the tables; return the commands to run."""
    out = Path(out)
    cmds = []
    for b in plan["banks"]:
        d = out / b["name"]
        d.mkdir(parents=True, exist_ok=True)
        for shared, src in b["files"].items():
            shutil.copyfile(src, d / shared)
        lst = d / f"{b['name']}.txt"
        lst.write_text("\n".join(sorted(b["files"])) + "\n", encoding="utf-8")
        cmds.append(f'python import_pictures.py --bank {b["name"]} --list "{lst}" "{d}"')
    for sname, s in plan["screens"].items():
        _fix_table(s["table"], s["rename"], s["dropped"])
        lst = out / s["bank"] / f"{s['bank']}.txt"
        cmds.append(f'python build_screen.py "{s["table"]}" --zoom 50 --screen <n> --bank {s["bank"]} '
                    f'--import-list "{lst}"' + (f" --background {s['background']}" if s["background"] else ""))
    return cmds


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("lists", nargs="+", type=Path, help="the screens' <screen>_pictures.txt (stitch2table)")
    ap.add_argument("--bank", required=True, help="bank name stem: banks are <bank>1, <bank>2, ...")
    ap.add_argument("--out", type=Path, required=True, help="folder for the banks' files and import lists")
    ap.add_argument("--max", type=int, default=20, help="pictures per bank (default 20)")
    ap.add_argument("--invisible-buttons", action="store_true",
                    help="drop button pictures: buttons get Style Invisible, the background shows them "
                         "(how the bag maker test screens fit 5 screens in one bank)")
    a = ap.parse_args()
    plan = plan_banks(a.lists, a.bank, a.max, a.invisible_buttons)
    total = sum(len(s["pictures"]) for s in plan["screens"].values())
    kept = sum(len(b["files"]) for b in plan["banks"])
    cmds = write_banks(plan, a.out)
    print(f"{len(plan['screens'])} screens, {total} pictures -> {kept} in {len(plan['banks'])} bank(s)")
    for b in plan["banks"]:
        print(f"  {b['name']}: {len(b['files'])} pictures for {', '.join(b['screens'])}")
    for s, v in plan["screens"].items():
        for old, new in v["rename"].items():
            print(f"  {s}: {old} -> {new}")
    print("\nRun in DIAScreenAuto (set each --screen):\n" + "\n".join(cmds))
    (a.out / "commands.txt").write_text("\n".join(cmds) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
