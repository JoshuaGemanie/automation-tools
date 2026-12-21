import pytest

from delta_mcp import addresses as A


@pytest.mark.parametrize("text,table,offset,dtype", [
    ("M0", A.COIL, 0, "BOOL"),
    ("M216", A.COIL, 216, "BOOL"),
    ("M8191", A.COIL, 0x1FFF, "BOOL"),
    ("SM400", A.COIL, 0x4000 + 400, "BOOL"),
    ("S10", A.COIL, 0x5000 + 10, "BOOL"),
    ("X0.0", A.DISCRETE, 0x6000, "BOOL"),
    ("X1.6", A.DISCRETE, 0x6000 + 16 + 6, "BOOL"),
    ("X63.15", A.DISCRETE, 0x63FF, "BOOL"),
    ("Y2.4", A.COIL, 0xA000 + 32 + 4, "BOOL"),
    ("T4", A.COIL, 0xE004, "BOOL"),
    ("T4:WORD", A.HOLDING, 0xE004, "WORD"),
    ("C3", A.COIL, 0xF003, "BOOL"),
    ("D800", A.HOLDING, 800, "INT"),
    ("D29999", A.HOLDING, 29999, "INT"),
    ("D6:DINT", A.HOLDING, 6, "DINT"),
    ("d10:real", A.HOLDING, 10, "REAL"),
])
def test_parse(text, table, offset, dtype):
    a = A.parse(text)
    assert (a.table, a.offset, a.dtype) == (table, offset, dtype)


def test_d_bit():
    a = A.parse("D800.3")
    assert a.word_bit and a.bit == 3 and a.offset == 800 and a.is_bit


@pytest.mark.parametrize("bad", ["X64.0", "X1.16", "X1", "M8192", "D30000", "D29999:DINT", "Q1", "SR5", "M5.1", "T600", "Y2.4:INT"])
def test_parse_rejects(bad):
    with pytest.raises(A.AddressError):
        A.parse(bad)


def test_type_argument():
    assert A.parse("D6", "DINT").registers == 2
    with pytest.raises(A.AddressError):
        A.parse("D6:INT", "DINT")


@pytest.mark.parametrize("value,dtype", [(-1, "INT"), (65535, "WORD"), (-123456, "DINT"), (4000000000, "DWORD"), (1.5, "REAL")])
def test_roundtrip(value, dtype):
    assert A.decode(A.encode(value, dtype), dtype) == pytest.approx(value)


def test_dint_low_word_first():
    assert A.encode(0x12345678, "DINT") == [0x5678, 0x1234]


def test_encode_range():
    with pytest.raises(A.AddressError):
        A.encode(40000, "INT")
    with pytest.raises(A.AddressError):
        A.encode(2.5, "INT")


def test_to_bool():
    assert A.to_bool("on") is True and A.to_bool("FALSE") is False and A.to_bool(1) is True
    with pytest.raises(A.AddressError):
        A.to_bool("maybe")
