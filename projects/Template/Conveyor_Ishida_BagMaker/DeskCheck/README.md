# DeskCheck: test FB_IndexConveyor changes before they go to the PLC

Moved here on 2026-12-08 from a temporary folder (it was rebuilt by hand for every update before).

| File | What it is |
|---|---|
| `desk_index_conveyor.py` | Python copy of `FB_IndexConveyor.st` (Updates 16 + 16b + 18) and a plant model (Ishida, line selector hopper and flap, pockets, bag maker). 90 standard cases with PASS/FAIL (32 added for Update 18: D49 typed by the operator during a stop; 12 for Update 19: X-ray fault holds the infeed for 10 s, an empty bag counts as a fault there; 3 for Update 20: the Ishida takes 60 s / 600 s / 90 s - no timeout, the FB waits). 4 for Update 21: Empty done stays ON - no dumps (dump_done), no bag maker pulse (bm_done) and no empty bag while done, also over a Stop + Start. 3 for Update 23: Ishida out of product (READY stays OFF) when Empty is switched on - Empty must finish with nothing left on the conveyor or in the selector. An FB fault (fbFault) now counts as a failure in every case. |
| `watch_plc.py` | **Read-only** watcher of the real PLC (Modbus, never writes). Logs every change of the index/dump/bag maker signals to `watch_plc.log`. The machine timings in the model come from this log. |
| `watch_plc.log` | The log from the 2026-12-08 machine runs (11:49-11:53). |

## Run the desk check

```
python desk_index_conveyor.py -q
```

About 5 seconds. Every line should start with `ok`, and the last line should read `93/93 as expected`. Leave out `-q` to see the event log for each case.

One case at a time:

```
python -c "from desk_index_conveyor import show; show('my case', dict(delay=5, settle=8, bm_bag=1.5))"
```

`delay` = D52, `settle` = D41, `droptime` = D50 (all x100 ms); `bm_bag`, `flap_t`, `ish_t` in seconds. The docstring at the top of the file lists all the keywords and what each result column means.

## When the FB changes

1. Make the same change in `class FB` → `run()`. The step numbers match the FB (`step` = `m_iStep`, `dstep` = `m_iDumpStep`).
2. If the change adds a setting, add it as a keyword to `FB.run()` and `sim()`.
3. Add cases for the new behaviour to `CASES` (and to `STOPS` for a new step), then run the check. A case marked `True` is expected to show faults; give it a comment saying why.
4. Write the results into the Update doc (§ Checks), as in `Update16_IshidaDumpDuringIndex.md`.

## Watch the machine

`watch_plc.py` needs the delta-mcp Python, because it reads the PLC address from that config:

```
"%LOCALAPPDATA%\delta-mcp\venv\Scripts\python.exe" watch_plc.py
```

It prints only events, so Claude can follow it with Monitor. The full log goes to `watch_plc.log`. It never writes to the PLC.
