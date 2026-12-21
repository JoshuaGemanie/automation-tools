"""Import pictures into a DIAScreen Picture Bank, e.g. StitchtoDIA's per-element SVGs (normal + pressed).

    python import_pictures.py FILE_OR_FOLDER... --bank VFD01_Stitch --project DirectDrop
    python import_pictures.py ...\\svg_out\\<screen>\\elements --match "E62_*" --bank VFD01_Stitch --project DirectDrop
    python import_pictures.py ... --overwrite        # replace pictures already in the bank (default: keep them)
    python import_pictures.py ... --dry-run          # list the files; click nothing
    python import_pictures.py svg_out\<screen>\elements svg_out --list svg_out\<screen>\<screen>_pictures.txt --bank Conveyor02
                         # exactly the files stitch2table listed, in that order (= the bank's tile order),
                         # each found in the folders given

The bank is created if it doesn't exist. Folders give their *.svg/*.png/*.bmp/*.jpg/*.gif/*.emf/*.ico files
(--match narrows that, e.g. "E6*_btn-*"). Each file is imported with the Picture Bank's Import Picture Data
button by its full path. DIAScreen asks "The picture exists already. Do you want to overwrite it?" for a name
that's already in the bank: the answer is No, or Yes with --overwrite. Any other message stops the run.
The Picture Bank window is left open. Click another window to pause it (it stops before its next file).
"""
import argparse
import ctypes
import fnmatch
import sys
import time
from pathlib import Path

from pywinauto.keyboard import send_keys

import pace
from pace import wait

KINDS = {".svg", ".png", ".bmp", ".jpg", ".jpeg", ".gif", ".emf", ".ico"}


def files_from(paths, match):
    out = []
    for p in paths:
        p = Path(p).resolve()
        if p.is_dir():
            out += sorted(f for f in p.iterdir() if f.suffix.lower() in KINDS and fnmatch.fnmatch(f.name, match))
        elif p.is_file():
            if p.suffix.lower() not in KINDS:
                sys.exit(f"{p.name}: DIAScreen's Picture Bank takes {', '.join(sorted(KINDS))}")
            out.append(p)
        else:
            sys.exit(f"{p}: not found")
    if not out:
        sys.exit("No picture files to import (check the folder and --match).")
    return out


def files_from_list(listing, folders):
    """The files named in `listing` (one per line, stitch2table's <screen>_pictures.txt), in its order, each
    found in the first of `folders` that has it. Exits naming any it can't find."""
    names = [x.strip() for x in Path(listing).read_text(encoding="utf-8").splitlines() if x.strip()]
    out, missing = [], []
    for n in names:
        hit = next((Path(d).resolve() / n for d in folders if (Path(d) / n).is_file()), None)
        (out if hit else missing).append(hit or n)
    if missing:
        sys.exit(f"Not found in {', '.join(str(d) for d in folders)}: {', '.join(missing)}")
    return out


class PictureBank:
    def __init__(self, main_w):
        self.w = main_w

    def window(self):
        for d in self.w.children(control_type="Window"):
            if d.window_text() == "Picture Bank":
                return d
        return None

    def inner(self, title):
        pb = self.window()
        return [d for d in pb.descendants(control_type="Window") if d.window_text() == title] if pb else []

    def button(self, parent, name, starts=False):
        hits = [b for b in parent.descendants(control_type="Button")
                if (b.window_text().startswith(name) if starts else b.window_text() == name)]
        if not hits:
            sys.exit(f"'{name}' button not found in {parent.window_text()!r}")
        return hits[0]

    def open(self):
        if self.window():
            return
        items = [t for t in self.w.descendants(control_type="TreeItem") if t.window_text() == "Picture Bank"]
        if not items:
            sys.exit("'Picture Bank' isn't in the Project tree (is the Project pane showing?)")
        items[0].iface_scroll_item.ScrollIntoView()
        wait(0.3)
        items[0].double_click_input()
        for _ in range(20):
            wait(0.3)
            if self.window():
                wait(0.8)
                return
        sys.exit("The Picture Bank window didn't open")

    def bank_box(self):
        return [c for c in self.window().descendants(control_type="ComboBox")
                if c.window_text() == "Picture Bank Name"][0]

    def current(self):
        try:
            return self.bank_box().selected_text()
        except Exception:
            return None

    def choose(self, bank):
        """Select `bank` (its folder in the tree), creating it if there's none."""
        if self.current() == bank:
            return "selected"
        pb = self.window()
        hit = [t for t in pb.descendants(control_type="TreeItem") if t.window_text() == bank]
        if hit:
            hit[0].iface_scroll_item.ScrollIntoView()
            wait(0.3)
            hit[0].click_input()
            wait(1.0)
            if self.current() != bank:
                sys.exit(f"Clicked bank '{bank}' but '{self.current()}' is selected; stopped")
            return "selected"
        self.button(pb, "New picture bank").click_input()
        wait(1.0)
        dlg = self.inner("New Picture Bank")
        if not dlg:
            sys.exit("The New Picture Bank dialog didn't open")
        ed = [c for c in dlg[0].descendants(control_type="Edit") if c.window_text() == "Bank"][0]
        ed.click_input()
        wait(0.2)
        send_keys("^a")
        send_keys(bank, with_spaces=True)
        wait(0.3)
        if ed.iface_value.CurrentValue != bank:
            send_keys("{ESC}")
            sys.exit(f"Bank name typed as {ed.iface_value.CurrentValue!r}; cancelled")
        self.button(dlg[0], "OK").click_input()
        wait(1.5)
        msg = self.message()
        if msg:
            sys.exit(f"Creating bank '{bank}': DIAScreen said: {msg}")
        if self.current() != bank:
            sys.exit(f"Created bank '{bank}' but '{self.current()}' is selected; stopped")
        return "created"

    def boxes(self):
        """DIAScreen message boxes: inside the Picture Bank window, or a top-level window of DIAScreen's own
        (both seen, 2026-11-25)."""
        from pywinauto import Desktop
        found = {d.handle: d for d in self.inner("DIAScreen")}
        for x in Desktop(backend="win32").windows(process=self.w.process_id(), visible_only=True):
            if x.class_name() == "#32770" and x.window_text() == "DIAScreen" and x.handle not in found:
                found[x.handle] = Desktop(backend="uia").window(handle=x.handle).wrapper_object()
        return list(found.values())

    def box_text(self, box):
        return " ".join(c.window_text() for c in box.descendants(control_type="Text") if c.window_text())

    def wait_box(self, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self.boxes():
                return self.boxes()
            wait(0.25)
        return []

    def message(self, answer="OK"):
        """Answer a DIAScreen message box; return its text ('' if none)."""
        box = self.boxes()
        if not box:
            return ""
        text = " ".join(c.window_text() for c in box[0].descendants(control_type="Text") if c.window_text())
        names = [b.window_text() for b in box[0].descendants(control_type="Button")]
        self.button(box[0], answer if answer in names else ("OK" if "OK" in names else names[0])).click_input()
        wait(1.0)
        self.refocus()
        return text

    def refocus(self):
        """Closing a DIAScreen dialog or message box hands the foreground to the window below DIAScreen (VS Code,
        seen 2026-11-25): take it back, or the next file's "is DIAScreen still in front?" check pauses the run."""
        pb = self.window()
        if pb is not None:
            from pywinauto.controls.hwndwrapper import HwndWrapper
            HwndWrapper(ctypes.windll.user32.GetAncestor(pb.handle, 2)).set_focus()   # GA_ROOT: Picture Bank
            wait(0.5)

    def import_file(self, f: Path, overwrite: bool):
        """'imported', 'kept' (already there) or 'overwritten'. Exits on anything unexpected."""
        for _ in range(3):                       # a question left from a run that stopped: keep that picture
            box = self.boxes()
            if not box:
                break
            if "exists already" not in self.box_text(box[0]):
                sys.exit(f"A DIAScreen message is open: {self.box_text(box[0])}")
            self.message("No")
        pb = self.window()
        self.button(pb, "Import Picture Data").click_input()
        wait(1.5)
        dlg = self.inner("Import image")
        if not dlg:
            sys.exit("The Import image dialog didn't open")
        dlg = dlg[0]
        ed = [c for c in dlg.descendants(control_type="Edit") if c.window_text().startswith("File name")][0]
        ed.click_input()
        wait(0.2)
        send_keys("^a")
        send_keys(str(f), with_spaces=True)
        wait(0.3)
        if ed.iface_value.CurrentValue != str(f):
            send_keys("{ESC}")
            sys.exit(f"{f.name}: path typed as {ed.iface_value.CurrentValue!r}; cancelled")
        # The first Open click is swallowed (it closes the file-name autocomplete list): click until it closes.
        for _ in range(3):
            if not self.inner("Import image"):
                break
            if ed.iface_value.CurrentValue != str(f):
                sys.exit(f"{f.name}: the file name changed to {ed.iface_value.CurrentValue!r}; stopped")
            self.button(dlg, "Open", starts=True).click_input()
            for _ in range(6):
                wait(0.5)
                if not self.inner("Import image"):
                    break
        if self.inner("Import image"):
            sys.exit(f"{f.name}: the Import image dialog didn't close after Open; stopped")
        # DIAScreen's "exists already" question can take a few seconds to appear: wait for it.
        box = self.wait_box(3.0)
        if not box:
            self.refocus()
            return "imported"
        text = self.box_text(box[0])
        if "exists already" in text:
            self.message("Yes" if overwrite else "No")
            return "overwritten" if overwrite else "kept"
        self.message()
        sys.exit(f"{f.name}: DIAScreen said: {text}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="+", type=Path, help="picture files and/or folders of them")
    ap.add_argument("--bank", required=True, help="Picture Bank name (created if it doesn't exist)")
    ap.add_argument("--project", help="DIAScreen project, when several are open (e.g. DirectDrop)")
    ap.add_argument("--match", default="*", help='file-name pattern for folders, e.g. "E62_*" (default: all)')
    ap.add_argument("--overwrite", action="store_true", help="replace pictures already in the bank")
    ap.add_argument("--dry-run", action="store_true", help="list the files; click nothing")
    ap.add_argument("--list", type=Path, metavar="FILE",
                    help="import exactly the files named in FILE, in its order; paths are the folders to find them in")
    pace.add_argument(ap)
    a = ap.parse_args()
    try:
        pace.set_pace(a.pace)
    except ValueError as ex:
        ap.error(str(ex))

    files = files_from_list(a.list, a.paths) if a.list else files_from(a.paths, a.match)
    for f in files:
        print(f"  {f.name}")
    print(f"{len(files)} file(s) for bank '{a.bank}'")
    if a.dry_run:
        return

    from place_momentary import find_window
    main_w = find_window(a.project).wrapper_object()
    main_w.set_focus()
    wait(0.8)
    pb = PictureBank(main_w)
    pb.open()
    print(f"Bank '{a.bank}': {pb.choose(a.bank)}")
    counts = {}

    def diascreen_in_front():
        """The window in front belongs to this DIAScreen (the Picture Bank is a window of its own)."""
        pid = ctypes.c_ulong()
        ctypes.windll.user32.GetWindowThreadProcessId(ctypes.windll.user32.GetForegroundWindow(), ctypes.byref(pid))
        return pid.value == main_w.process_id()

    def in_front_soon(seconds=2.0):
        """Closing a DIAScreen message box hands focus around for a moment: allow that, not a real switch."""
        end = time.monotonic() + seconds
        while not diascreen_in_front():
            if time.monotonic() > end:
                return False
            wait(0.2)
        return True

    for i, f in enumerate(files, 1):
        if not in_front_soon():
            fg = ctypes.windll.user32.GetForegroundWindow()
            buf = ctypes.create_unicode_buffer(256)
            ctypes.windll.user32.GetWindowTextW(fg, buf, 256)
            sys.exit(f"Paused: DIAScreen is no longer in front (in front: '{buf.value}'). {i - 1} of {len(files)} "
                     "done; rerun to carry on (pictures already imported are kept).")
        if pb.current() != a.bank:
            sys.exit(f"The selected bank changed to '{pb.current()}'; stopped")
        result = pb.import_file(f, a.overwrite)
        counts[result] = counts.get(result, 0) + 1
        print(f"  {i:3d}. {f.name}: {result}")
    print("Done: " + ", ".join(f"{n} {k}" for k, n in counts.items())
          + (" (already in the bank; --overwrite replaces them)" if counts.get("kept") else ""))


if __name__ == "__main__":
    main()
