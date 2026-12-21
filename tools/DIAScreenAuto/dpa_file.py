"""Read and write DIAScreen project files (.dpa) without DIAScreen.

File layout (worked out from DIAScreen 1.7 / 1.9 projects, not documented by Delta):

    [optional BMP thumbnail]   'BM' header; newer versions put a 164x96 preview first.
                               Its length = bfOffBits + biSizeImage.
    gzip stream                decompresses to:
        b'Delta-HMI Screen Editor DOP V1010\\t   '   fixed header (37 bytes)
        uint32 little-endian                       length of the body that follows
        body                                       every byte XOR 0x64

The decoded body is INI-like text ('[Section]' + 'Key=Value' lines, CRLF), with
binary blobs (pictures, macros) mixed in. Texts are UTF-16LE: a line 'wXxxLen=N'
is followed by N bytes of UTF-16LE (including a 2-byte NUL) and CRLF.

The body is handled as latin-1 so every byte round-trips unchanged.

CLI:
    python dpa_file.py unpack  project.dpa  body.txt     # decoded body, editable
    python dpa_file.py pack    project.dpa  body.txt  out.dpa   # thumbnail/header from project.dpa
    python dpa_file.py list    project.dpa               # screens and elements
"""
import gzip
import re
import struct
import sys

XOR = 0x64
MAGIC = b"Delta-HMI Screen Editor DOP V"


class Dpa:
    def __init__(self, thumb: bytes, header: bytes, text: str):
        self.thumb = thumb      # BMP preview bytes ('' for old files)
        self.header = header    # 'Delta-HMI Screen Editor DOP V1010\t   '
        self.text = text        # decoded body, latin-1 str (1 char = 1 byte)

    # ---------- load / save ----------
    @classmethod
    def load(cls, path):
        b = open(path, "rb").read()
        thumb = b""
        if b[:2] == b"BM":
            off = struct.unpack("<I", b[10:14])[0] + struct.unpack("<I", b[34:38])[0]
            thumb, b = b[:off], b[off:]
        raw = gzip.decompress(b)
        if not raw.startswith(MAGIC):
            raise ValueError("not a DIAScreen project (header %r)" % raw[:40])
        h = raw.index(b"\t") + 4
        n = struct.unpack("<I", raw[h:h + 4])[0]
        body = raw[h + 4:]
        if n != len(body):
            raise ValueError("length field %d != body %d" % (n, len(body)))
        return cls(thumb, raw[:h], bytes(x ^ XOR for x in body).decode("latin-1"))

    def to_bytes(self):
        body = bytes(x ^ XOR for x in self.text.encode("latin-1"))
        gz = bytearray(gzip.compress(self.header + struct.pack("<I", len(body)) + body, mtime=0))
        gz[8], gz[9] = 0x00, 0x0B   # XFL / OS bytes as DIAScreen writes them
        return self.thumb + bytes(gz)

    def save(self, path):
        open(path, "wb").write(self.to_bytes())

    # ---------- structure ----------
    def blocks(self, name):
        """(start, end) of every '[name]' block, end = start of next section."""
        starts = [m.start() for m in re.finditer(r"^\[%s\]\r\n" % re.escape(name), self.text, re.M)]
        out = []
        for s in starts:
            m = re.compile(r"^\[[^\]\r\n]+\]\r\n", re.M).search(self.text, s + 1)
            out.append((s, m.start() if m else len(self.text)))
        return out

    def elements(self):
        """Every [Element] with its [State] blocks: list of (start, end)."""
        out = []
        for s, _ in self.blocks("Element"):
            m = re.compile(r"^\[(?!State\])[^\]\r\n]+\]\r\n", re.M).search(self.text, s + 1)
            out.append((s, m.start() if m else len(self.text)))
        return out

    def get(self, key, start=0, end=None):
        m = re.compile(r"^%s=([^\r\n]*)" % re.escape(key), re.M).search(self.text, start, end or len(self.text))
        return m.group(1) if m else None

    def set(self, key, value, start=0, end=None):
        """Set the first Key= line between start and end. Returns the length change."""
        rx = re.compile(r"^(%s=)([^\r\n]*)" % re.escape(key), re.M)
        m = rx.search(self.text, start, end or len(self.text))
        if not m:
            raise KeyError(key)
        new = str(value)
        self.text = self.text[:m.start(2)] + new + self.text[m.end(2):]
        return len(new) - len(m.group(2))

    def get_wtext(self, key, start=0, end=None):
        m = re.compile(r"^%s=(\d+)\r\n" % re.escape(key), re.M).search(self.text, start, end or len(self.text))
        if not m:
            return None
        n = int(m.group(1))
        return self.text[m.end():m.end() + n].encode("latin-1").decode("utf-16-le").rstrip("\0")

    def set_wtext(self, key, value, start=0, end=None):
        """Set a UTF-16 text (wXxxLen=N + N bytes). Returns the length change."""
        m = re.compile(r"^%s=(\d+)\r\n" % re.escape(key), re.M).search(self.text, start, end or len(self.text))
        if not m:
            raise KeyError(key)
        old_n = int(m.group(1))
        data = (value + "\0").encode("utf-16-le").decode("latin-1")
        rep = "%s=%d\r\n%s" % (key, len(data), data)
        self.text = self.text[:m.start()] + rep + self.text[m.end() + old_n:]
        return len(rep) - (m.end() + old_n - m.start())

    def replace_address(self, old, new):
        """Swap a PLC address everywhere, e.g. '{EtherLink2_1}1@M207' -> '...@M208'."""
        rx = re.compile(r"(=)%s(?=[\r\n])" % re.escape(old))
        self.text, n = rx.subn(lambda m: m.group(1) + new, self.text)
        return n


def _list(d):
    for s, e in d.blocks("Screen"):
        print("Screen %s  %s" % (d.get("ID", s, e), d.get_wtext("wTextLen", s, e)))
    for i, (s, e) in enumerate(d.elements()):
        g = lambda k: d.get(k, s, e)
        addrs = sorted(set(re.findall(r"^(\w+)=(\{[^}\r\n]+\}[^\r\n]+)", d.text[s:e], re.M)))
        print("  #%-3d type %s/%s  at %s,%s  %sx%s  %s  %s" % (
            i, g("Type"), g("SubType"), g("X"), g("Y"), g("Width"), g("Height"),
            d.get_wtext("wDescTextLen0", s, e), " ".join("%s=%s" % a for a in addrs)))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:] or ["help"]
    if cmd == "unpack":
        open(a[1], "wb").write(Dpa.load(a[0]).text.encode("latin-1"))
    elif cmd == "pack":
        d = Dpa.load(a[0])
        d.text = open(a[1], "rb").read().decode("latin-1")
        d.save(a[2])
    elif cmd == "list":
        _list(Dpa.load(a[0]))
    else:
        print(__doc__)
