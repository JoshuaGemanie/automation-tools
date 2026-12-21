"""Make a copy of a DIAScreen project (.dpa) whose DIA Tag source is another DIADesigner project.

An HMI bound by DIA Tag name (DIA_TAG@{link}1.Default_Tag_Table.<tag>) keeps a copy of the PLC project's tag file
inside the .dpa ([DIATag] section: DiaTagXmlPath, DiaTagProjectName, size=<bytes> + the XML). DIAScreen resolves the
addresses from that embedded copy when it compiles. Point it at another PLC project (e.g. the sim build, where the
X inputs sit on M400+) and the same screens read the new addresses after Compile All - no rebinding.

Usage (any Python 3 with the DIAScreenAuto folder):
    python dpa_point_tags.py IN.dpa OUT.dpa <PLC project folder or its DiaTag\\<id>.xml> [--name PROJECTNAME]

- OUT must not exist (never overwrites). IN is only read.
- PROJECTNAME defaults to the .diade file name in the PLC folder.
- Then: dpa_cli.py check OUT.dpa <folder with the PLC CSV(s)>, open OUT in DIAScreen, Project > Compile All.
Tested 2026-12-07/08: NewHMI2 -> V13 (SharePoint), V13 sim copy; 376 names resolve, 0 errors / 363 warnings.
"""
import argparse
import glob
import os
import re
import sys

sys.path.insert(0, os.path.expanduser(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto"))
from dpa_file import Dpa  # noqa: E402


def tag_xml(src: str) -> tuple[str, str]:
    """(xml path, project name) from a project folder, a .diade or the xml itself."""
    if src.lower().endswith(".xml"):
        folder = os.path.dirname(os.path.dirname(src))
        xml = src
    else:
        folder = os.path.dirname(src) if src.lower().endswith(".diade") else src
        xmls = [p for p in glob.glob(os.path.join(folder, "DiaTag", "*.xml")) if not p.endswith("DeviceList.xml")]
        if len(xmls) != 1:
            raise SystemExit(f"expected one DiaTag\\<id>.xml in {folder}, found {len(xmls)}")
        xml = xmls[0]
    diade = glob.glob(os.path.join(folder, "*.diade"))
    name = os.path.splitext(os.path.basename(diade[0]))[0] if diade else ""
    return os.path.abspath(xml), name


def point(inp: str, out: str, src: str, name: str | None = None) -> int:
    if os.path.exists(out):
        raise SystemExit(out + " exists - choose a new name")
    xml, guess = tag_xml(src)
    name = name or guess
    if not name:
        raise SystemExit("no .diade next to the tag file: give --name")
    d = Dpa.load(inp)
    t = d.text
    i = t.index("\r\n[DIATag]\r\n")
    j = t.index("\r\n[DeviceTable]\r\n", i)
    sec = t[i:j]
    m = re.search(r"\r\nsize=(\d+)\r\n", sec)
    if not m:
        raise SystemExit("this .dpa has no embedded DIA Tag file (bind it to a PLC project in DIAScreen first)")
    raw = open(xml, "rb").read()
    head = sec[:m.start()]
    head = re.sub(r"DiaTagXmlPath=[^\r\n]*", lambda _: "DiaTagXmlPath=" + xml, head)
    head = re.sub(r"DiaTagProjectName=[^\r\n]*", lambda _: "DiaTagProjectName=" + name, head)
    d.text = t[:i] + head + "\r\nsize=%d\r\n" % len(raw) + raw.decode("latin-1") + t[j:]   # .dpa text = bytes as latin-1
    d.save(out)
    if xml not in Dpa.load(out).text:
        raise SystemExit("written file does not read back")
    print(f"-> {out}\n   tag file {xml} ({len(raw)} bytes), project {name}")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("src"); ap.add_argument("--name")
    a = ap.parse_args()
    sys.exit(point(a.inp, a.out, a.src, a.name))
