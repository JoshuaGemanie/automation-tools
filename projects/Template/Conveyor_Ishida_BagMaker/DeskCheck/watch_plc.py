"""READ-ONLY watcher of the real bag maker PLC (Update 14). Never writes.
Full change log -> watch_plc.log next to this file; stdout = events only (for Monitor)."""
import os
import sys
import time
from datetime import datetime

from pymodbus.client import ModbusTcpClient
from delta_mcp import addresses as A
from delta_mcp.plc import load_config

H = os.path.dirname(os.path.abspath(__file__))
LOG = open(os.path.join(H, "watch_plc.log"), "a", encoding="utf-8", buffering=1)
NAMES = {
    "Y0.1": "AutoLamp", "D0": "Mode", "D4": "Step", "D5": "FaultCode", "D13": "BMStep", "D48": "Pockets",
    "D49": "FullPockets", "M210": "WaitBM", "M211": "LastFull", "M216": "Empty", "M238": "IdxFault",
    "M241": "BMFault", "M245": "BMResetReady", "M253": "DropMissing", "X1.0": "IshidaReady", "X1.3": "BMHealthy",
    "X1.4": "BMBusy", "X1.5": "Flap", "X1.6": "FrontClear", "Y0.4": "InfeedRun", "Y2.3": "DumpReq",
    "Y2.4": "BMRun",
    # added 2026-12-09 (Ishida drop during Empty): dump step, product call, selector flaps, Empty done
    "D51": "DumpStep", "X1.1": "IshidaCall", "Y1.3": "BMFlapOpen", "Y1.4": "BMFlapClose", "M254": "EmptyDone",
    "D50": "DropTime",
}
cfg = load_config(target="plc")
addrs = [(t, A.parse(t)) for t in NAMES]


def ts():
    return datetime.now().strftime("%H:%M:%S.%f")[:-4]


def event(msg):
    line = f"{ts()} {msg}"
    print(line, flush=True)
    LOG.write("EVENT " + line + "\n")


def read_all(c):
    v = {}
    for t, a in addrs:
        if a.table == A.COIL:
            rr = c.read_coils(a.offset, count=1, device_id=cfg.unit); v[t] = bool(rr.bits[0])
        elif a.table == A.DISCRETE:
            rr = c.read_discrete_inputs(a.offset, count=1, device_id=cfg.unit); v[t] = bool(rr.bits[0])
        else:
            rr = c.read_holding_registers(a.offset, count=a.registers, device_id=cfg.unit)
            v[t] = A.decode(list(rr.registers), a.dtype)
        if rr.isError():
            raise RuntimeError(f"read {t}: {rr}")
    return v


def main():
    c = ModbusTcpClient(cfg.host, port=cfg.port, timeout=cfg.timeout, retries=1)
    if not c.connect():
        sys.exit(f"no connection to {cfg.host}")
    event(f"watching {cfg.host} read-only")
    prev = None
    k = dict(dumps=0, pulses=0, busy_on=0, drops=0, drops_open=0, moves=0)
    since_start = None
    last_sum = time.time()
    while True:
        try:
            v = read_all(c)
        except Exception as e:  # reconnect quietly
            LOG.write(f"{ts()} read error {e}\n"); c.close(); time.sleep(1); c.connect(); continue
        if prev is None:
            event("start state: " + " ".join(f"{NAMES[t]}={v[t]}" for t in NAMES))
            prev = v
        ch = [t for t in NAMES if v[t] != prev[t]]
        if ch:
            LOG.write(ts() + " " + " ".join(f"{NAMES[t]}={v[t]}" for t in ch)
                      + f" | Step={v['D4']} Full={v['D49']}\n")
        rise = lambda t: v[t] and not prev[t]
        fall = lambda t: prev[t] and not v[t]
        if rise("Y2.3"): k["dumps"] += 1
        if rise("X1.4"): k["busy_on"] += 1
        if rise("Y0.4"): k["moves"] += 1
        if fall("X1.6"):
            k["drops"] += 1
            if not v["X1.4"]:
                k["drops_open"] += 1
                event(f"DROP seen on X1.6 while X1.4 OFF (jaws open?) Step={v['D4']} Full={v['D49']}")
        if rise("Y2.4"):
            k["pulses"] += 1
            if since_start is not None and since_start < 3:
                since_start += 1
                event(f"BM pulse Y2.4 #{k['pulses']} after {k['dumps']} dumps, {k['moves']} index moves, "
                      f"FullPockets={v['D49']} Empty={v['M216']}")
        if rise("Y0.1"):
            for x in k: k[x] = 0
            since_start = 0
            event(f"LINE START (Auto lamp ON) Mode={v['D0']} Empty={v['M216']} Pockets={v['D48']} Full={v['D49']}")
        if fall("Y0.1"):
            event(f"LINE STOP (Auto lamp OFF) Step={v['D4']} Full={v['D49']} counts {k}")
        for t in ("D0", "M216", "M241", "M245", "M253", "M238", "D5"):
            if v[t] != prev[t]:
                event(f"{NAMES[t]} {prev[t]} -> {v[t]} (Step={v['D4']} Full={v['D49']} X1.4={v['X1.4']})")
        if time.time() - last_sum >= 60 and v["Y0.1"]:
            event(f"summary: {k} Step={v['D4']} Full={v['D49']} Empty={v['M216']}")
            last_sum = time.time()
        prev = v
        time.sleep(0.05)


if __name__ == "__main__":
    main()
