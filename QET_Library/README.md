# QET_Library

How to make a new PLC element, step by step: [GUIDE.md](GUIDE.md).

Maintains the QElectroTech element library that QET_Automation draws with. It is a separate program so that
library editing stays out of QET_Automation's project-building code. It writes only into the QET user
collection and `QET_Automation\library\catalogue.csv`; it never imports QET_Automation code.

## Commands (run in this folder)

    qetlib plc specs\plc\siemens\s7_1214c_acdcrly.yaml   build, check, install, register one PLC
    qetlib plc all                                        every spec under specs\plc\
    qetlib plc --dry-run <spec>                           build and check only, write nothing
    qetlib io specs\io\delta\as64am10n_a.yaml       the same for I/O cards, breakout boards and cables
    qetlib io all                                         every spec under specs\io\
    qetlib drive all                                      the same for drives (specs\drive\)
    qetlib test                                           run the test suite (pytest)

`qetlib plc` reads `QET_Automation\config.json` for `user_collection` (override with `--config`). For each
spec it: loads and validates the YAML; draws the element (box with named terminals, house style of
QET_Automation's `make_elements.py`, same UUID rule so regenerating keeps wires attached); runs the QET 0.90
element rules (a FAIL means nothing is written); writes
`<user_collection>\10_qet_auto\30_plc\<brand>\<key>.elmt` with `qet_directory` files for the folders; and
adds/replaces its own row (`options` = `src=qetlib`) in `catalogue.csv`, after a backup
`catalogue.csv.bak_<date>_qetlib`. A catalogue row it did not write is never changed. It also writes the PLC
profile `QET_Automation\library\plc_profiles\<key>.yaml` when the spec has a `profile:` section, from it and the pin order
(address style, channels, supply, commons, ports: what `qet expand` wires); a profile it did not write is refused.

## Drive specs (specs\drive\)

Same fields as a PLC spec with `category: drive` and `layout: box`, installed in
`10_qet_auto\40_drives\<brand>`. `catalogue:` may give `letter_code` (T), `default_function`, `device` and
`bridges` (`PE.1-PE.2`). Name the power and RS-485 pins as `qet expand` wires them (R/L1 S/L2 T/L3, U/T1 V/T2
W/T3, PE.1 PE.2, SG+ SG- SGND) and give the maker's printed name as the `label`.

## I/O specs (specs\io\)

Same fields as a PLC spec, plus `category: io` (installed in `10_qet_auto\40_io\<brand>`), `layout: box` or
`mil_card` (MIL cards: blocks with the same `id` are one connector, `w` = left pin column, `e` = right column,
connectors side by side), and `catalogue:` overrides of the row (`letter_code`, `default_function`, `device`).

## Spec files

One YAML per PLC model in `specs\plc\<brand>\<model>.yaml`. Fields: `brand`, `model`, `order_no`, `key`
(element file name and catalogue key), `names` (en/fr/de), `description`, `supply`, `source` (where the
terminal list came from), `unverified` (true until checked against the manual), `blocks` (terminal blocks in
the order printed on the unit: `id`, `edge` n/s/w/e, `pins` with `name`, optional `label` when the printed
text differs, optional `address`). Pin names must be unique in the element: two "L+" become `L+` and `L+.OUT`
with `label: L+`.

## Hand test in QElectroTech

1. `qetlib plc specs\plc\siemens\s7_1214c_acdcrly.yaml`
2. Open QElectroTech. In the element panel open the user collection → QET auto → PLC → Siemens →
   "Siemens S7-1200 CPU 1214C AC/DC/RLY". (If the panel was open already, right-click → reload collection.)
3. Drag it onto a page. Check: the tag text (-A1) above the box, block ids X10 / X11 / X11_AI / X12 / X1,
   terminal names readable, wires snap to the terminals on all four sides.
4. Save the project, close QET, reopen: the element and wires are still there.
5. Compare the terminals with the S7-1200 manual (CPU 1214C AC/DC/RLY wiring diagram) or the unit, and report
   corrections (relay commons 1L/2L and the L1/N/PE supply). Edit the spec, re-run step 1.

A preview without QET: `output\preview_<key>.svg` is written next to each install (open it in a browser).
