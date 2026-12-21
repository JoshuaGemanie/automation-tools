"""Live access to a Delta AS PLC over Modbus TCP.

Configuration (environment variables, set in the MCP server entry):
    DELTA_TARGETS      named PLCs: "sim=127.0.0.1:10002,plc=192.168.1.5:502"
                       (optional station: "plc=192.168.1.5:502/1").
                       Without it: one target "plc" from DELTA_PLC_HOST /
                       DELTA_PLC_PORT / DELTA_PLC_UNIT (192.168.1.5, 502, 1).
    DELTA_DEFAULT_TARGET  target used when a tool gets none (default: first)
    DELTA_PLC_TIMEOUT  seconds                   (default 2)
    DELTA_WRITE_ALLOW_<NAME>  addresses Claude may write on that target, e.g.
                       DELTA_WRITE_ALLOW_SIM="M0-M8191,D0-D29999".
    DELTA_WRITE_ALLOW  fallback for targets without their own list.
                       Empty (default) = read only. Only M bits and whole D
                       registers can ever be written; X, Y, SM, T, C and
                       D-bits never are, whatever the list says.

Address map verified 2026-12-04 against DIADesigner's AS200 simulator running
the Bag Maker program (SM400/401, M, D, D-bits, Y0.0), and X with X1.6 forced
ON: the only X bit on was discrete input 0x6016 = 0x6000 + 16*1 + 6.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import addresses as A

DEFAULT_HOST = "192.168.1.5"


@dataclass
class AllowRange:
    area: str
    lo: int
    hi: int

    def __str__(self) -> str:
        return f"{self.area}{self.lo}" if self.lo == self.hi else f"{self.area}{self.lo}-{self.area}{self.hi}"


@dataclass
class PlcConfig:
    host: str = DEFAULT_HOST
    port: int = 502
    unit: int = 1
    timeout: float = 2.0
    write_allow: list[AllowRange] = field(default_factory=list)
    name: str = "plc"


def parse_allow(spec: str) -> list[AllowRange]:
    out: list[AllowRange] = []
    for part in (p.strip() for p in (spec or "").split(",")):
        if not part:
            continue
        m = re.fullmatch(r"([MD])(\d+)(?:\s*-\s*(?:[MD])?(\d+))?", part, re.I)
        if not m:
            raise ValueError(f"DELTA_WRITE_ALLOW: '{part}' must look like M200-M299 or D10 (only M and D)")
        lo = int(m.group(2))
        hi = int(m.group(3)) if m.group(3) else lo
        if hi < lo:
            lo, hi = hi, lo
        out.append(AllowRange(m.group(1).upper(), lo, hi))
    return out


def load_targets(env=os.environ) -> dict[str, PlcConfig]:
    """All configured PLCs by name, default target first."""
    timeout = float(env.get("DELTA_PLC_TIMEOUT", "2"))

    def allow(name: str) -> list[AllowRange]:
        key = f"DELTA_WRITE_ALLOW_{name.upper()}"
        return parse_allow(env[key] if key in env else env.get("DELTA_WRITE_ALLOW", ""))

    targets: dict[str, PlcConfig] = {}
    spec = env.get("DELTA_TARGETS", "").strip()
    if spec:
        for part in (p.strip() for p in spec.split(",")):
            if not part:
                continue
            m = re.fullmatch(r"([A-Za-z]\w*)\s*=\s*([^:/\s]+)(?::(\d+))?(?:/(\d+))?", part)
            if not m:
                raise ValueError(f"DELTA_TARGETS: '{part}' must look like name=host:port or name=host:port/unit")
            name = m.group(1).lower()
            targets[name] = PlcConfig(host=m.group(2), port=int(m.group(3) or 502), unit=int(m.group(4) or 1),
                                      timeout=timeout, write_allow=allow(name), name=name)
    else:
        targets["plc"] = PlcConfig(host=env.get("DELTA_PLC_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST,
                                   port=int(env.get("DELTA_PLC_PORT", "502")), unit=int(env.get("DELTA_PLC_UNIT", "1")),
                                   timeout=timeout, write_allow=allow("plc"), name="plc")
    default = env.get("DELTA_DEFAULT_TARGET", "").strip().lower()
    if default:
        if default not in targets:
            raise ValueError(f"DELTA_DEFAULT_TARGET '{default}' is not one of {', '.join(targets)}")
        targets = {default: targets[default], **{k: v for k, v in targets.items() if k != default}}
    return targets


def load_config(env=os.environ, target: str | None = None) -> PlcConfig:
    targets = load_targets(env)
    if not target:
        return next(iter(targets.values()))
    try:
        return targets[target.lower()]
    except KeyError:
        raise PlcError(f"No target '{target}'. Configured: {', '.join(targets)}") from None


class PlcError(RuntimeError):
    pass


class Plc:
    def __init__(self, cfg: PlcConfig, client_factory=None):
        self.cfg = cfg
        if client_factory is None:
            from pymodbus.client import ModbusTcpClient
            client_factory = ModbusTcpClient
        self._factory = client_factory

    # ------------------------------------------------------------ helpers
    def _connect(self, host: str | None = None):
        host = host or self.cfg.host
        client = self._factory(host, port=self.cfg.port, timeout=self.cfg.timeout, retries=1)
        if not client.connect():
            client.close()
            raise PlcError(
                f"No Modbus TCP connection to {host}:{self.cfg.port}. Check the PLC is powered, the cable/switch, "
                f"that this PC has an IP in the same subnet (e.g. 192.168.1.x for 192.168.1.5), and that the PLC's "
                f"Ethernet Modbus server is on. Change '{self.cfg.name}' in DELTA_TARGETS if the IP is different "
                f"(the DIADesigner simulator is 127.0.0.1:10002 and must be running).")
        return client

    def _check(self, rr, what: str):
        if rr is None or rr.isError():
            raise PlcError(f"{what}: PLC answered with an error ({rr}). The address may not exist on this CPU/IO.")
        return rr

    def _read_one(self, client, addr: A.Address):
        unit = self.cfg.unit
        if addr.table == A.COIL:
            rr = self._check(client.read_coils(addr.offset, count=1, device_id=unit), addr.text)
            return bool(rr.bits[0])
        if addr.table == A.DISCRETE:
            rr = self._check(client.read_discrete_inputs(addr.offset, count=1, device_id=unit), addr.text)
            return bool(rr.bits[0])
        count = 1 if addr.word_bit else addr.registers
        rr = self._check(client.read_holding_registers(addr.offset, count=count, device_id=unit), addr.text)
        if addr.word_bit:
            return bool((rr.registers[0] >> addr.bit) & 1)
        return A.decode(list(rr.registers), addr.dtype)

    def allowed(self, addr: A.Address) -> bool:
        if not addr.writable_area:
            return False
        last = addr.index + max(addr.registers, 1) - 1
        return any(r.area == addr.area and r.lo <= addr.index and last <= r.hi for r in self.cfg.write_allow)

    # ------------------------------------------------------------ API
    def read(self, items: list[tuple[str, str | None]], host: str | None = None) -> list[dict]:
        """items = [(address, dtype or None)]. One connection, one result per item."""
        parsed: list[tuple[str, A.Address | None, str | None]] = []
        for text, dtype in items:
            try:
                parsed.append((text, A.parse(text, dtype), None))
            except A.AddressError as e:
                parsed.append((text, None, str(e)))
        out: list[dict] = []
        if not any(a for _, a, _ in parsed):
            return [{"address": t, "error": err} for t, _, err in parsed]
        client = self._connect(host)
        try:
            for text, addr, err in parsed:
                if addr is None:
                    out.append({"address": text, "error": err})
                    continue
                try:
                    out.append({"address": addr.text, "type": addr.dtype, "value": self._read_one(client, addr)})
                except PlcError as e:
                    out.append({"address": addr.text, "type": addr.dtype, "error": str(e)})
        finally:
            client.close()
        return out

    def write(self, text: str, value, dtype: str | None = None) -> dict:
        addr = A.parse(text, dtype)
        if not addr.writable_area:
            raise PlcError(f"{addr.text}: writing {addr.area}{' bits of D' if addr.word_bit else ''} is never allowed "
                           f"from here - only M bits and whole D registers.")
        if not self.allowed(addr):
            allow = ", ".join(map(str, self.cfg.write_allow)) or "nothing (read only)"
            raise PlcError(f"{addr.text} is not in the write allow-list ({allow}). "
                           f"Add it to DELTA_WRITE_ALLOW in the MCP server settings if you want Claude to write it.")
        client = self._connect()
        try:
            if addr.is_bit:
                v = A.to_bool(value)
                self._check(client.write_coil(addr.offset, v, device_id=self.cfg.unit), addr.text)
            else:
                regs = A.encode(value, addr.dtype)
                if len(regs) == 1:
                    self._check(client.write_register(addr.offset, regs[0], device_id=self.cfg.unit), addr.text)
                else:
                    self._check(client.write_registers(addr.offset, regs, device_id=self.cfg.unit), addr.text)
            readback = self._read_one(client, addr)
        finally:
            client.close()
        return {"address": addr.text, "type": addr.dtype, "written": value, "read_back": readback,
                "note": "The PLC program may overwrite this value on its next scan."}

    def status(self) -> dict:
        info = {"target": self.cfg.name, "host": self.cfg.host, "port": self.cfg.port, "unit": self.cfg.unit,
                "write_allow": [str(r) for r in self.cfg.write_allow] or "read only"}
        try:
            res = self.read([("SM400", None), ("SM401", None)])
        except PlcError as e:
            info.update(connected=False, error=str(e))
            return info
        vals = {r["address"]: r.get("value", r.get("error")) for r in res}
        info["connected"] = True
        info["SM400 (always ON)"] = vals.get("SM400")
        info["SM401 (always OFF)"] = vals.get("SM401")
        info["address_map_ok"] = vals.get("SM400") is True and vals.get("SM401") is False
        if not info["address_map_ok"]:
            info["warning"] = ("SM400 should read ON and SM401 OFF on an AS PLC in RUN. If not, this device's Modbus "
                               "map differs from the AS manual - don't trust other reads until checked.")
        return info
