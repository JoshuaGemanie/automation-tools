# Making PLC elements with QET_Library

QET_Library turns one YAML file describing a PLC (its terminal blocks, in the order printed on the unit) into a
QElectroTech element. It also installs the element in your user collection and registers it in QET_Automation's
catalogue, so it can be dragged onto a page or used by `qet expand`.

All commands run in PowerShell from `C:\Users\DELL\QET_Library`.

---

## 1. Quick start: a new PLC in five steps

1. **Copy the template.** Copy the template in section 2 to `specs\plc\<brand>\<model>.yaml`, for example
   `specs\plc\schneider\m221_tm221ce24r.yaml`.
2. **Fill it in from the wiring diagram.** Use the manufacturer's wiring diagram for that exact order number,
   not the family's.
3. **Check it without writing anything:**

       .\qetlib.bat plc --dry-run specs\plc\schneider\m221_tm221ce24r.yaml

   You want `ok <key>: <n> terminals (dry run, nothing written)` and no `FAIL` lines.
4. **Install it:**

       .\qetlib.bat plc specs\plc\schneider\m221_tm221ce24r.yaml

   Then open `output\preview_<key>.svg` in a browser to see the drawing.
5. **Check it in QElectroTech** (section 6). Correct the spec and run step 4 again until it is right.

---

## 2. The spec file

### Template

```yaml
# <Brand> <model>. Terminals checked against <document name / number>.
brand: Schneider                       # folder name comes from this: schneider
model: Modicon M221 TM221CE24R
order_no: TM221CE24R
key: plc_m221_tm221ce24r              # file and catalogue name: lower case, digits, _ only
names:
  en: Schneider Modicon M221 TM221CE24R
  fr: Schneider Modicon M221 TM221CE24R
  de: Schneider Modicon M221 TM221CE24R
description: "M221 CPU, 100-240 VAC supply, 14 DI, 10 DQ relay, Ethernet"
supply: 100-240VAC
source: "Schneider wiring diagram <doc no.>, page <n>"
unverified: true                       # set to false once every terminal is checked against the document
blocks:
  - id: X10                            # the block name printed on the unit
    edge: n                            # n (top), s (bottom), w (left), e (right)
    pins:
      - {name: L}
      - {name: N}
      - {name: PE}
  - id: X11
    edge: n
    pins:
      - {name: COM0}
      - {name: I0, address: "%I0.0"}
      # ...
```

### Fields

| Field | What to write |
|---|---|
| `brand` | The maker. Its lower-case form becomes the folder: `30_plc\<brand>\`. |
| `model`, `order_no` | As on the label. `order_no` goes into the element's manufacturer reference. |
| `key` | The element's file name and catalogue key. Only `a-z`, `0-9` and `_`. Start it with `plc_`. |
| `names` | The element's name in QElectroTech, in English, French and German. Repeat the English name if there is no translation. |
| `description`, `supply` | Shown in the element's properties. |
| `source` | Where the terminal list came from (document, number, page). Write it every time. |
| `unverified` | `true` until you have checked every terminal against the document or the unit. |
| `blocks` | The terminal blocks, in the order printed on the unit (see below). |
| `profile` | Only if QET_Automation should wire this CPU (section 3). |

### Blocks and pins

- **Edge.** Each block goes on one edge of the box: `n`, `s`, `w` or `e`. Blocks on the same edge are drawn in
  spec order, left to right (top to bottom on `w`/`e`). Inputs normally go on `n`, outputs on `s`, ports on `e`.
- **Pin order.** Pins are drawn in the order you list them. Copy the order printed on the terminal strip.
- **Unique names.** `name` is the terminal name, and it must be unique in the whole element. If the unit prints
  the same text twice (two `L+`, two `M`), give the second one another name and put the printed text in `label`:

      - {name: L+}
      - {name: L+.OUT, label: L+}

- **Label.** `label` is the text drawn beside the terminal when it differs from `name` (for example `P1` on the
  PROFINET port named `PN`).
- **Address.** `address` is the channel's PLC address, written the way the PLC software writes it:
  - Siemens: `I0.0`, `Q0.0`; analog `IW64`
  - Delta: `X0.0`, `Y0.0`
  - Leave it out for supply pins, commons and ports.
- **Commons.** In an output block, a pin without an address is a **common**. It serves the outputs listed after
  it, up to the next common. So write each common just before its group, exactly as the unit has it:

      - {name: 1L}
      - {name: DQa.0, address: Q0.0}
      - ...
      - {name: 2L}
      - {name: DQa.5, address: Q0.5}

---

## 3. The `profile:` section (only for CPUs QET_Automation should wire)

You don't need this to place the element by hand. Add it when `qet sheet` / `qet expand` should draw and wire
the CPU. It is used by the QET_Automation branch `plc-profiles`; QET_Automation's main branch ignores the profile
file.

```yaml
profile:
  address_style: siemens          # siemens (I/Q byte.bit, 8 per byte) or delta (X/Y word.bit, 16 per word)
  supply: {L1: L1, N: N, PE: PE}  # rail: CPU terminal. A 24 V CPU: {24V: L+, 0V: M}
  input_commons: {1M: 0V}         # input common terminal: rail. Sinking inputs (sensor switches +24 V): 0V
  ethernet: PN                    # terminal of the Ethernet port, or null
  rs485: null                     # null when the CPU has no RS-485 terminals
```

- **Allowed rails:** `L1`, `N`, `PE`, `24V`, `0V`.
- **What QET_Library adds itself:**
  - the channel lists (from the `address` fields)
  - the relay commons and the outputs each one serves (from the pin order)
  - `cpu_y`, where `qet expand` places the box on the CPU page (centred above the rails)
- **Where it is written:** `QET_Automation\library\plc_profiles\<key>.yaml`. Don't edit that file: edit the spec
  and run `qetlib plc` again.
- **Every terminal named here must be a pin of the element.** Every output must have a common before it in its
  block, or the run stops with a `FAIL`.
- **For the CPU to appear in the PLC sheet's CPU list,** it also needs a part row: add a variant to a family file
  in QET_Automation, as `library\families\plc_siemens.yaml` does for the 1214C. Then run `qet families`.

---

## 4. Commands

| Command | What it does |
|---|---|
| `.\qetlib.bat plc <spec.yaml>` | Builds, checks, installs and registers one PLC (several specs may be given). |
| `.\qetlib.bat plc all` | Does the same for every spec under `specs\plc\`. |
| `.\qetlib.bat plc --dry-run <spec>` | Builds and checks only; writes nothing. |
| `.\qetlib.bat plc --config <path> <spec>` | Uses another `config.json` (default `C:\Users\DELL\QET_Automation\config.json`). |
| `.\qetlib.bat test` | Runs QET_Library's own tests. |

Run them from PowerShell. In Git Bash, `cmd //c qetlib.bat` does not work.

---

## 5. What gets written, and where

| File | Location |
|---|---|
| Element | `%APPDATA%\qet\elements\10_qet_auto\30_plc\<brand>\<key>.elmt`. The folders get their QET names (QET auto → PLC → brand). |
| Catalogue row | `QET_Automation\library\catalogue.csv`, row `<key>`, marked `src=qetlib`. |
| Catalogue backup | `catalogue.csv.bak_<date>_qetlib`, written first. |
| Profile | `QET_Automation\library\plc_profiles\<key>.yaml` (only with a `profile:` section). |
| Preview | `output\preview_<key>.svg`. |

**Safety rules:**
- Nothing is written if any check fails.
- QET_Library never overwrites an element, catalogue row or profile that it did not make itself. It stops with a
  `FAIL` that names the file.
- **Running it again is safe.** The element keeps the same internal IDs, so wires already connected to it in a
  project stay connected after you regenerate it, unless you rename or remove a terminal.

---

## 6. Checking the element in QElectroTech

1. Open QElectroTech. In the element panel open the user collection → **QET auto → PLC → <brand>**. If the panel
   was already open, right-click it and reload the collection.
2. Drag the element onto a page. Check:
   - The tag (`-A1`) is above the box.
   - The block names and terminal names are readable.
   - Wires snap to terminals on every side.
3. Save, close QET, reopen. The element and its wires are still there.
4. Compare every terminal with the wiring diagram. Correct the spec, run `qetlib plc` again, and reload the
   collection in QET.
5. When everything matches, set `unverified: false` and install once more.

---

## 7. Changing or removing an element

- **To change** an element, edit its spec and run `qetlib plc <spec>` again. Renaming a terminal disconnects any
  wire that was on it in existing projects; reconnect it by hand.
- **To remove** an element (there is no command for it), delete these four by hand:
  1. its spec in `specs\plc\<brand>\`
  2. its `.elmt` in the user collection
  3. its row in `QET_Automation\library\catalogue.csv` (a backup is made only when QET_Library writes, so copy
     the file first)
  4. its profile in `QET_Automation\library\plc_profiles\`, if it has one

---

## 8. When it says FAIL

| Message | What to do |
|---|---|
| `missing field(s): ...` | Add the named fields (section 2). |
| `key '...' must be lower-case letters, digits and _ only` | Fix `key`. |
| `block X has unknown edge` | Use `n`, `s`, `w` or `e`. |
| `duplicate pin name ...` | Rename the second pin and give it `label:` with the printed text. |
| `YAML syntax error ...` | Usually a missing space after `:` or an unclosed `{`. Check the line it names. |
| `profile must be a mapping` | Indent the `profile:` fields under it. |
| `Q0.0 has no common before it in block X12` | Put the common pin before its outputs. |
| `profile supply: terminal L9 is not a pin of the element` | The name must match a pin `name` exactly. |
| `address I0.8 (pin ...) does not fit address_style siemens` | Siemens bits go `.0` to `.7`; check the address. |
| `... exists and was not generated / written by QET_Library` | A hand-made file has the same key. Rename your key, or move that file away. |
| `catalogue not found` / `config not found` | Check `QET_Automation\config.json` exists, or pass `--config`. |

The `profile ...`, `has no common` and `does not fit address_style` messages only come from specs with a
`profile:` section; without one, addresses are written as you typed them.

A `WARN` line means the element is written but something deserves a look, for example a terminal off the 10 grid.

---

## 9. Existing specs

| Spec | PLC |
|---|---|
| `specs\plc\siemens\s7_1214c_acdcrly.yaml` | Siemens S7-1200 CPU 1214C AC/DC/RLY (6ES7214-1BG40-0XB0). Verified, with a profile. |

It is a worked example of everything above: two terminal blocks on top (supply, inputs), the relay outputs with
commons 1L/2L on the bottom, and the PROFINET port on the right.
