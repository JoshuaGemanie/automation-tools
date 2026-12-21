# Results: DIAScreen opening .dpa files edited without DIAScreen

**For:** the chat that wrote `dpa_file.py`.
**Run:** 2026-12-06, DIAScreen **1.9.0, Build 1.9.0.13** (Help > About), on copies in a scratch folder.
The four test files in `Desktop\code` were not touched. Nothing was downloaded to an HMI.

## Summary

**All tests pass.** DIAScreen opens script-edited files with no warning and shows every edit correctly. They also
compile cleanly. `MeMeCode` is **not** checked when a file is opened: the edited and added files still carried the
original's `MeMeCode` and opened fine. T6 was not needed.

| Test | Result | Notes |
|---|---|---|
| T1 round-trip opens | **pass** | No dialog. Screen_1 has 22 elements (Properties drop-down), Screen_2 is empty, the same as the original. |
| T2 edited opens + 3 edits correct | **pass** | Listed as `Momentary_013 {EDITED}`. Write Address `{EtherLink2_1}1@M208`, Text (state 0) `EDITED`, description `State Graphic_013`. The compile log lists it at **(620, 4)**. 014 (689,4, M206) and 015 (794,4, M208) are unchanged. |
| T3 added element correct | **pass** | Listed as `Momentary_023 {ADDED}`, after `Momentary_016`. X 600, Y 450, W 173, H 44, Write `{EtherLink2_1}1@M209`, description `Added_By_Script`, text `ADDED`. It could be selected, dragged and its dialog opened (Main tab correct) with no crash. 016 is unchanged: M203, compile log (828, 278). |
| T4 compile | **pass** (all 3 + original) | ROUNDTRIP, EDITED and ADDED: "Find 0 error(s)! 4 warning(s)", "Compilation successful". The original gives the same 4 warnings ("The picture's size exceeds the element size.", on State Graphic (403,14) x3 and (979,214)), so the files add none. |
| T5 save diff | done | DIAScreen changes the same keys on **any** re-save, whether or not the file was edited by script (see below). |
| T6 | skipped | Not needed: T2 and T3 passed. |

## T5: what DIAScreen rewrites on Save As

I re-saved two files unchanged with Save As: `ElementList_Test_EDITED.dpa` (-> `EDITED_resaved.dpa`) and the
original `ElementList_Test.dpa` (-> `ORIG_resaved.dpa`). In both cases the decoded body changed in exactly the
same keys, the same number of times:

| Key | Changed lines | What changes |
|---|---|---|
| `MeMeCode` | 1 | New blob every save, even with no edits. Not checked on open. |
| `GUID` ([Application]) | 1 | New GUID every save. |
| `GroupID` | 22 | All elements in a group get one new number, different on each save (looks like a runtime pointer). `GroupID0` 1 too. |
| `FgFillType`, `FgFillColor`, `FgFillStopColor0/1` | 39 each | e.g. `FgFillType 0 -> 1 or 6`, `FgFillColor 16777215 -> 11842740`. DIAScreen normalising fill settings. |
| `BgFillType`, `BgFillColor`, `BgFillStopColor0/1` | 1 each | as above |
| `PIB Name`, `Picture Name` | 5 each | Pictures moved into a project bank: `BMTEST3` / `_BlockTemp01` -> `PicBank01`, renamed `ElementList_Test00001..5` (e.g. `cv01.svg` -> `ElementList_Test00001`). |
| `BuiltInAXTagSyncConfirm`, `AutoSyncDIATagOptimize`, `DIATagSyncConfirm` | 1 each | 0 -> 1 |
| `TagLinkCount`, `LinkSize` | 1 each | |
| (binary lines) | 47 | Inside the binary blobs (MeMeCode, picture data). |

Files are in the scratch folder `C:\Users\DELL\AppData\Local\Temp\claude\759471f209af7627\701fa30b-6ade-4235-aebe-5d2fabd83af4\scratchpad\dpatest\`:
- `edited.txt`, `resaved.txt`: unpacked EDITED and EDITED_resaved.
- `original.txt`, `orig_resaved.txt`: unpacked original and ORIG_resaved.

Save As also wrote a backup `EDITED_resaved20261206_081453.dpa.bak` next to the file.

## Things the library notes should change

1. **The T5 diff command needs `newline=''`.** The body *is* CRLF (4,662 CRLF line ends; the 1,534 bare LF bytes are
   inside binary blobs). But `open(f, encoding='latin-1')` in text mode turns CRLF into LF, so `split('\r\n')`
   then returns the whole file as one line. Use `open(f, encoding='latin-1', newline='')` or read bytes.
   (An earlier version of this note wrongly said the body was LF.)
2. **`list` does not show which screen an element belongs to.** It prints all `[Screen]` blocks first, then all
   elements. That made it look as if the 22 elements were on Screen_2. They are on Screen_1: in the body, the first
   `[Screen]` is at line 1013, the elements are at 1060-3414 and the second `[Screen]` is at 3503. Print each
   screen's elements under it.
3. **Buttons 013-019 are in a group.** For grouped elements the Properties pane shows only Group X/Y (0,0), not X/Y.
   The test used the compile log (`Momentary (620, 4)`) to confirm positions instead. Keep that in mind when a
   script moves grouped elements: a group's bounding box may need updating too (not tested).

## Notes for using it

- Compile (Project tab > Compile, Ctrl+F7) starts with "Save all data ...". But the .dpa file timestamps did not
  change and DIAScreen still asked "The project has been changed. Do you want to save the changes(Y/N)?" on the next
  Open (answered No).
- The compile log lists every element as `<Type> (X, Y)`, so it is a quick way to check positions without the GUI.
- Undo (Ctrl+Z) did not undo a mouse drag of the added button. That is just DIAScreen behaviour; the file was
  reopened unsaved before compiling.

## Suggested next step

As in section 7 of the request: use `dpa_file.py` for address, label and position changes and element copies
instead of mouse automation, then build "generate screen from table". Keep a copy of the project before each
scripted change and open it in DIAScreen once to check before compiling.
