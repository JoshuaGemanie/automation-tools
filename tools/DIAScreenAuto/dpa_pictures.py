"""Pictures inside a .dpa, without the DIAScreen GUI (found and proven on Atlantis Silo19_stitch, 2026-12-17).

The decoded text has one `[Picture]` section: `Size=N` then an N-byte blob: "DOP-100IMAGE1.0" (15 bytes) followed by
records, each a 4-byte little-endian length + data. Data is either an encoded SVG ("imgSvg...") or a raw DIB:
40-byte BITMAPINFOHEADER, 32-bit BGRA, bottom-up (byte-for-byte what DIAScreen itself stores for a PNG).
Only pictures that elements use are stored; a picture bank's other pictures are not in the file.
A state points at a record by byte offset into the blob:
    UsePictureCoord=0 / PictureCoordX / PictureCoordY / PictureWidth / PictureHeight / SvgPropCount=0 /
    PictureOffset=<offset> / PIB Name=<bank> / Picture Name=<name> / PictureAlign / TransEffect (1 = black is see-through)
DIAScreen renames banks on save (e.g. SiloPipe -> PicBank01) and keeps the pictures: reuse a bank name already in
the project. Appending records needs no other offset changes; removing one (prune) shifts every later offset.
"""
import re
import struct

from PIL import Image

PIC = re.compile(r"\r\n\[Picture\]\r\nSize=(\d+)\r\n")
HEAD = "DOP-100IMAGE1.0"
OFFSET = re.compile(r"\r\nPictureOffset=(\d+)\r\n")


def _blob(text):
    m = PIC.search(text)
    if not m:
        raise SystemExit("no [Picture] section in this project")
    size = int(m.group(1))
    return m, size, text[m.end():m.end() + size]


def records(text):
    """[(offset, length, kind)] for every record; kind 'svg' or 'dib WxH'."""
    _, size, blob = _blob(text)
    assert blob.startswith(HEAD), "unknown picture blob header"
    out, off = [], len(HEAD)
    while off < size:
        n = struct.unpack("<I", blob[off:off + 4].encode("latin-1"))[0]
        data = blob[off + 4:off + 4 + n]
        if data.startswith("imgSvg"):
            kind = "svg"
        elif data[:4].encode("latin-1") == b"(\x00\x00\x00":
            w, h = struct.unpack("<ii", data[4:12].encode("latin-1"))
            kind = f"dib {w}x{h}"
        else:
            kind = "?"
        out.append((off, n, kind))
        off += 4 + n
    assert off == size, "picture blob walk did not end at Size"
    return out


def uses(text):
    """{offset: count} of PictureOffset references (all are before [Picture])."""
    m, _, _ = _blob(text)
    counts = {}
    for o in OFFSET.findall(text[:m.start()]):
        counts[int(o)] = counts.get(int(o), 0) + 1
    return counts


def dib(png):
    """PNG -> (DIB bytes as DIAScreen stores them, width, height)."""
    im = Image.open(png).convert("RGBA")
    w, h = im.size
    px = im.transpose(Image.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
    return struct.pack("<IiiHHIIiiII", 40, w, h, 1, 32, 0, len(px), 0, 0, 0, 0) + px, w, h


def add_picture(text, png):
    """Append a PNG as a new record. Returns (new text, offset, w, h)."""
    m, size, blob = _blob(text)
    data, w, h = dib(png)
    off = len(blob)
    blob += (struct.pack("<I", len(data)) + data).decode("latin-1")
    return text[:m.start()] + f"\r\n[Picture]\r\nSize={len(blob)}\r\n" + blob + text[m.end() + size:], off, w, h


def set_state_picture(state, off, w, h, bank, name, x, y, transparent):
    """Point one [State] block at a picture record (replaces any picture it had)."""
    keys = (f"PictureCoordX={x}\r\nPictureCoordY={y}\r\nPictureWidth={w}\r\nPictureHeight={h}\r\nSvgPropCount=0\r\n"
            f"PictureOffset={off}\r\nPIB Name={bank}\r\nPicture Name={name}\r\n")
    state, k = re.subn(r"(\r\nUsePictureCoord=\d\r\n).*?(PictureAlign=)", lambda q: q.group(1) + keys + q.group(2),
                       state, count=1, flags=re.S)
    if k != 1:
        raise SystemExit("state has no UsePictureCoord/PictureAlign keys")
    return re.sub(r"\r\nTransEffect=\d\r\n", f"\r\nTransEffect={1 if transparent else 0}\r\n", state, count=1)


def any_bank(text):
    m = re.search(r"\r\nPIB Name=([^\r\n]+)\r\n", text)
    return m.group(1) if m else None


def prune(text):
    """Drop records no element uses and remap every PictureOffset. Returns (new text, kept, dropped)."""
    m, size, blob = _blob(text)
    used = uses(text)
    new, remap = [blob[:len(HEAD)]], {}
    pos = len(HEAD)
    for off, n, _ in records(text):
        if off in used:
            remap[off] = pos
            new.append(blob[off:off + 4 + n])
            pos += 4 + n
    missing = set(used) - set(remap)
    if missing:
        raise SystemExit(f"PictureOffset values that are not records: {sorted(missing)}")
    nb = "".join(new)
    head = OFFSET.sub(lambda q: f"\r\nPictureOffset={remap[int(q.group(1))]}\r\n", text[:m.start()])
    dropped = len(records(text)) - len(remap)
    return head + f"\r\n[Picture]\r\nSize={len(nb)}\r\n" + nb + text[m.end() + size:], len(remap), dropped
