# Test request: will DIAScreen open a .dpa project edited without DIAScreen?

**For:** the Claude chat that can drive DIAScreen from Python (the mouse/UIA automation in `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\`).
**From:** a chat that worked out the `.dpa` file format and wrote a read/write library for it. That chat cannot run DIAScreen, so it needs you to do the tests.
**Date:** 2026-12-06

---

## 1. What this is about and why it matters

Today screens are built by driving the DIAScreen GUI with the mouse. That is slow and fragile: zoom changes, dialogs, focus, drop-downs.

We now know how a DIAScreen project file (`.dpa`) is stored inside. That means a script can read and change it directly. If DIAScreen opens such an edited file without complaint, we can:

- bulk-change PLC addresses
- move and resize elements
- set labels
- copy elements
- later, generate whole screens

All of that from plain Python, in seconds, with no GUI.

**One thing is unproven: does DIAScreen accept a file we changed?** The file has no obvious checksum. There is one opaque binary field (`MeMeCode=`) that could be a check value. Only opening the files in DIAScreen will tell. That is your job.

---

## 2. The file format (short version)

The full notes are in the docstring of `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\dpa_file.py`. They were worked out from three real projects:

- `ElementList_Test.dpa`: DIAScreen 6.7.0.13, DOP-300 series, 1024×600
- `test.dpa`: a 1.9 project
- `printer.dpa`: an old 4.00 project, DOP-103WQ

A `.dpa` file is laid out like this:

```
[optional BMP thumbnail]  newer versions only: 'BM' header, 164x96 preview, 47,314 bytes
gzip stream               decompresses to:
    "Delta-HMI Screen Editor DOP V1010\t   "   fixed 37-byte header
    uint32 little-endian                        length of the body
    body                                        every byte XOR 0x64
```

Decoded, the body is INI-like text with CRLF line endings:

- `[Application]`, `[Screen]`, `[Element]`, `[State]`, `[Alarm]`, `[Tag]` … sections, holding `Key=Value` lines.
- Each element is an `[Element]` block followed by its `[State]` blocks. Elements belong to the `[Screen]` block above them.
- Typical element keys: `Type`, `SubType`, `X`, `Y`, `Width`, `Height`, `nPartsID` (unique id, 1..N), `GroupID`, `WriteVar` / `ReadVar` (address, e.g. `{EtherLink2_1}1@M207`).
- Texts are UTF-16LE. A line `wTextLen0=N` (or `wDescTextLen0=N`) is followed by N raw bytes of UTF-16, including a 2-byte NUL, then CRLF. The library keeps N correct.
- Some binary blobs (pictures, macros, `MeMeCode`) sit inside the text. The library treats everything as bytes, so they pass through untouched.

**What was already verified, without DIAScreen:** all three files unpack and repack to a byte-identical decompressed body. The thumbnail is kept as is. Edited files reload in the library with the edits in place.

---

## 3. Files

| File | What it is |
|---|---|
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\dpa_file.py` | The library and CLI (`unpack`, `pack`, `list`) |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\_unsorted\ElementList_Test.dpa` | **Original.** Saved by DIAScreen. Do not modify. |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\_to_delete\ElementList_Test_ROUNDTRIP.dpa` | Test A: unpacked and repacked, **no changes** |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\_to_delete\ElementList_Test_EDITED.dpa` | Test B: three edits to one existing button |
| `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\_to_delete\ElementList_Test_ADDED.dpa` | Test C: one new button added by script |

The project has two screens (Screen_1, Screen_2) and 22 elements. The PLC link is `EtherLink2_1`, a Delta AS series PLC. To see what is in any file:

```
python C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\dpa_file.py list "<file.dpa>"
```

### Exact changes in the test files

**Test B, `ElementList_Test_EDITED.dpa`.** One button on Screen_1: Type 1 / SubType 3, description "State Graphic_013", size 92×38.

| Property | Original | Edited |
|---|---|---|
| X position | 595 | **620** (Y stays 4) |
| Write address | `{EtherLink2_1}1@M207` | **`{EtherLink2_1}1@M208`** |
| State 0 label text | empty | **`EDITED`** (this changes the byte length of the file, so it is the hardest of the three edits) |

The button "State Graphic_015" at 794,4 already used M208 in the original, so two buttons now share M208. That is expected and not an error.

**Test C, `ElementList_Test_ADDED.dpa`.** A copy of button "State Graphic_016" (at 828,278, M203), inserted as a new element on Screen_1:

| Property | Value |
|---|---|
| X, Y | **600, 450** (size 173×44, same as the source) |
| Write address | **`{EtherLink2_1}1@M209`** |
| nPartsID | **23** (originals are 1–22) |
| Description | **`Added_By_Script`** |
| State 0 label | **`ADDED`** |
| GroupID | removed (the source was in a group) |

The original button "State Graphic_016" is unchanged.

---

## 4. Safety rules for the tests

1. **Before taking over the mouse or keyboard, ask the user and wait for a yes.** This is a standing rule of theirs.
2. Copy the four `.dpa` files to a scratch folder first and open the copies. DIAScreen writes backup files next to a project (a `printer~~1.7.0.0514.123955.dpa` was seen), so keep that clutter out of the code folder.
3. Never save over `ElementList_Test.dpa`.
4. When closing a test file, choose **do not save**, unless a step says "Save As".
5. Do not download anything to a real HMI. Compile only.

---

## 5. Tests

Run them in order and record the result of each one.

### T1: round-trip file opens

Open `ElementList_Test_ROUNDTRIP.dpa`.

- **Pass:** it opens with no error or warning dialog and shows two screens and 22 elements, the same as the original. Open the original too and compare one screen side by side if that is easy.
- **Fail:** note the exact dialog text and take a screenshot. If T1 fails, stop: the repack itself is wrong. Report back.

### T2: edited file opens and shows the three edits

Open `ElementList_Test_EDITED.dpa` and go to Screen_1.

- **Pass:**
  - the file opens with no error;
  - the button "State Graphic_013" is at X=620, Y=4;
  - its write address is `M208` on link EtherLink2_1;
  - its state 0 text shows `EDITED`.
  Check these in the element's properties dialog, or wherever your tool reads properties.
- Also check that the neighbouring buttons look normal (State Graphic_014 at 689,4 and State Graphic_015 at 794,4). The edited button now overlaps 014 a little; that is expected.
- **Fail:** dialog text plus screenshot. Note whether it refuses to open, opens with a warning, or opens but the values are wrong or garbled.

### T3: added element appears

Open `ElementList_Test_ADDED.dpa` and go to Screen_1.

- **Pass:**
  - the file opens with no error;
  - a new button is at 600,450, size 173×44, with write address `M209` and text `ADDED`;
  - it appears in the element list (if DIAScreen has one) as `Added_By_Script`.
- Also check:
  - Can you select it, move it and open its properties without a crash?
  - Is "State Graphic_016" still at 828,278 with M203?
- **Fail:** as above.

### T4: compile

For each file that passed T1–T3, run DIAScreen's compile (the same compile your tool already uses).

- **Pass:** it compiles with 0 errors.
- **Record:** the full error or warning list for any failure.

### T5: what DIAScreen changes when it saves (only if T2 passed)

This shows which fields DIAScreen recomputes, for example `MeMeCode` or the thumbnail.

1. With `ElementList_Test_EDITED.dpa` open, change nothing and use **Save As** to save `<scratch>\EDITED_resaved.dpa`.
2. Run:

```
cd C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto
python dpa_file.py unpack "<scratch>\ElementList_Test_EDITED.dpa" "<scratch>\edited.txt"
python dpa_file.py unpack "<scratch>\EDITED_resaved.dpa"         "<scratch>\resaved.txt"
python -c "import difflib,sys;a=open(sys.argv[1],encoding='latin-1').read().split('\r\n');b=open(sys.argv[2],encoding='latin-1').read().split('\r\n');print('\n'.join(list(difflib.unified_diff(a,b,lineterm='',n=0))[:200]))" "<scratch>\edited.txt" "<scratch>\resaved.txt"
```

3. Report the diff. Up to 200 lines is fine. Binary lines may print as junk, so just note which keys changed.

### T6: only if T1 passed but T2 or T3 failed

The likely cause is the `MeMeCode=` blob in `[Application]`, which may be a check value over the content. Try to narrow it down:

1. Make a file with the smallest possible edit: only `X` of one element changed by 1, so the byte length is unchanged.

```python
import sys; sys.path.insert(0, r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto")
from dpa_file import Dpa
d = Dpa.load(r"<scratch>\ElementList_Test.dpa")
s, e = [x for x in d.elements() if d.get("WriteVar", *x) == "{EtherLink2_1}1@M207"][0]
d.set("X", 596, s, e)        # 595 -> 596, same length
d.save(r"<scratch>\T6_x596.dpa")
```

2. Open it. If it fails, content is being checked.
3. Then in DIAScreen, open the original, move that button by 1 pixel and Save As. Unpack the original and the DIAScreen-saved file and diff them, as in T5. Does `MeMeCode` change? That diff is what the format chat needs to work out how the check is calculated.

---

## 6. What to send back

Send the results to the user so they can pass them to the format chat, or write them into `C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto\DPA_FILE_TESTS_RESULTS.md`:

| Test | Result (pass / fail / skipped) | Notes: dialog text, wrong values, compile errors |
|---|---|---|
| T1 round-trip opens | | |
| T2 edited opens + 3 edits correct | | |
| T3 added element correct | | |
| T4 compile | | |
| T5 save diff | | which keys DIAScreen changed |
| T6 (if run) | | |

Also give:

- the DIAScreen version shown in Help/About;
- screenshot paths for any failure.

---

## 7. What happens next, depending on results

| Outcome | Meaning | Next step |
|---|---|---|
| T1–T4 pass | Edited files are accepted | Use `dpa_file.py` for address/label/position changes and element copies instead of mouse automation. Next, build a "generate screen from table" step. |
| T1 passes, T2/T3 fail | DIAScreen checks content (probably `MeMeCode`) | Run T6. The format chat works out the check from the T5/T6 diffs. |
| T1 fails | The repack is wrong | Send the dialog text. The format chat fixes `to_bytes()` (gzip flags, header, length). |
| Opens but values are wrong or garbled | A key or text length was written wrong | Note which property is wrong. That is a library bug, not a DIAScreen refusal. |

---

## 8. Library quick reference (`dpa_file.py`)

```python
from dpa_file import Dpa
d = Dpa.load(path)                 # .thumb (bytes), .header (bytes), .text (decoded body, latin-1 str)
d.blocks("Screen")                 # [(start, end), ...] for each [Screen] section
d.elements()                       # [(start, end), ...] for each [Element] including its [State] blocks
d.get("X", s, e)                   # first Key= value inside a range
d.set("X", 620, s, e)              # set it (indexes after this shift if the length changed: re-read elements())
d.get_wtext("wTextLen0", s, e)     # read a UTF-16 text (first state's label)
d.set_wtext("wTextLen0", "Hi", s, e)
d.replace_address("{EtherLink2_1}1@M207", "{EtherLink2_1}1@M208")   # everywhere; returns count
d.save(path)                       # recompress, length field recomputed, thumbnail kept
```

Notes:

- After any edit that changes the length, call `d.elements()` again before using old `(start, end)` ranges.
- In `wDescTextLen0` and `wTextLen0`, the trailing `0` is the language index. A project with more languages has `...1`, `...2` and so on.
- The thumbnail is not regenerated, so the preview in DIAScreen's open dialog may show the old picture. That is harmless.
