"""Live Modbus round-trip against a local pymodbus server laid out like an AS PLC."""
import asyncio
import socket
import threading
import time

import pytest
from pymodbus.datastore import ModbusDeviceContext, ModbusSequentialDataBlock, ModbusServerContext
from pymodbus.server import ModbusTcpServer

from delta_mcp import addresses as A
from delta_mcp.plc import Plc, PlcConfig, PlcError, parse_allow


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def fake_plc():
    # state an AS PLC in RUN would have (list index = Modbus address)
    co, di, hr = [0] * 0xFFFF, [0] * 0xFFFF, [0] * 0xFFFF
    co[A.parse("SM400").offset] = 1
    co[A.parse("M216").offset] = 1
    di[A.parse("X1.6").offset] = 1
    hr[4] = 27                                      # D4 = index step 27
    hr[6:8] = A.encode(-123456, "DINT")             # D6-D7
    hr[800] = 0b1000                                # D800.3 on
    dev = ModbusDeviceContext(co=ModbusSequentialDataBlock(1, co), di=ModbusSequentialDataBlock(1, di),
                              hr=ModbusSequentialDataBlock(1, hr), ir=ModbusSequentialDataBlock(1, [0] * 10))
    ctx = ModbusServerContext(devices=dev, single=True)
    port = _free_port()
    loop = asyncio.new_event_loop()
    holder = {}

    async def run():
        holder["server"] = ModbusTcpServer(ctx, address=("127.0.0.1", port))
        await holder["server"].serve_forever()

    t = threading.Thread(target=lambda: loop.run_until_complete(run()), daemon=True)
    t.start()
    for _ in range(50):
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            break
        except OSError:
            time.sleep(0.1)
    yield port, dev
    asyncio.run_coroutine_threadsafe(holder["server"].shutdown(), loop).result(5)


def plc(port, allow=""):
    return Plc(PlcConfig(host="127.0.0.1", port=port, unit=1, timeout=2, write_allow=parse_allow(allow)))


def test_read(fake_plc):
    port, _ = fake_plc
    res = plc(port).read([(a, None) for a in ("M216", "M217", "X1.6", "X1.5", "D4", "D6:DINT", "D800.3", "D800.2", "bogus")])
    vals = [r.get("value", "ERR") for r in res]
    assert vals == [True, False, True, False, 27, -123456, True, False, "ERR"]


def test_status_checks_sm400(fake_plc):
    port, _ = fake_plc
    st = plc(port).status()
    assert st["connected"] and st["address_map_ok"] and st["write_allow"] == "read only"


def test_write_needs_allow_list(fake_plc):
    port, dev = fake_plc
    with pytest.raises(PlcError, match="allow-list"):
        plc(port).write("M220", "ON")
    out = plc(port, "M200-M299,D20-D30").write("M220", "ON")
    assert out["read_back"] is True
    assert [r["value"] for r in plc(port).read([("M219", None), ("M220", None), ("M221", None)])] == [False, True, False]
    out = plc(port, "D20-D30").write("D20:DINT", 70000)
    assert out["read_back"] == 70000
    with pytest.raises(PlcError, match="allow-list"):
        plc(port, "D20-D30").write("D30:DINT", 1)        # D31 is outside


@pytest.mark.parametrize("addr", ["Y2.4", "X1.6", "SM400", "D800.3", "T4"])
def test_never_writable(fake_plc, addr):
    port, _ = fake_plc
    with pytest.raises(PlcError, match="never allowed"):
        plc(port, "M0-M8191,D0-D29999").write(addr, 1)


def test_no_connection_message():
    p = Plc(PlcConfig(host="127.0.0.1", port=_free_port(), timeout=0.5))
    with pytest.raises(PlcError, match="No Modbus TCP connection"):
        p.read([("M0", None)])


def test_parse_allow():
    assert [str(r) for r in parse_allow("M200-M299, D5, d10-20")] == ["M200-M299", "D5", "D10-D20"]
    with pytest.raises(ValueError):
        parse_allow("Y0-Y5")


# ---------------------------------------------------------------- targets

from delta_mcp.plc import load_config, load_targets  # noqa: E402


def test_targets_from_env():
    env = {"DELTA_TARGETS": "sim=127.0.0.1:10002, plc=192.168.1.5:502/2",
           "DELTA_WRITE_ALLOW_SIM": "M0-M8191,D0-D29999", "DELTA_DEFAULT_TARGET": "plc"}
    t = load_targets(env)
    assert list(t) == ["plc", "sim"]
    assert (t["sim"].host, t["sim"].port, t["sim"].unit) == ("127.0.0.1", 10002, 1)
    assert (t["plc"].port, t["plc"].unit) == (502, 2)
    assert t["plc"].write_allow == [] and [str(r) for r in t["sim"].write_allow] == ["M0-M8191", "D0-D29999"]
    assert load_config(env).name == "plc" and load_config(env, "SIM").name == "sim"
    with pytest.raises(PlcError, match="No target"):
        load_config(env, "nope")


def test_legacy_single_target():
    t = load_targets({"DELTA_PLC_HOST": "10.0.0.9", "DELTA_WRITE_ALLOW": "M5"})
    assert list(t) == ["plc"] and t["plc"].host == "10.0.0.9" and str(t["plc"].write_allow[0]) == "M5"


def _sim_up() -> bool:
    try:
        socket.create_connection(("127.0.0.1", 10002), timeout=0.3).close()
        return True
    except OSError:
        return False


@pytest.mark.skipif(not _sim_up(), reason="DIADesigner AS200 simulator not running on 127.0.0.1:10002")
def test_real_as200_simulator_map():
    """SM400 always ON / SM401 always OFF on a running AS PLC - proves the SM coil base 0x4000."""
    st = Plc(PlcConfig(host="127.0.0.1", port=10002, name="sim")).status()
    assert st["connected"] and st["address_map_ok"], st
