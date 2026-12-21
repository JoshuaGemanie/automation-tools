"""Desk check of FB_IndexConveyor (Updates 16 + 16b + 18): a Python copy of the FB (index steps + the parallel
Ishida dump sequence) and a plant (Ishida, line selector hopper + flap, pockets, bag maker), 10 ms scans.

Run:   python desk_index_conveyor.py          (standard scenarios, ~1 min)
Use:   from desk_index_conveyor import show; show("name", dict(delay=5, bm_bag=1.5))

Keep it in step with FB_IndexConveyor.st: when a step changes in the FB, change class FB.run the same way
(step numbers and variable names follow the FB: step = m_iStep, dstep = m_iDumpStep). Then run this file and
compare with "Expected" below before handing the PLC files over.

Machine timings from watch_plc.log (2026-12-08, real PLC, read-only): move 2.0 s, Ishida request -> READY back
ON 1.0 s, bag maker Y2.4 -> X1.4 ON 2.1 s, X1.4 ON 3.5 s. Live settings then: D40=2 D41=3 D42=50 D50=5.

sim() keywords: N_plc (D48) L (real pockets) T (s simulated) OLD (Update 15 timing) flap_t ish_t ish_prod
drop_ok (X1.6 works) bm_start bm_bag empty_after (dumps) stop (lambda fb, c, pos -> True) stop_s
empty_on_restart settle (D41) droptime (D50) delay (D52) stop_at_dstep
set_on_stop ('count' = the products on the conveyor, or a number: D49 typed during the stop, Update 18)
set_running_at (s: D49 = 3 typed while running - must be ignored)
empty_off_after (Update 21: s after Empty done until the operator switches it off; None = never)
ish_wait ish_wait_at ish_wait_once (Update 20: Ishida waits ish_wait s before READY OFF)
xr_at xr_s (Update 19: X-ray fault from xr_at for xr_s s - Main's infeed hold, i_xRun FALSE except steps 24, 27+).
Results: cycle (s per bag) first_pulse (pockets, s to first Y2.4) and fault counters that must stay 0:
double dblport sel_double fell_through lost_between drop_moving.

Expected (2026-12-09, 90 cases): every case prints "ok" and the last line says "90/90 as expected". normal: cycle=5.64
first_pulse=(11, 29.9); D52 0.5 s: first_pulse=(11, 35.4). Three cases are marked "faults expected": two show
that D41 must cover the flap closing (Update16 doc section 2), one that a Start after a Stop needs Empty first
(pockets are forgotten on Stop, Update 14b). A stop mid-move after X1.4 ON leaves one empty
bag (empty=1), as in Updates 14/15. Add -q to hide the per-case event log.
"""
DT = 0.01
INDEXFIRST = True


class FB:
    def __init__(s):
        s.step = 0; s.dstep = 0; s.fault = False; s.code = 0
        s.dumpSeen = s.dumped = s.dropSeen = s.busySeen = s.deliver = s.checkDrop = s.dropMissing = False
        s.pockets = 0; s.full = 0
        s.reqMem = s.endMem = s.frMem = s.skipMem = False
        s.trl = s.dtrl = False; s.indexFirst = False
        s.pocketsSet = False; s.setCount = 0; s.setPattern = 0     # Update 18
        s.homeMem = False; s.selFull = False; s.setAtSel = False

    def run(s, Run, Home, Flap, Ready, EndS, Req, Skip, Busy, BMReady, N, TDone, DTDone, SelEmptied,
            FaultReset=False, settle=3, pulse=2, tmo=50, droptime=5, OLD=False, delay=0, SetReq=False, SetN=0):
        o = dict(run=False, dump=False, idxdone=False, deliv=False, bmstart=False, drop=False)
        frEdge = FaultReset and not s.frMem; s.frMem = FaultReset
        tw = False; tp = 0; dw = False; dp = 0
        skipEdge = Req and not s.reqMem and s.step in (26, 28); s.reqMem = Req
        if EndS and not s.endMem: s.dropSeen = True
        s.endMem = EndS
        tdone = TDone and s.trl
        dtdone = DTDone and s.dtrl
        pt = pulse if pulse else 1
        endv = 2 ** (N - 1) if 1 <= N <= 15 else 1024
        cnt = N if 1 <= N <= 15 else 11
        if Home or (frEdge and s.fault):
            if not s.homeMem: s.selFull = s.pockets % 2 == 1        # first re-home scan (Update 18)
            if s.dstep == 22 and s.dumpSeen: s.dstep = 23
            if s.fault and s.dstep == 23: s.dstep = 30
            elif s.dstep == 15 or (s.fault and s.dstep == 22): s.dstep = 0
            if INDEXFIRST and 25 <= s.step <= 28:
                s.indexFirst = True
            s.fault = False; s.code = 0; s.step = 0; s.dumped = False; s.dropSeen = False; s.busySeen = False
            s.deliver = False; s.checkDrop = False; s.dropMissing = False
            if s.pocketsSet:                                    # operator's count (Update 18)
                s.pockets = s.setPattern; s.full = s.setCount
                if s.setAtSel: s.indexFirst = True
            else:
                s.pockets = 0; s.full = 0
        s.homeMem = Home
        # SET POCKETS (Update 18) - only while the index isn't running
        if SetReq and not (Run and not Home and not s.fault):
            s.setAtSel = s.selFull if Home else s.pockets % 2 == 1
            s.setCount = max(0, SetN)
            if s.setCount >= cnt:
                s.setCount = cnt; s.setPattern = endv * 2 - 1; s.setAtSel = True
            else:
                s.setPattern = 2 ** s.setCount - 1                  # N in a row from the selector pocket
                if s.setCount == 0: s.setAtSel = False
                elif not s.setAtSel: s.setPattern *= 2              # ... or just past it
            if s.setAtSel: s.indexFirst = True
            s.pocketsSet = True; s.pockets = s.setPattern; s.full = s.setCount
        if SelEmptied: s.dstep = 0
        if Skip and not s.skipMem and not s.pocketsSet: s.pockets = endv * 2 - 1; s.full = cnt
        s.skipMem = Skip
        active = Run and not Home and not s.fault
        if active: s.pocketsSet = False
        if not active and s.dstep == 20: s.dstep = 22
        if s.dstep in (20, 22) and not Ready: s.dumpSeen = True
        if s.step == 28 and Busy: s.busySeen = True
        st0 = s.step; dst0 = s.dstep
        if active:
            # ---------------- index
            if s.step == 0: s.step = 10 if (Flap and not s.indexFirst) else 26; s.indexFirst = False
            elif s.step == 10: s.step = 15
            elif s.step == 15:
                if s.dstep == 30: s.step = 20
                elif Skip and s.dstep == 0: s.step = 25
            elif s.step == 20:
                tw = True; tp = delay
                if tdone or delay == 0: s.step = 24
            elif s.step == 24:
                o['drop'] = True; tw = True; tp = droptime
                if tdone or droptime == 0:
                    o['drop'] = False; s.dstep = 0; s.dumped = True
                    if s.pockets % 2 == 0: s.pockets += 1; s.full += 1
                    s.step = 25
            elif s.step == 25:
                tw = True; tp = settle
                if tdone or settle == 0: s.step = 26
            elif s.step == 26:
                if s.checkDrop: s.dropMissing = not s.dropSeen; s.checkDrop = False
                s.dropSeen = False
                s.deliver = (s.pockets // endv) % 2 == 1
                if not s.deliver or skipEdge: s.step = 30
                elif BMReady and not Busy: s.step = 27
            elif s.step == 27:
                o['bmstart'] = True; s.busySeen = False; s.step = 28
            elif s.step == 28:
                s.dropSeen = False
                if s.busySeen or skipEdge: s.step = 30
                elif tmo > 0:
                    tw = True; tp = tmo
                    if tdone: s.fault = True; s.code = 5
            elif s.step == 30:
                o['run'] = True
                if not Flap: s.step = 40
                elif tmo > 0:
                    tw = True; tp = tmo
                    if tdone: s.fault = True; s.code = 3
            elif s.step == 40:
                o['run'] = True
                if Flap:
                    o['run'] = False
                    if (s.pockets // endv) % 2 == 1 and s.full > 0: s.full -= 1
                    if s.deliver: o['deliv'] = True; s.checkDrop = not Skip
                    s.pockets = (s.pockets % endv) * 2; s.deliver = False
                    o['idxdone'] = s.dumped; s.dumped = False; s.step = 10
                elif tmo > 0:
                    tw = True; tp = tmo
                    if tdone: s.fault = True; s.code = 4
            # ---------------- dump
            if s.dstep == 0:
                allowed = (s.step == 15) if OLD else (s.step == 15 or s.step >= 26)
                if not Skip and allowed: s.dstep = 15
            elif s.dstep == 15:
                if Skip: s.dstep = 0
                elif Ready: s.dumpSeen = False; o['dump'] = True; s.dstep = 20
            elif s.dstep == 20:
                o['dump'] = True; dw = True; dp = pt
                if dtdone: o['dump'] = False; s.dstep = 22
            elif s.dstep == 22:                         # no timeout since Update 20
                if s.dumpSeen: s.dstep = 23             # no timer this scan: 23's 2 s starts fresh
                elif Skip:                              # Update 24: Empty - request ignored, count as held after 2 s
                    dw = True; dp = 20
                    if dtdone: s.dstep = 30
            elif s.dstep == 23:                         # no timeout since Update 20
                if Ready: s.dstep = 30
                elif Skip:                              # Update 23: Empty - READY may never come back
                    dw = True; dp = 20                  # 2.0 s for the started dump to fall, then held
                    if dtdone: s.dstep = 30
            elif s.dstep == 30:
                s.dstep = 30
        if s.dropSeen: s.dropMissing = False
        if s.fault: o['run'] = o['dump'] = o['bmstart'] = o['drop'] = False
        o['trun'] = tw and active and not s.fault and s.step == st0; o['tpre'] = tp; s.trl = o['trun']
        o['dtrun'] = dw and active and not s.fault and s.dstep == dst0; o['dpre'] = dp; s.dtrl = o['dtrun']
        return o


class Timer:
    def __init__(s): s.t = 0; s.on = False
    def tmr(s, preset): s.t += DT; s.on = s.t >= preset * 0.1 - 1e-9
    def off(s): s.t = 0; s.on = False


def sim(N_plc=11, L=11, T=240, OLD=False, flap_t=0.4, ish_t=1.0, ish_prod=0.6, drop_ok=True,
        bm_start=2.1, bm_bag=3.5, ish_wait=0.0, ish_wait_at=0, ish_wait_once=False, ish_stuck_at=None, ish_deaf_at=None, empty_if=None, empty_after=None, stop=None, stop_s=5.0, empty_on_restart=False,
        settle=3, droptime=5, stop_at_dstep=None, delay=0, set_on_stop=None, set_running_at=None, empty_off_after=5.0,
        xr_at=None, xr_s=10.0):
    fb = FB(); tIdx = Timer(); tDump = Timer(); p3 = Timer(); p2 = Timer()
    p3on = False; p3mem = False; p2on = False; p2mem = False
    pos = 0; pitch = 20; tick = 0.0; pockets = 0
    ish = None; ishMem = False; ready = True; hopper = 0; fpos = 0.0
    dropping = 0.0; bm = 0; bmT = 0.0; busyMem = False; sealed = False; pend = 0; bmMem = False
    y_req = False; y_dump = False; y_bm = False; y_drop = False; run = False; busy = False
    c = dict(dumps=0, sel_in=0, sel_double=0, fell_through=0, lost_between=0, drop_moving=0, dblport=0,
             drops=0, drops_idle=0, bags=0, empty=0, double=0, pulses=0, xr_held=0.0,
             dump_done=0, bm_done=0)
    log = []; t = 0.0; first_pulse = None; busy_rises = []; hmiEmpty = False; stopT = None; stopped = False
    armed_empty = empty_after is not None; did_stop = False; did_set = False; did_run_set = False; xrMem = False
    emptyDone = False; doneT = None; dumpMem = False; bmMem2 = False; ishStuck = False; c['empty_done'] = False
    while t < T:
        t += DT
        # ---------------- plant (last scan's outputs)
        # FB_Pulse2 (T10): rising edge of the request -> D40 pulse on Y2.3
        if y_req and not p2mem and not p2on: p2on = True; p2.off()
        p2mem = y_req
        if p2on:
            p2.tmr(2)
            if p2.on: p2on = False; p2.off()
        y_dump = p2on
        # Ishida: Y2.3 edge -> READY OFF after 0.1 s, product at ish_prod, READY ON at ish_t
        if y_dump and not ishMem and ish is None and not (ish_deaf_at is not None and c['dumps'] >= ish_deaf_at): ishStuck = ish_stuck_at is not None and c['dumps'] >= ish_stuck_at; ish = -ish_wait if (c['dumps'] == ish_wait_at if ish_wait_once else c['dumps'] >= ish_wait_at) else 0.0
        ishMem = y_dump
        if ish is not None:
            ish += DT
            if abs(ish - ish_prod) < DT / 2:
                c['dumps'] += 1
                if fpos <= 0.0:
                    if hopper: c['sel_double'] += 1
                    hopper += 1; c['sel_in'] += 1
                else:                                 # flap not shut: falls through
                    c['fell_through'] += 1
                    if run: c['lost_between'] += 1
                    elif pockets % 2: c['dblport'] += 1
                    else: pockets += 1
            if ish >= ish_t and not ishStuck: ish = None   # stuck: out of product, READY stays OFF
        ready = not (ish is not None and ish >= 0.1)
        # line selector flap (BM): open output drives it open, else closed (stopped: valves off, stays)
        if not stopped:
            fpos = min(1.0, fpos + DT / flap_t) if y_drop else max(0.0, fpos - DT / flap_t)
        if fpos >= 0.5 and hopper:
            if run: c['drop_moving'] += 1; c['lost_between'] += hopper
            elif pockets % 2: c['dblport'] += 1
            else: pockets += 1
            hopper = 0
        # conveyor
        tick += DT
        if tick >= 0.1:
            tick -= 0.1
            if run:
                pos = (pos + 1) % pitch
                if pos == pitch // 2:
                    endv = 2 ** (L - 1)
                    dn = (pockets // endv) % 2 == 1; pockets = (pockets % endv) * 2
                    if dn:
                        c['drops'] += 1; pend += 1; dropping = 0.3 if drop_ok else 0
                        if not busy: c['drops_idle'] += 1
        flap = pos < 3
        if dropping > 0: dropping -= DT
        front = not (dropping > 0)
        # bag maker
        edge = y_bm and not bmMem; bmMem = y_bm
        if bm == 0 and edge: bm = 1; bmT = 0
        elif bm == 1:
            bmT += DT
            if bmT >= bm_start: bm = 2; bmT = 0
        elif bm == 2:
            bmT += DT
            if bmT >= bm_bag: bm = 0
        busy = bm == 2
        if busy and not busyMem:
            busy_rises.append(t)
            if sealed:
                if pend == 0: c['empty'] += 1
                elif pend == 1: c['bags'] += 1
                else: c['double'] += 1
            sealed = True; pend = 0
        busyMem = busy
        # ---------------- PLC scan
        if armed_empty and c['dumps'] >= empty_after: hmiEmpty = True; armed_empty = False
        if empty_if is not None and empty_if(fb, c): hmiEmpty = True; empty_if = None   # Update 24
        if stop and not did_stop and stopT is None and stop(fb, c, pos):
            stopT = t; stopped = True; did_stop = True
            log.append(f"STOP {t:.1f}s step {fb.step} dstep {fb.dstep} hopper {hopper} plant {bin(pockets)}")
        if stopped and t - stopT >= stop_s:
            stopped = False; log.append(f"START {t:.1f}s dstep {fb.dstep} hopper {hopper}")
            if empty_on_restart: hmiEmpty = True
        lineRun = not stopped
        setReq = False; setN = 0
        # Update 18: halfway through the stop the operator types D49 (set_on_stop: 'count' = the products
        # really on the conveyor, or a number); set_running_at: a number typed while running (ignored)
        if set_on_stop is not None and stopped and not did_set and t - stopT >= stop_s / 2:
            did_set = True; setReq = True
            setN = bin(pockets).count('1') if set_on_stop == 'count' else set_on_stop
            log.append(f"SET D49={setN} {t:.1f}s plant {bin(pockets)}")
        if set_running_at is not None and not did_run_set and t >= set_running_at:
            did_run_set = True; setReq = True; setN = 3; log.append(f"SET D49=3 while running {t:.1f}s")
        # Update 21: Empty done latches (M254) - no dumps, infeed held, until the operator switches Empty off
        # (empty_off_after s after done; None = never). A D49 count typed clears done (products to bag).
        if not hmiEmpty or setReq:
            emptyDone = False
        emptying = hmiEmpty and lineRun and not emptyDone
        skip = hmiEmpty and (lineRun or emptyDone)
        emptyHold = emptyDone and not (fb.step == 24 or fb.step >= 27)
        c['_done'] = emptyDone
        # Update 19: X-ray fault from xr_at for xr_s - Main holds the infeed (i_xRun FALSE, no re-home) except
        # in the selector drop (24) and from the bag maker pulse on (27, 28, 30, 40): it finishes that index
        xrFault = xr_at is not None and xr_at <= t < xr_at + xr_s
        if xrFault and not xrMem: log.append(f"X-RAY FAULT {t:.1f}s step {fb.step} dstep {fb.dstep}")
        if xrMem and not xrFault: log.append(f"X-RAY RESET {t:.1f}s step {fb.step} dstep {fb.dstep}")
        xrMem = xrFault
        xrHold = xrFault and not (fb.step == 24 or fb.step >= 27)
        if xrHold: c['xr_held'] = round(c['xr_held'] + DT, 2)
        o = fb.run(lineRun and not xrHold and not emptyHold, not lineRun, flap, ready, not front, False, skip, busy, True, N_plc,
                   tIdx.on, tDump.on, False, settle=settle, droptime=droptime, OLD=OLD, delay=delay,
                   SetReq=setReq, SetN=setN)
        if emptying and fb.full == 0:
            emptyDone = True; doneT = t; c['empty_done'] = True; log.append(f"EMPTY done {t:.1f}s plant {bin(pockets)} hopper {hopper}")
        if emptyDone and empty_off_after is not None and t - doneT >= empty_off_after:
            hmiEmpty = False; emptyDone = False; log.append(f"EMPTY switched off by the operator {t:.1f}s")
        if emptyDone and o['dump'] and not dumpMem: c['dump_done'] += 1      # must stay 0
        if emptyDone and o['bmstart'] and not bmMem2: c['bm_done'] += 1     # must stay 0 (an empty bag)
        dumpMem = o['dump']; bmMem2 = o['bmstart']
        if o['trun']: tIdx.tmr(o['tpre'])
        else: tIdx.off()
        if o['dtrun']: tDump.tmr(o['dpre'])
        else: tDump.off()
        if o['bmstart'] and not p3mem: p3on = True; p3.off(); c['pulses'] += 1
        p3mem = o['bmstart']
        if p3on:
            p3.tmr(10)
            if p3.on: p3on = False
        if o['bmstart'] and first_pulse is None: first_pulse = (c['dumps'], round(t, 1))
        y_bm = p3on; y_req = o['dump']; run = o['run'] and lineRun and not xrHold and not emptyHold; y_drop = o['drop'] and lineRun and not xrHold and not emptyHold
        if fb.fault: log.append(f"FAULT {fb.code} at {t:.1f}s"); break
    iv = [b - a for a, b in zip(busy_rises, busy_rises[1:])][-10:]
    c['cycle'] = round(sum(iv) / len(iv), 2) if iv else None
    c['first_pulse'] = first_pulse; c['plant_left'] = bin(pockets).count('1'); c['hopper'] = hopper
    c['fbFull'] = fb.full; c['dropMissing'] = fb.dropMissing; c['fbFault'] = fb.code if fb.fault else 0
    return c, log


KEYS = ['cycle', 'first_pulse', 'dumps', 'drops', 'bags', 'empty', 'double', 'dblport', 'sel_double',
        'fell_through', 'lost_between', 'drop_moving', 'drops_idle', 'plant_left', 'hopper', 'fbFull', 'dropMissing',
        'xr_held', 'fbFault', 'dump_done', 'bm_done']


def show(name, kw):
    c, log = sim(**kw)
    print(f"{name:34s} " + " ".join(f"{k}={c[k]}" for k in KEYS))
    for l in log: print("      ", l)


FAULTS = ['double', 'dblport', 'sel_double', 'fell_through', 'lost_between', 'drop_moving', 'dump_done', 'bm_done']


def stop_at(cond):
    return lambda fb, c, p: c['dumps'] >= 20 and cond(fb, p)


STOPS = [("dstep 23", lambda fb, p: fb.dstep == 23),
         ("dstep 30 step 40", lambda fb, p: fb.dstep == 30 and fb.step == 40),
         ("dstep 20", lambda fb, p: fb.dstep == 20),
         ("step 20 (D52 delay)", lambda fb, p: fb.step == 20),
         ("step 24", lambda fb, p: fb.step == 24),
         ("step 25", lambda fb, p: fb.step == 25),
         ("step 26 dstep 15", lambda fb, p: fb.step == 26 and fb.dstep == 15),
         ("step 15 dstep 30", lambda fb, p: fb.step == 15 and fb.dstep == 30),
         ("mid-move dstep 0/15", lambda fb, p: fb.step == 40 and p == 5 and fb.dstep in (0, 15))]

# (name, sim keywords, faults expected?) - the set checked for Updates 16 and 16b (2026-12-08)
CASES = [("U15 timing (dump only at step 15)", dict(OLD=True), False),
         ("normal", {}, False),
         ("normal D41 0.8 (suggested)", dict(settle=8), False),
         ("D52 0.5 s", dict(delay=5), False),
         ("fast bag maker (1.5 s bag)", dict(bm_bag=1.5), False),
         ("D52 0.5 s fast bag maker", dict(delay=5, bm_bag=1.5), False),
         ("slow Ishida (3 s dump)", dict(ish_t=3.0, ish_prod=2.6), False),
         ("fast Ishida (product 0.3 s)", dict(ish_prod=0.3), False),
         ("Empty after 20 dumps", dict(empty_after=20, T=300), False),
         ("D52 0.5 s Empty after 20", dict(delay=5, empty_after=20, T=300), False),
         ("loading: stop mid-dump during move, Empty",
          dict(stop=lambda fb, c, p: c['dumps'] >= 4 and fb.dstep == 23 and fb.step == 40, empty_on_restart=True, T=300), False),
         # pockets are forgotten on every Stop (Update 14b): a Start without Empty refills a full pocket
         ("stop mid-dump, Start WITHOUT Empty (14b rule)", dict(stop=stop_at(lambda fb, p: fb.dstep == 23), T=300), True),
         ("X1.6 broken", dict(drop_ok=False, T=80), False),
         ("D52 0.5 s X1.6 broken", dict(delay=5, drop_ok=False, T=80), False),
         ("PLC 11, conveyor 12", dict(L=12, T=120), False),
         ("flap 1.0 s, D50 1.0, D41 0.3 (D41 too short)", dict(flap_t=1.0, droptime=10), True),
         ("flap 1.0 s, D50 1.0, D41 0.5", dict(flap_t=1.0, droptime=10, settle=5), False)]
for ft in (0.2, 0.4):
    for nm, cond in STOPS:
        # flap 0.4 s with D41 0.3 s: a stop at dstep 20 lets one dump fall through (D41 too short, section 2)
        bad = ft == 0.4 and nm == "dstep 20"
        kw = dict(stop=stop_at(cond), empty_on_restart=True, T=300, flap_t=ft)
        if "D52" in nm:
            kw["delay"] = 5
        CASES.append((f"flap {ft} stop {nm}, Empty", kw, bad))
CASES.append(("flap 0.4 stop dstep 20, Empty, D41 0.5", dict(stop=stop_at(lambda fb, p: fb.dstep == 20),
              empty_on_restart=True, T=300, flap_t=0.4, settle=5), False))


# Update 18 (2026-12-09): D49 typed by the operator during the stop (the real number of products), Start
# WITHOUT Empty. Same results as with Empty, so the stop needs no Empty when the count is right.
for ft in (0.2, 0.4):
    for nm, cond in STOPS:
        bad = ft == 0.4 and nm == "dstep 20"            # D41 too short, as above
        kw = dict(stop=stop_at(cond), set_on_stop='count', T=300, flap_t=ft)
        if "D52" in nm:
            kw["delay"] = 5
        CASES.append((f"flap {ft} stop {nm}, D49 count", kw, bad))
for n in (2, 4, 6, 9):                                   # stops during initial loading
    for sp, step in (("mid-move", 40), ("step 25", 25), ("step 15", 15)):
        CASES.append((f"loading {n} dumps stop {sp}, D49 count",
                      dict(stop=lambda fb, c, p, n=n, step=step: c['dumps'] >= n and fb.step == step,
                           set_on_stop='count', T=300), False))
CASES.append(("D49 typed while running (ignored)", dict(set_running_at=60, T=240), False))
# a wrong count: full conveyor entered as 0 - the next Ishida dumps go into full pockets
CASES.append(("D49 0 on a full conveyor (operator error)",
              dict(stop=stop_at(lambda fb, p: fb.step == 26), set_on_stop=0, T=300), True))
# Update 19 (2026-12-09): X-ray fault for 10 s at different points of the cycle (running and loading). The
# infeed must hold and resume with no product lost and no empty bag (empty is counted as a fault here).
for at in (60.0, 61.3, 62.1, 63.0, 64.4, 65.2, 66.0, 67.5, 70.9):
    CASES.append((f"X-ray fault 10 s at {at} s (running)", dict(xr_at=at, T=200), False))
# Update 23 (2026-12-09, seen on the machine): Empty switched on while the Ishida is out of product - its READY never
# comes back ON after the last dump, so Empty waited at dump step 23 forever. Now that dump counts as held after 2 s.
for at, kw2 in ((19, {}), (19, dict(delay=5)), (25, dict(flap_t=0.2))):
    CASES.append((f"Ishida out of product at dump {at + 1}, Empty - must finish {kw2}",
                  dict(ish_stuck_at=at, empty_after=at + 1, empty_off_after=None, T=300, **kw2), False))

# Update 24 (2026-12-10, seen on the machine): Ishida finished - it ignores the last request (READY stays ON, no dump),
# Empty switched on while that request waits at dump step 22: Empty stood still (Stop/Start = 1 pocket). Now 2 s -> held.
for at, kw2 in ((19, {}), (19, dict(delay=5)), (25, dict(flap_t=0.2))):
    CASES.append((f"Ishida ignores request after dump {at}, Empty at dump step 22 - must finish {kw2}",
                  dict(ish_deaf_at=at, empty_if=lambda fb, c, at=at: c['dumps'] >= at and fb.dstep == 22,
                       empty_off_after=None, T=300, **kw2), False))

# Update 21 (2026-12-09): Empty done keeps Empty ON - no dumps, infeed held - until the operator switches it off
CASES.append(("Empty done, held 60 s, then switched off", dict(empty_after=20, empty_off_after=60, T=400), False))
CASES.append(("Empty done, never switched off", dict(empty_after=20, empty_off_after=None, T=300), False))
CASES.append(("Empty done, Stop + Start while done",
              dict(empty_after=20, empty_off_after=None, stop=lambda fb, c, p: c.get('_done'), T=300), False))
CASES.append(("Empty done, Stop + Start, then switched off",
              dict(empty_after=20, empty_off_after=40, stop=lambda fb, c, p: c.get('_done'), T=400), False))

# Update 20 (2026-12-09): no Ishida timeout - the FB waits however long the Ishida takes (D42 = 5 s here)
CASES.append(("Ishida waits 60 s per dump after 15 dumps", dict(ish_wait=60, ish_wait_at=15, T=600), False))
CASES.append(("Ishida waits 600 s once (dump 20)", dict(ish_wait=600, ish_wait_at=20, ish_wait_once=True, T=800), False))
CASES.append(("Ishida dump takes 90 s (READY OFF long)", dict(ish_t=90, ish_prod=0.6, T=800), False))
for at in (8.0, 12.5, 17.3):
    CASES.append((f"X-ray fault 10 s at {at} s (loading)", dict(xr_at=at, T=200), False))

if __name__ == "__main__":
    import sys
    quiet = "-q" in sys.argv
    fails = []
    for name, kw, expect_fault in CASES:
        c, log = sim(**kw)
        nf = sum(c[k] for k in FAULTS) + (c['empty'] if (kw.get('xr_at') is not None or 'empty_off_after' in kw) else 0) + (1 if c['fbFault'] else 0) + ((0 if c['empty_done'] and c['plant_left'] == 0 and c['hopper'] == 0 else 1) if 'must finish' in name else 0)
        ok = (nf > 0) == expect_fault
        if not ok:
            fails.append(name)
        print(f"{'ok  ' if ok else 'FAIL'} {name:46s} " + " ".join(f"{k}={c[k]}" for k in KEYS)
              + ("   (faults expected)" if expect_fault else ""))
        if not quiet:
            for l in log:
                print("      ", l)
    print()
    print(f"{len(CASES) - len(fails)}/{len(CASES)} as expected" + (": FAIL " + ", ".join(fails) if fails else ""))
    sys.exit(1 if fails else 0)
