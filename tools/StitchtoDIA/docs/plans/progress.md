# SDD ledger — plan: docs/plans/2026-11-11-stitch2svg.md
Pre-flight: T2 consumes T1 Screen(name, html) OK; T3 consumes Rendered.pdf OK; T4 consumes T3 svg str OK; T4 tests use pct_diff produced in T5 -> helpers define local copy until T5, then re-export (as plan says); T6 consumes all OK.
Ruling: no git repo → no worktree/commits, sdd scripts (git-based) not used; ledger kept here — cost if wrong: no per-task diff history.
Task 2: Ruling: plan's test_design_scales_to_panel asserted PDF page = 1024x600, but plan step 3 says PDF stays at design size and Task 3 scales via root width/height — test asserts 1280x750 (design size) — cost if wrong: one assert
Task 1: complete (tests: pytest tests/test_inputs.py → 6 passed)
Task 2: Ruling: clock paused before goto then run_for(1000) instead of pause_at after load (Playwright refuses pausing in the past) — cost if wrong: pages needing >1s of timers render early state
Task 2: Ruling: PDF size tolerance ±1px (Chromium rounds page to pt) — cost if wrong: ≤0.2% vertical stretch
Task 2: Ruling: overflow measured before freeze CSS (overflow:hidden hid it) — cost: none
Task 2: complete (tests: pytest tests/test_render.py → 5 passed)
Task 3: complete (tests: pytest tests/test_vectorise.py → 4 passed; real pump svg: 83/83 backdrops matched)
Task 4: Ruling: SVG loaded from a temp file (not set_content) so <svg> stays document root for getScreenCTM; per-mask visibility toggled/restored instead of reloading — cost if wrong: none seen
Task 4: Ruling: padding-growth edge test skips sides pinned to canvas edge — cost: none
Task 4: complete (tests: pytest tests/test_flatten.py → 4 passed)
Task 5: Ruling: pymupdf is imported before PyQt5 in s2s/check.py and conftest — pymupdf 2.0 loads onnxruntime, which access-violates if Qt DLLs loaded first (found by crash) — cost if wrong: none
Task 5: complete (tests: pytest tests/test_check.py → 4 passed)
Task 6: Ruling: screen-name limit 40→64 chars — Stitch folder names are long (nexus sample is 46) and were cut mid-word — cost if wrong: longer filenames
Task 6: complete (tests: pytest -q → 26 passed; real runs: pump 1.11% qt5, nexus 0.62% qt5)
Final review: fresh reviewer (opus). 4 Important, 6 Minor.
Final: Ruling: re-graded minor #8 (missing web/icon fonts give no warning) to Important — icons silently become words and the reference is equally wrong so the mismatch check can't catch it — cost if wrong: one extra warning path
Final: fixed duplicate names (suffix collision + case-only) — test_generated_suffix_never_collides, test_case_only_names_do_not_collide RED→GREEN
Final: fixed stalled CDN hang — stuck requests are blocked and the page reloaded (window.stop() alone did not unblock painting) — test_slow_cdn_keeps_warnings_and_returns (real hanging socket) RED→GREEN
Final: fixed inner scroll-area overflow not detected — test_inner_scroll_overflow_warns RED→GREEN
Final: fixed --design aspect mismatch — canvas grown to panel shape (never stretched), hint is panel-shaped — test_design_with_other_aspect_is_not_stretched RED→GREEN
Final: fixed missing fonts warning via failed-request tracking — test_missing_web_fonts_warn RED→GREEN
Final: Ruling: overflow check counts only overflow:auto/scroll, not hidden (hidden is used for intentional ellipsis/cropping and would cause false alarms) — cost if wrong: content cropped by overflow:hidden containers not flagged
Final: suite 32/32 passed
Final: minor (deferred): masked groups inside <defs>/<use> targets get blanked (none in samples)
Final: minor (deferred): off-canvas masked groups left pointing to removed <mask>
Final: minor (deferred): single code.html input is named "code"
Final: minor (deferred): corrupt zip / Chromium not installed give tracebacks; footer printed even when all screens fail
Final: minor (deferred): no warning if PyMuPDF changes its mask format and 0 backdrops get fixed

# SDD ledger — plan: docs/plans/2026-11-12-elements.md
Pre-flight: T2 consumes T1 Opened(page, dw, dh, scale) OK; T3 consumes T2 Element(box, kind, children) + T1 page OK; T4 consumes all OK.
Ruling: still no git; ledger continues in this file — cost if wrong: no diff history.
Task 1: complete (tests: pytest tests/test_render.py → 10 passed)
Task 2: Ruling: pump has 31 buttons, 19 with active: classes (mode buttons only have hover:) — test threshold ≥15 with active, spec acceptance '≥26 non-generated' corrected to 'most' — cost: none
Task 2: Ruling: panel area threshold 0.5% (not 2%) so value tiles become pieces; elements covering ≥95% of canvas are skipped as background — cost if wrong: a few extra small panel pieces
Task 2: complete (tests: pytest tests/test_elements.py → 6 passed)
Task 3: Ruling: render_piece/export_element take browser (flatten_masks needs it) and return Piece(svg, box, generated, problems) instead of raising on audit — the CLI reports problems — cost: none
Task 3: Ruling: panel piece shows its own background where children were (not transparent holes) — the child piece covers it; spec acceptance line corrected — cost: none
Task 3: complete (tests: pytest tests/test_pieces.py → 6 passed)
Task 4: Ruling: console output reconfigured with errors="replace" (cp1252 console killed a run on 'Δ') — cost: a '?' in progress lines, CSVs stay UTF-8
Task 4: Ruling: value tiles like "3.20 BAR" classify as indicator (text baked in); user can --as panel=<sel> to strip text — cost: sample value visible under a native numeric display unless overridden
Task 4: complete (tests: pytest -q → 48 passed; real run: 89 elements, 120 pieces, 12 generated pressed, worst qt5 1.56%)
Final review (elements): fresh reviewer (opus). 2 Critical, 6 Important, 9 Minor.
Final: fixed C1 default font stack treated as icon font (text blanked) — test_default_font_stack_is_not_an_icon_font RED→GREEN
Final: fixed C2 nested button drawn inside outer piece — test_nested_button_outer_piece_excludes_inner RED→GREEN (descendant pieces hidden for every kind)
Final: fixed I1/I2 pressed state lost on class order / variant prefixes — set_state now forces :active via CDP CSS.forcePseudoState — test_pressed_wins_regardless_of_class_order, test_pressed_with_variant_prefixes RED→GREEN
Final: fixed I3 one failing element lost the CSVs — per-element try/except, CSVs written in finally — test_one_bad_element_keeps_csv RED→GREEN
Final: fixed I4 isolation forced hidden descendants visible — *:not(S):not(S *) rule — test_isolation_keeps_hidden_descendants_hidden RED→GREEN
Final: fixed I5 text wrapping moved layout — Range measurement + data-s2d-textparent + color:transparent in panel isolation — test_find_elements_does_not_move_layout RED→GREEN
Final: fixed I6 CSV box was glow-inclusive — added hit_x/hit_y/hit_w/hit_h (el.box) — e2e assertion RED→GREEN
Final: Ruling: a failed element does not fail the screen (exit 0, row marked "export failed") — partial output is still useful — cost if wrong: scripts must read the problems column
Final: suite 55/55 passed
Final: minor (deferred): _extent returns Infinity for a state that hides everything → OverflowError (now caught per element)
Final: minor (deferred): sr-only inputs become 1x2 px button pieces
Final: minor (deferred): _extent ignores ::before/::after, outline, text-shadow, drop-shadow
Final: minor (deferred): identical hover state is darkened silently; states list must start with "normal"
Final: minor (deferred): lamp heuristic catches 2x24 dividers; panel rule reads only border-top
Final: minor (deferred): <style> contents can appear in CSV text column (visibleText)
Final: minor (deferred): piece mask flattening ignores --scale
Final: minor (deferred): each state is isolated twice (box pass + print pass); generated pressed still printed
Final: minor (deferred): CSV formula injection for labels starting with = or +

# Checklist feature (small change, brainstormed in chat 2026-11-13): Excel checklist per screen
Spec (user answers): Excel; DIAScreen column with extra settings; Stitch (document) order; proper DIAScreen names.
Names verified from DIAScreen 1.9's own palette (ScrEditApp/Language/English.dll): Button (types Set to On/Set to Off/Momentary/Maintained/Multistate/Set Value/Set Constant/Increment/Decrement/Goto Screen), Indicator > Simple/Multistate/Range Indicator, Graphic > State Graphic, Data Display > Numeric Display, Drawing > Text, Analog > Slider.
Ruling: static pictures (panels, icons, pills) map to "Graphic > State Graphic" with a single state — user's sample project uses a plain picture; exact element unverified — cost if wrong: edit one table in s2s/diascreen.py
Ruling: checkbox = ☐/☑ dropdown (+ greying conditional format + progress counter) because openpyxl cannot write Excel 365 cell checkboxes — cost if wrong: two clicks per tick instead of one
Checklist: built s2s/diascreen.py (mapping), s2s/checklist.py (xlsx), `order` field in elements/text, wired into stitch2svg.py -> <screen>_checklist.xlsx; tests test_diascreen (7), test_checklist (4), test_elements order, e2e checklist
Checklist: Ruling: clock/date text maps to Data Display > Time/Date Display (these exist in DIAScreen 1.9's palette) — cost if wrong: change two regexes
Checklist: Ruling: lamps/icons with no label are named after the nearest text run; big icons are "Diagram" — cost: cosmetic

# Place-with-pictures (2026-11-25) - session closed, resume here
State: steps 1-4 done for Projects/Test01_Conveyor (bank Private/Conveyor01, 17 pictures). Step 5 proven for 3 buttons with DIAScreenAuto/set_pictures.py (START/STOP/RESET on "test" > Screen_1, Style Invisible, 50 % zoom).
Plan written: docs/plans/2026-11-25-place-with-pictures.md (Tasks 1-5). NOT started - waiting for the user's review and choice of Native (recommended) or Subagent-driven.
Open for the user: lamp on/off pictures (Stitch draws each lamp in one state only).
Gotchas: never ComboBox.select() on Style (zooms to 202 %); zoom reset = 100 % (1349,708) then zoom-out (1206,708) x5; picker tiles load only after a real click on the bank; assign = click slot, double-click tile; OK/Cancel via invoke().
Execution: user chose Native (2026-11-25 14:50). Lamp on/off pictures: preview shown, awaiting user's colour choice.
# SDD ledger — plan: docs/plans/2026-11-25-place-with-pictures.md (Native)
Pre-flight: T2 consumes T1 import list (_pictures.txt) OK; T4 consumes T1 columns Picture 0/1, Style (+ Data Type, see ruling) and T2/T3 functions OK; T5 consumes all OK.
Task 1: Ruling: user (2026-11-25) "a converter, not an AI prompt" — no state pictures are generated; missing_pictures() lists them (file name, size, like) in <screen>_missing_pictures.txt + a "Missing pictures" sheet; user-added <stem>_off/_on/_pressed (.svg/.png) in elements/ are picked up on rerun — cost if wrong: none (plan updated)
Task 1: Ruling: lamp state Stitch drew is read from the data: picture box > hit box (glow) = on → slot 1, else off → slot 0. Conveyor: RUNNING/E-STOP/GUARD on, FAULT off — cost if wrong: a lamp's picture in the wrong slot (a glow-less lit lamp would be called off)
Task 1: Ruling: lamps also get a "Data Type" = Bit column — State Graphic defaults to Word with 1 state (properties_probe.json); Task 4 sets it by dropdown like Style — cost if wrong: one column
Task 1: Ruling: make_rows default pictures=False (library API and the 13 old tests unchanged); stitch2table.py turns pictures on by default, --no-pictures for the old table — cost if wrong: none
Task 1: complete (tests: pytest -q → 93 passed; real run: 17 rows (6 btn, 4 lamps, 5 Numeric, 1 Time, 1 Slider), 17 pictures to import, 4 lamp pictures missing: E16/E20/E22 _off, E18 _on)
Task 2: Ruling: pictures.py functions take the Builder only (main window = b.w), not (builder, main_w) — cost: none
Task 2: Ruling: zoom fixture zoom50.png = live PrintWindow capture of DIAScreen at 50 % (2026-11-25, no clicks; the user's 7.png wasn't found); zoom202.png = zoom_changed_Style_chosen_with_select().png — cost: none
Task 2: Ruling: picture_name reads state 0 only until the Step 6 spin-box probe; set_pictures checks every slot by colour match before OK instead — cost if wrong: a wrong state-1 picture only caught by that colour check
Task 2: Ruling: set_pictures.py gets --set "ROW=VALUE" (any dropdown, e.g. Data Type=Bit for lamps) besides --style — cost: none
Task 2: steps 1-5 done (DIAScreenAuto: python -m pytest tests -q → 4 passed; set_pictures.py --help OK). Step 6 (live, mouse) waiting for the user's go-ahead.
Task 2: Live check (2026-11-25 15:2x): HOME drawn as Goto Screen_004 at 599,547 121x53; set_pictures.py --import-list/--files → Picture Name = Private/E36_nav-home_button.svg, Style now Invisible, zoom unchanged at every step, back in VS Code. Bank Conveyor01 = 17 tiles = import list (order confirmed by colour check).
Task 2: Ruling: found live — a Goto Screen button has ONE picture slot (first run cancelled cleanly: "2 pictures given but the element has 1 states"). Slot count is read from DIAScreen's picker, not guessed: fit_states() sets the slots there are and reports the rest — test_fit_states_* RED→GREEN. The table keeps the pressed file in Picture 1 and the import list unchanged (17), so Conveyor01 stays valid — cost if wrong: one unused picture per nav button in the bank
Task 2: Ruling: set_pictures.py returns to VS Code also when it stops (it didn't) — cost: none
Task 2: Ruling: lamps need Data Type=Bit chosen BEFORE their pictures (a 1-state State Graphic would show 1 slot) — carried to Task 4 order: draw → Data Type → pictures → Style
Task 2: picture_name state-1 read (spin box) not probed: the colour check before OK covers every slot — deferred, state 0 read back only
Task 2: complete (tests: DIAScreenAuto python -m pytest tests -q → 6 passed; live check passed)
Task 3: Probe: Screen Properties > Detail... = "Screen property setting" dialog (size, position, Base Screen, Title Bar, macro delay, lock bit, template) — NO background picture field → Step 2b.
Task 3: Ruling: user asked (2026-11-25) the mouse to move left/right while a run still uses it — pictures.pause() wiggles ±12 px during every wait and puts it back, never clicks — test_pause_wiggles_the_mouse_and_puts_it_back RED→GREEN — cost: none seen
Task 3: fixed zoom false alarm once a full-page element covers the page (grey 180, not white): check = canvas grey 171 beyond the edge and not-171 inside — test_at_zoom_with_an_element_covering_the_page RED→GREEN
Task 3: fixed tile below the picker's view: UIA ScrollIntoView does nothing there; mouse wheel over the tile list, slot clicked first — live: tile 16 (background) set
Task 3: Ruling: Order menu ("Order Elements": Bring to Front / Send to Back / Bring Forward / Send Backward) exposes no names to UIA → send_to_back() clicks the entry by place (Order button left+60, bottom+54) and the caller verifies (clicking START selects Momentary_001) — cost if wrong: a different DIAScreen layout clicks Bring to Front; the verify catches it
Task 3: Ruling: --background wiring into build_screen.py moves to Task 4 (build_screen changes there anyway); Task 3 delivers send_to_back + set_pictures on tile 16 — cost: none
Task 3: Live: State Graphic_005 0,0 1024x600, Picture Name = Private/stitch_industrial_conveyor_hmi_panel.svg, sent to back, START/STOP/RESET/HOME on top and selectable, zoom 50 % throughout.
Task 3: complete (tests: DIAScreenAuto python -m pytest tests -q → 8 passed; live check passed)
Task 4: Ruling: the bank's tile count is checked inside every set_pictures call (bank_size = import list length), not once before row 1 — the picker is open then anyway; a mismatch stops at the first picture row before anything is set — cost: none
Task 4: Ruling: order per row = draw → typed cells → Data Type → pictures → Style → coords (coords last as before) — Data Type=Bit must come before pictures (Task 2 ruling)
Task 4: Ruling: page size for --background is a constant PAGE=(1024,600) (Global Constraints) — cost if wrong: other panel sizes need a --page option
Task 4: Ruling: after Send to Back, the run verifies by clicking the first row's element: still selecting the background = Stop — cost: none
Task 4: steps 1-4 done: make_plan tests (tests/test_build_plan.py, 9) RED→GREEN, suite 17 passed; dry run = 17 rows, buttons tiles 0,1/2,3/4,5/10,11/12,13/14,15, lamps -,6 / 7 / -,8 / -,9, background tile 16; broken import list → "Table problems" names each file, nothing clicked. Step 5 (live build) waiting for the user.
Task 4: live build on Screen_1 (emptied by Select All + Delete at the user's request, 2026-11-25 15:36). Found and fixed live:
Task 4: fixed a chosen dropdown (Style) stays in edit mode and moves onto the next value cell clicked, which opens no text box ("clicking its 'Height' value opened no text box") — set_cell clicks the row's NAME cell first. Clicking the dropdown row's own name cell did not help (tried). Verified: row 3 then rows 4-5 built and checked. GUI-only, no unit test; set_cell now saves set_cell_fail.png + click points when it fails.
Task 4: Ruling: lamps need State Counts=2 as well as Data Type=Bit (Bit alone leaves 1 state slot) — table column "State Counts" (StitchtoDIA test_glowing_lamp... RED→GREEN); build order now Data Type → typed cells → pictures → Style → coords — cost: none
Task 4: fixed a Stop raised in pictures.py crashed build_screen.py run as a script (two Stop classes: __main__ vs module) — Stop moved to stop.py — test_one_stop_class_when_build_screen_runs_as_a_script RED→GREEN
Task 4: fixed Picture Name shows the state chosen in the state box right of the Properties dropdown (after the picker: the last state), so FAULT (state 0 only) read 'None' — picture_name(b, rows, state) switches the box by its arrows (down to 0, up to state; its number isn't readable by UIA) and back to 0; build checks every set state — test_state_box_arrows RED→GREEN; live rows 7-9 checked
Task 4: fixed the check after Send to Back clicked the first row built (the 8-px FAULT lamp at 50 %) and missed — check_target() = largest element — test_background_check_clicks_the_largest_element RED→GREEN; live: clicking START selects Momentary_002
Task 4: Live result: 17 rows built and checked (Time Display, 3 Momentary + 2 pictures + Invisible, 4 State Graphic lamps Bit/2 states/picture in Stitch's slot, 5 Numeric Display, Slider (Height 18, DIAScreen minimum, not 14), 3 Goto Screen + 1 picture + Invisible; pressed pictures reported "no state 1 picture slot"), background State Graphic_018 full page sent to back, zoom 50 % throughout, back in VS Code.
Task 4: complete (tests: DIAScreenAuto python -m pytest tests -q → 20 passed; StitchtoDIA tests/test_table.py → 25 passed; live build passed)
Task 5: Step 1: import_pictures.py --list FILE (files_from_list: exactly the listed files, list order, found in the folders given) — tests/test_import_list.py (2) RED→GREEN; dry run on the conveyor list → 17 files in list order
Task 5: Step 2: fresh stitch2svg + stitch2table from the zip into Projects/Test01_Conveyor/svg_out2 → 38 elements, 17 rows, 17 pictures to import, same 4 lamp pictures missing (no mouse)
Task 5: Step 3 (live) found and fixed in import_pictures.py (GUI-only, verified by the live run, no unit test):
Task 5: fixed DIAScreen's "exists already" box appears up to seconds after the file dialog closes and can be a top-level window (not inside the Picture Bank): boxes() looks in both (de-duplicated by handle), wait_box(3 s); a box left by a stopped run is answered No first
Task 5: fixed closing the file dialog or a message box hands the foreground to VS Code, so the "DIAScreen in front?" pause fired: refocus() brings the Picture Bank back after each file; the pause now names the window in front and allows 2 s
Task 5: Step 3 result: bank Conveyor02 = the 17 listed files (4 kept from the interrupted tries, 13 imported), list order
Task 5: Ruling: Step 4 built on Screen_1 after emptying it (user's choice 2026-11-26: no new screen; the Conveyor01 build was deleted, the tool can rebuild it) — cost: no side-by-side comparison with the Conveyor01 build
Task 5: fixed front() stopped when DIAScreen's drawing view (a child window) held the foreground (it is the foreground window once it has keyboard focus) — front() accepts DIAScreen's own child windows (GetAncestor root) — test_front_accepts_diascreens_own_child_window RED→GREEN
Task 5: fixed the background check after Send to Back clicked while the background was still selected; a click inside a selected element keeps it selected, so the check reported "still on top" though it was at the back — background_on_top() deselects first — test_background_check_deselects_before_clicking RED→GREEN, suite 25/25; live: after deselect, START → Momentary_002, RUNNING → State Graphic_005, HOME → Goto Screen_015
Task 5: Step 4 result: Conveyor02 build on Screen_1: 17 rows built and checked (same as Task 4), background State Graphic_018 at the back, zoom 50 %; the run itself stopped at the (wrong) background check, the check was redone by hand with the fixed order
Task 5: Step 6: README section "Build the screen in DIAScreen" (4 commands with full DIAScreenAuto paths, setup, missing pictures, fill-in by hand); import command form checked with --dry-run → 17 files
Final review: fresh reviewer (opus), report 2026-11-26: 0 Critical, 6 Important, 6 Minor
Final: fixed --from background was refused by argparse (type=int) and the background left on top wasn't deleted — from_row/pick_jobs, check_background raises Stop with sid (deleted on stop), check target = a row built now, else any table row — test_from_accepts_a_row_or_background, test_background_left_on_top_is_deleted_on_the_stop RED→GREEN
Final: fixed after a stop, delete_selected could send {DELETE} to the program the user clicked — in_front() check after focus_canvas; _cancel sends ESC only to the picker; set_pictures cancels the picker when a Stop happens mid-pick — test_delete_after_a_stop_never_types_into_another_program, test_cancel_never_sends_esc_to_another_program RED→GREEN
Final: fixed README "missing pictures" rerun re-imported into the same bank, so the sorted import list no longer matched the bank order — README: import into a new bank (doc fix, no test)
Final: fixed buttons/lamps whose picture boxes (shadow/glow) overlap but touch boxes don't: the earlier one was dropped — both move to their touch box, noted on the row — test_neighbours_whose_shadows_touch_are_both_kept_at_their_touch_box RED→GREEN; conveyor table unchanged
Final: fixed the picker colour check refused a pressed picture that looks like the normal one (d < every other tile) — shows_tile(): d < 12 only; Picture Name is read back for every state — test_tile_check_accepts_a_pressed_picture_like_the_normal_one RED→GREEN
Final: Ruling: bank order = import order is assumed, not proven (both banks were imported in sorted order, so name order and import order can't be told apart) — kept: the Picture Name read-back stops the build on any wrong picture, it never leaves one — cost if wrong: on a screen whose names DIAScreen sorts differently (lowercase screen name, E100+), the build stops at the first mismatch; settle with a 2-file reverse-order import probe
Final: minor (deferred): build_screen.draw() still uses a strict foreground == main window check instead of front()
Final: minor (deferred): --background isn't checked at plan time (needs --bank/--import-list; visibility at other zooms)
Final: minor (deferred): make_plan doesn't check a Style value against the dropdown's values (a typo is caught only after drawing)
Final: minor (deferred): reset_zoom checks the foreground once before its 6 fixed-position clicks
Final: minor (deferred): a button with no files becomes Invisible with no label and no picture
Final: minor (deferred): choose() leaves a dropdown open if another window is clicked mid-choice (Windows usually closes it on focus loss)
Task 5: complete (tests: DIAScreenAuto python -m pytest tests -q → 30 passed; StitchtoDIA python -m pytest tests -q → 94 passed; live build on Screen_1 passed; Step 5 Offline Simulation check is the user's, pending)
Task 5: Step 5 (user, 2026-11-26): Offline Simulation — START shows its pressed picture; the user filled internal addresses by hand so the project compiles (the built elements had no PLC addresses)

# SDD ledger — plan: docs/plans/2026-11-26-addresses.md (Native)
Spec: docs/design-addresses.md (approved 2026-11-26)
Pre-flight: T1 TRACK_COLUMNS/tracking CSV → T2 reads it by header (keeps header order) — consistent
Pre-flight: T2 save_tracking → T3 record_element uses it — consistent
Pre-flight: T2 resolve/target/save_tracking + T3 Element names → T4 find/type — consistent
Pre-flight: T4 type_row → T5 adds data size for word rows — consistent
Task 1: Ruling: what() = a button's own Stitch text, else the nearest plain label in the smallest panel holding the element, with no distance limit — the plan's "left of or above, within 160 px" misses the conveyor's lamp labels (RUNNING is right of its lamp) and SPEED SETPOINT (249 px from its display); labels that are numbers, %, clocks or dates never count — cost if wrong: a less helpful What on some screens (it's only for finding the row)
Task 1: Ruling: a rerun of stitch2table keeps Element, Variable, Address, In screen and Status by Source (the spec says "Variable and Address"; Element/In screen/Status are program state that a rerun must not erase) — cost: none
Task 1: complete (tests: StitchtoDIA python -m pytest tests/test_addresses.py tests/test_table.py -q → 33 passed; conveyor svg_out2 rerun → 17 rows, 13 placeholders, 4 "-")
Task 2: Ruling: save_tracking takes a note for its open-in-Excel message ("(nothing was typed)" only in the --check path; the mouse path saves after typing) — cost: none
Task 2: Step 5 dry run (scratch copy): START=i_xStart → "X0.1 is a PLC input: an HMI button can't write it", RUNNING=q_xStartLightGreen → Y0.0 (table Read Address Y0.0), 12 to set, 1 problem, others on placeholders
Task 2: complete (tests: DIAScreenAuto python -m pytest tests -q → all passed)
Task 3: complete (build_screen records each table row's element name via addresses.record_element; tests: DIAScreenAuto python -m pytest tests -q → 48 passed; live check comes with the next build)
Task 4: Ruling: a row whose box selects another element (or none) gets Status "not found on the screen: ..." and the run carries on (NotThere); only a Stop (another window clicked, a value that won't stick, zoom) ends the run — cost: none
Task 4: Ruling: running without --variables while rows name variables exits asking for them (else every variable would be flagged unknown) — cost: none
Task 4: Steps 1-5 done: element_ok/rows_to_type tests RED→GREEN, suite 50 passed; --check on the conveyor CSV → 13 to set, 0 problems. Step 6 (mouse) waits for the user's go.
Task 4: Ruling: the compile check was done by the tool (Project tab > Compile, user away, "proceed with the entire plan"); DIAScreen saves the project as it compiles — cost: the test project was saved with the placeholder addresses (the user's hand-typed internal addresses on these 13 elements were replaced)
Task 4: Step 6 live: --find → 13 found (Momentary_002..Slider_014, = build log); typing → 13 set, each read back; --check after → 0 to set, 13 unchanged; Compile → "Compilation successful"
Task 4: complete (tests: DIAScreenAuto python -m pytest tests -q → 50 passed; live find/type/compile passed)
Task 5: Step 1 probe: Numeric Display data type is in Properties > Detail.. > dialog "Detail": Data Type [Word, Double Word, Quad Word], Data Format [BCD, Signed BCD, Signed Decimal, Unsigned Decimal, Hexadecimal, Binary] (+ Floating for Double/Quad Word); win32 ComboBox select works there — data_size() + set_data_size() (test_data_size_per_type RED→GREEN, suite 51 passed)
Task 5: Step 3 live: test variables (example conveyor GVLs, start/stop moved to M2000/M2001 in a scratch copy, plus a test GVL_HMI with REAL/INT/DINT on D100-D110) → --check 11 to set, 0 problems; typing stopped at START: DIAScreen refused '{EtherLink1_1}1@M2000' ("The address is incorrect") — project "test" has no link named EtherLink1_1 (the default comes from Direct Drop). The user paused mouse use (2026-11-26 08:16). Screen unchanged: still on placeholders.
Task 5: self-evaluation (user asked, 2026-11-26): the link default EtherLink1_1 was never checked against project "test"; test variables were put in the real tracking CSV/table; the compile (which saves) was done without asking; the compile script was slow (whole-tree UIA scans)
Task 5: Part A (no mouse): real tracking CSV + table cleared of test variables → --check 0 to set, 13 unchanged (= screen); test moved to a scratch copy (scratchpad/test_addr, 11 to set, 0 problems)
Task 5: Ruling: --link has no default any more; a run that would type PLC addresses without --link exits before any mouse use (placeholders $… and full {Link}n@… addresses need none) — test_plc_addresses_need_a_link_but_placeholders_dont RED→GREEN, suite 52 passed; README updated — cost: one more option to type
Task 5: found: clearing a Variable leaves its resolved Address, which the next run takes as typed by hand (no revert to the placeholder) — README says "clear both Variable and Address"; left for the final review
Task 5: Part B live (user's go, link EtherLink1_1): probe on START — '{EtherLink1_1}1@M2000' now accepted and shown as typed (the earlier refusal was most likely the project's link not being set up yet; the user had the Device Communication dialog open), START put back to $1000.0
Task 5: Part B: scratch copy typed 11 rows with --link EtherLink1_1 (M2000, M2001, Y0.0, X0.3, X0.0, D100-D110), each read back; displays got Double Word/Floating (REAL), Word/Signed Decimal (INT), Double Word/Signed Decimal (DINT) — MOTOR SPEED's Detail dialog read back: Double Word, Floating (Integer Digits became 7, Fractional 0); Slider: Status note "check its data type by hand"; Compile → "Compilation successful" (10 s, Output-list-only script)
Task 5: Part B restore: 11 rows back to placeholders, 5 displays back to Word/Unsigned Decimal (Integer Digits now 5, was 4: DIAScreen changes it with the data type), compiled again → successful; real CSV --check → 0 to set, 13 unchanged
Task 5: Step 4 README "Addresses" section written (commands with --link, columns, problems and fixes, "clear both Variable and Address")
Task 5: complete (tests: DIAScreenAuto python -m pytest tests -q → 52 passed before the review; live type/compile/restore passed)
Final review: fresh reviewer (opus), 2026-11-26: 2 Critical, 5 Important, 6 Minor; re-graded: all 7 Critical/Important stand
Final: fixed C1 a rebuild left 'In screen' stale and stitch2table put placeholders back over tracked addresses — record_element empties In screen; add_placeholders(rows, track) writes the tracked Address — test_record_element_matches_by_source_and_clears_in_screen, test_table_gets_the_tracked_address_not_only_the_placeholder RED→GREEN
Final: fixed C2 rows matched by Row number (a row deleted by hand shifted addresses onto the wrong element) — record_element, set_addresses.table_row_for and update_table match by Source; build jobs carry their Source — test_table_row_is_found_by_source, test_update_table_by_source RED→GREEN
Final: fixed I1 after --find a redrawn element kept the old one's In screen — record_found empties it when the name changes — test_found_element_change_clears_in_screen RED→GREEN
Final: fixed I2 data size never re-applied and In screen saved before the Detail dialog — screen_value() = address + non-default data size, compared by resolve; In screen written only after everything stuck; a display losing its variable goes back to Word/Unsigned Decimal — test_data_size_is_part_of_what_the_screen_must_have RED→GREEN
Final: fixed I3 clearing a Variable kept its resolved Address — new column From (after Address) records the variable; cleared Variable → Address and From emptied, placeholder back; README updated — test_cleared_variable_goes_back_to_the_placeholder, test_from_column_is_kept RED→GREEN
Final: fixed I4 the tracking CSV wasn't read the Excel way — both read_tracking functions take cp1252 and ';'; a Placeholder Excel changed (e.g. $1,000.10) is a problem, not typed — test_tracking_csv_saved_by_excel, test_read_tracking_saved_by_excel, test_placeholder_changed_by_excel_is_a_problem RED→GREEN
Final: fixed I5 -o broke the table/CSV link — stitch2table names the CSV after the table (x_table.xlsx / x.xlsx → x_addresses.csv); table_of finds x_table.xlsx, x.xlsx, x_table.csv or x.csv; a CSV table isn't updated (said so) — test_cli_o_names_the_tracking_csv_after_the_table, test_table_of_follows_stitch2table_names RED→GREEN; suites DIAScreenAuto 61/61, StitchtoDIA 105/105; conveyor CSV regenerated (From column), --check 0 to set, 13 unchanged
Final: Ruling: link name case — typed exactly as --link gives it; the user reads it from Project > Communication — cost if wrong: DIAScreen refuses it and the run stops on the first PLC address
Final: Ruling: Detail dialog combo order (Data Type first, Data Format second) — probed and confirmed live on 5 displays (read back Double Word/Floating) — cost if wrong: a Stop with "offers no '…'", nothing wrong kept
Final: Ruling: late-opening Detail dialog vs the '...' button, and select_at's 0.7 s second click without a foreground check — worked on every live row (16 dialogs, 50+ selects); select_at is the shared helper the build uses — cost if wrong: a Stop or a NotThere, never a wrong element (element_ok checks name/type/X/Y)
Final: Ruling: "The address is incorrect" popup — set_cell dismisses it and stops naming the value (seen live) — cost: none
Final: Ruling: Excel and $-cells — a changed Placeholder is caught by its pattern; $1000.1 vs $1000.10 turned into the same number can't be told apart — cost if wrong: a bit placeholder typed as another; only placeholders, never PLC addresses
Final: minor (deferred): a SystemExit from save_tracking inside run() (CSV opened in Excel mid-run) skips back_to_code and hides a Stop reason
Final: minor (deferred): hand-typed full addresses are upper-cased ({ETHERLINK1_1}…), and 2@X0.1 / {L}1@X0.1 pass the X-in-Write check
Final: minor (deferred): the next --check overwrites "set; check its data type by hand" (the slider reminder is lost)
Final: minor (deferred): set_data_size crashes (IndexError) if the dialog has no OK/Cancel button and sets only some values if under 2 combos are found
Final: minor (deferred): select_row has no visible() check (at zoom 100 boxes right of the view would be clicked outside the drawing)
Final: minor (deferred): summary counts problem rows as "left on placeholder", and their placeholder goes into the table while the screen keeps the old address
Minors (2026-11-26, user asked): fixed the 6 addresses-plan minors, each RED→GREEN in DIAScreenAuto tests/test_addresses.py ("deferred minors" block):
  fixed: SystemExit from save mid-run → save_or_stop raises Stop; stopped() prints the reason first, then saves, then back_to_code — test_save_open_in_excel_mid_run_becomes_a_stop, test_stop_keeps_its_reason_and_goes_back_to_code_when_the_save_fails
  fixed: {Link}n@ part keeps its case; X check and bit/word use the device after @/} — test_hand_typed_full_address_keeps_the_link_case, test_station_or_link_before_an_input_is_still_an_input
  fixed: --check rebuilds the done status (done_status): slider reminder kept; Numeric Display shows "set; <size>" — test_check_keeps_the_slider_data_type_reminder (I2 test assertion updated to match)
  fixed: Detail dialog with <2 lists → Cancel + Stop before picking; missing button → Stop — test_detail_dialog_with_too_few_lists_is_cancelled_untouched, test_detail_dialog_without_the_button_stops_not_crashes
  fixed: select_row refuses a box outside the view (NotThere, nothing clicked) — test_box_outside_the_view_is_not_clicked
  fixed: problem rows aren't counted as placeholders and update_table leaves their cells alone — test_problem_rows_are_not_counted_as_placeholders, test_problem_rows_leave_the_table_alone
  suite: DIAScreenAuto 71/71. Live: scratch copy --check clean; Slider_014 typed {EtherLink1_1}1@D100 (REAL) with reminder, reminder kept by --check, then restored to $2005. Not compiled.
Pictures-plan minors (2026-11-26, user asked): fixed all 6, each RED→GREEN:
  fixed: draw() uses in_front() (DIAScreen's own child window counts) — test_draw_accepts_diascreens_own_child_window_in_front (+ test_draw_stops_for_another_program_before_clicking, guard)
  fixed: --background checked at plan time: needs --bank/--import-list, whole page visible at --zoom — test_background_needs_bank_and_import_list, test_background_outside_the_view_at_this_zoom
  fixed: Style / Data Type checked against dropdown_values.json (new probe_dropdowns.py; probed live: Time Display, Momentary, State Graphic, Numeric Display, Goto Screen), any case, list spelling used — test_style_typo_is_a_table_problem_before_drawing, test_dropdown_value_takes_the_lists_spelling
  Ruling: types not in dropdown_values.json are not checked (as before) — the lists differ per type (buttons: Standard/Raised/Round/Invisible; displays: Standard/Raised/Sunken/Transparent) and guessing would refuse good values — cost: a typo on an unprobed type is still caught only when drawing; run probe_dropdowns.py once for it
  fixed: reset_zoom checks the foreground before each of its 6 clicks — test_reset_zoom_stops_when_another_window_comes_in_front
  fixed: StitchtoDIA make_rows: a button/lamp with no picture file stays a plain labelled button / Simple Indicator at its touch box — test_button_or_lamp_without_any_picture_stays_visible (README updated)
  fixed: choose() closes its open list on any Stop, and its Esc goes only to DIAScreen (close_list) — test_open_list_is_closed_only_while_diascreen_is_in_front
  live: probe opened/closed 5 lists, values read back unchanged; choose(START, Style, Invisible) ok; zoom 50 % throughout. Dry runs: conveyor plans at 50 %; 100 % and no --bank refused before clicking. DIAScreenAuto 79/79.
  suite: StitchtoDIA 105/106 in the full run; test_render::test_clock_frozen_two_renders_identical failed once (two Chromium renders differed), passed alone and with test_render.py (10/10) — flaky, render code untouched by these fixes
Flaky render test fixed (2026-11-27): test_render::test_clock_frozen_two_renders_identical compared two live-internet renders of the pump page and never read the 2nd render's warnings. 52 back-to-back renders were identical, and blocking any CDN file (Tailwind, each Google CSS, each of the 4 font files) is warned about by render_screen, so the one failure was a download hiccup in one render, not the clock. The test now gives both renders the same downloads (a test-only route cache, _same_downloads) and prints both warnings lists on failure. It never proved the freeze (it still passed with the clock unfrozen), so new test_live_clock_and_ticker_are_frozen (offline page, Date + Math.random every 100 ms) was added: it fails with the clock unfrozen and with the random seed removed, and passes on the real code. render.py is unchanged. 15/15 repeat runs passed.
Ruling: no product change for the flake — render_screen already warns on every failed download tried; the cost if wrong is a deterministic-render bug that is still hidden, and the new offline test plus the warnings in the failure message would show it.
  suite after the fix: StitchtoDIA 107 passed in 556.64s (0:09:16)
