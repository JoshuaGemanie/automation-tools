"""Delta AS-series device addresses <-> Modbus locations.

Source: Delta AS Series Operation Manual, Appendix B.1 "Device Addresses"
(AS300/AS200). All offsets are 0-based protocol addresses:

    bit devices                      table      hex start   range
    M0~M8191                         coil       0x0000      8192
    SM0~SM4095                       coil       0x4000      4096
    S0~S2047                         coil       0x5000      2048
    X0.0~X63.15                      discrete   0x6000      1024  (read only)
    Y0.0~Y63.15                      coil       0xA000      1024
    T0~T511   (timer done bit)       coil       0xE000       512
    C0~C511   (counter done bit)     coil       0xF000       512
    HC0~HC255 (HC done bit)          coil       0xFC00       256

    word devices
    D0~D29999                        holding    0x0000     30000
    T0~T511   (timer current value)  holding    0xE000       512
    C0~C511   (counter value)        holding    0xF000       512

X/Y bit Xw.b = start + 16*w + b. 32-bit values (DINT/DWORD/REAL) take two
registers, low word first (D6 = low, D7 = high), as Delta stores them.
"""
from __future__ import annotations

import re
import struct
from dataclasses import dataclass

COIL = "coil"
DISCRETE = "discrete"
HOLDING = "holding"

# area -> (table, start, size)  for the bit form
BIT_AREAS = {
    "M": (COIL, 0x0000, 8192),
    "SM": (COIL, 0x4000, 4096),
    "S": (COIL, 0x5000, 2048),
    "X": (DISCRETE, 0x6000, 64),   # size = words, 16 bits each
    "Y": (COIL, 0xA000, 64),
    "T": (COIL, 0xE000, 512),
    "C": (COIL, 0xF000, 512),
    "HC": (COIL, 0xFC00, 256),
}
# area -> (table, start, size) for the word form
WORD_AREAS = {
    "D": (HOLDING, 0x0000, 30000),
    "T": (HOLDING, 0xE000, 512),
    "C": (HOLDING, 0xF000, 512),
}

WORD_TYPES = {"INT": 1, "WORD": 1, "DINT": 2, "DWORD": 2, "REAL": 2}
BIT_TYPE = "BOOL"

_RE = re.compile(r"^(SM|SR|HC|X|Y|M|S|T|C|D)(\d+)(?:\.(\d+))?(?::([A-Za-z]+))?$", re.I)


class AddressError(ValueError):
    pass


@dataclass(frozen=True)
class Address:
    text: str          # canonical device text, e.g. "X1.6", "D800.3", "D6"
    area: str          # X Y M SM S T C HC D
    index: int         # device / word number
    bit: int | None    # bit inside the word (X/Y always, D only for D800.3)
    dtype: str         # BOOL INT WORD DINT DWORD REAL
    table: str         # coil / discrete / holding
    offset: int        # 0-based Modbus address

    @property
    def is_bit(self) -> bool:
        return self.dtype == BIT_TYPE

    @property
    def registers(self) -> int:
        return WORD_TYPES.get(self.dtype, 0)

    @property
    def word_bit(self) -> bool:
        """A bit inside a D register (D800.3): read the word, pick the bit."""
        return self.area == "D" and self.bit is not None

    @property
    def writable_area(self) -> bool:
        return self.area in ("M", "D") and not self.word_bit


def parse(text: str, dtype: str | None = None) -> Address:
    """Parse "X1.6", "M216", "D800", "D800.3", "D6:DINT", "T4", "T4:WORD".

    dtype (or a ":TYPE" suffix) picks the data type. Defaults: BOOL for bit
    devices and D-bits, INT for D, BOOL for T/C (done bit).
    """
    raw = text.strip()
    m = _RE.match(raw)
    if not m:
        raise AddressError(f"'{text}' is not a Delta AS address (examples: X1.6, Y2.4, M216, D800, D800.3, D6:DINT)")
    area, num, bit, suffix = m.group(1).upper(), int(m.group(2)), m.group(3), m.group(4)
    if suffix and dtype and suffix.upper() != dtype.upper():
        raise AddressError(f"'{text}': type given twice ({suffix} and {dtype})")
    dt = (suffix or dtype or "").upper() or None
    bitn = int(bit) if bit is not None else None

    if area == "SR":
        raise AddressError("SR registers are not mapped in this tool (address not confirmed)")

    if area in ("X", "Y"):
        if bitn is None:
            raise AddressError(f"'{text}': give the bit, e.g. {area}{num}.0 (word access to {area} is not supported)")
        _, start, words = BIT_AREAS[area]
        if num >= words or bitn > 15:
            raise AddressError(f"'{text}' out of range ({area}0.0 ~ {area}63.15)")
        if dt not in (None, BIT_TYPE):
            raise AddressError(f"'{text}' is a bit - type must be BOOL")
        table = BIT_AREAS[area][0]
        return Address(f"{area}{num}.{bitn}", area, num, bitn, BIT_TYPE, table, start + 16 * num + bitn)

    if area == "D":
        table, start, size = WORD_AREAS["D"]
        if bitn is not None:
            if bitn > 15:
                raise AddressError(f"'{text}': bit must be 0~15")
            if num >= size:
                raise AddressError(f"'{text}' out of range (D0 ~ D29999)")
            if dt not in (None, BIT_TYPE):
                raise AddressError(f"'{text}' is a bit - type must be BOOL")
            return Address(f"D{num}.{bitn}", "D", num, bitn, BIT_TYPE, HOLDING, start + num)
        dt = dt or "INT"
        if dt not in WORD_TYPES:
            raise AddressError(f"'{text}': type {dt} not supported (INT, WORD, DINT, DWORD, REAL)")
        if num + WORD_TYPES[dt] > size:
            raise AddressError(f"'{text}' out of range (D0 ~ D29999)")
        return Address(f"D{num}", "D", num, None, dt, table, start + num)

    if bitn is not None:
        raise AddressError(f"'{text}': only X, Y and D take a .bit")

    if area in ("T", "C") and dt in ("INT", "WORD"):
        table, start, size = WORD_AREAS[area]
        if num >= size:
            raise AddressError(f"'{text}' out of range ({area}0 ~ {area}{size - 1})")
        return Address(f"{area}{num}", area, num, None, dt, table, start + num)

    if dt not in (None, BIT_TYPE):
        raise AddressError(f"'{text}': {area} is a bit device - type must be BOOL"
                           + (" (use :WORD for the current value)" if area in ("T", "C") else ""))
    table, start, size = BIT_AREAS[area]
    if num >= size:
        raise AddressError(f"'{text}' out of range ({area}0 ~ {area}{size - 1})")
    return Address(f"{area}{num}", area, num, None, BIT_TYPE, table, start + num)


def is_device_name(word: str) -> bool:
    """True for words that look like a Delta device (M216, X1, SM400, T4, D800)."""
    return bool(re.fullmatch(r"(SM|SR|HC|X|Y|M|S|T|C|D)\d+", word, re.I))


# ---------------------------------------------------------------- values

def decode(regs: list[int], dtype: str) -> int | float:
    if dtype == "INT":
        v = regs[0] & 0xFFFF
        return v - 0x10000 if v & 0x8000 else v
    if dtype == "WORD":
        return regs[0] & 0xFFFF
    lo, hi = regs[0] & 0xFFFF, regs[1] & 0xFFFF
    u32 = (hi << 16) | lo
    if dtype == "DWORD":
        return u32
    if dtype == "DINT":
        return u32 - 0x1_0000_0000 if u32 & 0x8000_0000 else u32
    if dtype == "REAL":
        return struct.unpack("<f", struct.pack("<I", u32))[0]
    raise AddressError(f"cannot decode type {dtype}")


def encode(value, dtype: str) -> list[int]:
    if dtype == "REAL":
        u32 = struct.unpack("<I", struct.pack("<f", float(value)))[0]
        return [u32 & 0xFFFF, u32 >> 16]
    if isinstance(value, float) and not value.is_integer():
        raise AddressError(f"{dtype} needs a whole number, got {value}")
    v = int(value)
    limits = {"INT": (-32768, 32767), "WORD": (0, 65535),
              "DINT": (-2**31, 2**31 - 1), "DWORD": (0, 2**32 - 1)}
    lo, hi = limits[dtype]
    if not lo <= v <= hi:
        raise AddressError(f"{v} is out of range for {dtype} ({lo} ~ {hi})")
    if dtype in ("INT", "WORD"):
        return [v & 0xFFFF]
    u32 = v & 0xFFFF_FFFF
    return [u32 & 0xFFFF, u32 >> 16]


def to_bool(value) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    s = str(value).strip().upper()
    if s in ("1", "TRUE", "ON"):
        return True
    if s in ("0", "FALSE", "OFF"):
        return False
    raise AddressError(f"'{value}' is not a BOOL (use TRUE/FALSE, ON/OFF or 1/0)")
