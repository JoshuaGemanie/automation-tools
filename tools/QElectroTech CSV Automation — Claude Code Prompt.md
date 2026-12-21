# QElectroTech CSV Automation — Claude Code Prompt

Oct 22, 2026 · @Joshua

## How to use

Paste the prompt below into Claude Code, opened in an empty working folder on the PC that has QElectroTech installed. It assumes A4 landscape pages and stops to ask you anything it cannot safely guess.

Before you start, put these in an `input/` folder:

| File | What it is | Needed |
| --- | --- | --- |
| your component list | any format: CSV, Excel, text | yes |
| `qet_element_gen.py` | your Delta, Lenze and Pilz symbol generator | if you want those families |
| one `.qet` saved by your QET, with a few parts | lets the bot copy your version's XML exactly | strongly advised |
| vendor `.edz` files | EPLAN parts to import (Siemens, Schneider, Danfoss) | optional |

The work runs in four steps, each ending in something you can open:

1. **Build.** The bot makes the page frame (cover, index, blank pages with an EPLAN-style title block), measures the pages, sorts out the library, then places every component and renders the pages to PNG.
2. **Draw.** You open the `.qet` in QElectroTech, draw the wires, and close QET.
3. **Number.** You ask the bot to renumber; it works out each potential and writes the wire numbers into the project.
4. **Move.** You edit `input/components.csv` (or move parts in QET) and ask the bot to sync. It keeps your wires, and QET re-routes any wire whose part moved.

What comes back in `output/`: the `.qet` project, the page measurements, a `wire_numbers.csv`, PNG renders for checking, and a `REPORT.md` with every warning and every default it chose.

## The prompt

Copy everything in the block. It is written for Claude Code and refers to the files above.

```markdown
# Role
You are building an automated QElectroTech (QET) drawing generator for me. I am an industrial automation engineer in South Africa: panel design, PLCs, systems integration (Delta, Siemens, Schneider, Lenze, Pilz, Danfoss). I work to IEC 81346, IEC 60617 and SANS 10142-1, and I want EPLAN-style drawings.

# Goal
A Python tool that turns CSV files into a complete QET project (.qet):
1. Page frame first: cover page, index, and schematic pages with an EPLAN-style title block along the bottom.
2. Measure the pages so the tool knows exactly where it may place things.
3. Build and organise an element library in QET's element folders.
4. Place components from a CSV on a grid, in the colour I choose.
5. Generate device tags and wire numbers.
The tool does not draw wires, except wires already drawn inside a component's symbol. I draw the wires myself in QET; the tool then numbers them.

# Ground rules
- Learn the file formats from real files, not from memory. .qet and .elmt are plain XML. Before writing any generator, run `qelectrotech --version` and `qelectrotech --help`, then open my sample .qet and a few shipped elements and match their structure exactly. If a feature below needs a CLI verb my build lacks, fall back to writing XML and tell me which steps I must do by hand in QET.
- Never write to a .qet while QET has it open. QET keeps its own copy and overwrites the file on save. Tell me to close it first.
- Elements and conductors are identified by UUID. Give every generated element a deterministic UUID (uuid5 from project + page + tag) so regenerating keeps its identity and my wires stay attached.
- Ask me before anything that cannot be undone, and before guessing anything that changes the drawing. For everything else, take the default given below, record it in DECISIONS.md, and carry on.
- Python 3, standard library plus lxml if useful. No GUI automation.

# Phase 0: Ask and inventory
Ask me in one short batch, with the defaults shown:
- QET version and OS; where QET's common and user element collections are (read QET's settings, do not guess the path).
- Page format: default A4 landscape, 10 columns (1 to 10) across the top, rows A to F down the left. QET has no paper-size setting: a page's proportions come from cols × colsize and rows × rowsize, and PDF export scales it to the paper. Size the grid to A4 landscape proportions (297 × 210, about 1.41 : 1), headers and title block included.
- Title block field values: company, project title, plant (=), location (+), drawn by, checked by, revision, date.
Then list what is in input/ and what you plan to do with each file.

# Phase 1: Normalise the inputs
I will put these in input/. If a file is missing, create it with a header and example rows, and stop for me to fill it in.

~~~
input/project.csv     key,value                       title block values
input/pages.csv       page,type,title,template        page list
input/components.csv  page,tag,element,col,row,dx,dy,rotation,colour,colour_code,function,manufacturer,ref,description
input/potentials.csv  page,tag,terminal,potential     optional named potentials
~~~

- pages.csv: page is the sheet order (integer). type is cover, index or schematic. template overrides the default title block for that page. If cover and index rows are missing, add them as pages 1 and 2.
- components.csv: tag blank means auto. element is a key in library/catalogue.csv. col is a column number, row a row letter. dx and dy are offsets in grid steps of 10 (default 0). rotation is 0, 90, 180 or 270. colour is a line colour name, blank for black. colour_code is an IEC 60757 code (RD, GN, BU...); if blank, derive it from colour.
- My raw component list may be in another format: convert it to components.csv, show me the mapping, and flag any row you could not match to an element.

# Phase 2: The element library
- Inventory, do not copy: walk QET's shipped common collection and write library/common_index.csv (path, names, link_type, kind, terminal names, size) so you can search it.
- Build library/catalogue.csv: key, path (relative to the common or user collection), letter_code (IEC 81346-2), terminals, bridges (groups of terminals joined inside the part, e.g. a terminal block's two sides: "1-2"), default_function.
- For each component, in this order of preference: reuse a common-collection element; generate it with my qet_element_gen.py; import a vendor .edz if my QET build supports it; otherwise draw a new one by the rules below.
- New and copied elements go in my user collection under 10_qet_auto/<category>/ (e.g. 10_power, 20_control, 30_plc, 40_drives, 50_terminals), each folder with a qet_directory file naming it in en, fr and de. Never modify the common collection. Ask before writing into the user collection; until I say yes, write to output/library/.
- Element rules:
  - Root <definition type="element"> with width and height in multiples of 10, hotspot_x, hotspot_y, and the version attribute my QET writes.
  - link_type: simple for most parts; master for a coil (kind coil, protection or commutator); slave for its contacts (kind simple, power or delay, state NO, NC or SW, plus number); terminal for terminal-block parts.
  - A unique <uuid>, <names> in en, fr and de, and <elementInformations> with manufacturer, manufacturer_reference and description.
  - Every terminal sits on the outside edge, faces outwards, lies on the 10 grid relative to the hotspot, and has a unique name matching the datasheet marking (A1, A2, 13, 14, L1, T1). A duplicate name is a FAIL; an unnamed terminal is a WARN.
  - A dynamic text for the label, so the device tag shows on the drawing.
- Validate every element with `qelectrotech --check-elements` when my build has it; otherwise check these rules yourself.

# Phase 3: The page frame, then measure
Build the frame before placing any part.
- Title block template (.titleblock XML), EPLAN style: one strip along the bottom with company, project title, page title, plant (=), location (+), drawn by and date, checked, revision index, page number as %{folio-id} / %{folio-total}, and previous and next page. Use braced variables (%{author}, %{folio}...). Copy the structure of a shipped template. Store it in the project's <titleblocktemplates> and also save it as a file.
- Project defaults (<newdiagrams>): border size, title block, and conductor autonumbering set to the wire-numbering scheme in Phase 5 so wires I draw get numbers straight away.
- Generate the frame project: cover, index, and empty schematic pages. Normalise it with `qelectrotech --resave` if available.
- Measure from the saved XML, not from assumptions: cols, colsize, rows, rowsize, column-header height and row-header width (when shown), and the title block height. Work out the drawable area of each page and the centre of every grid cell. Write output/page_geometry.json.
- Render the frame to PNG (`--export-png`, offscreen) and check that the headers and title block land where you computed. Show me the PNG of one schematic page before going on.

# Phase 4: Placement
- Each element's hotspot goes at: x = drawable left + (col - 1) × colsize + colsize / 2 + dx × 10, rounded to the 10 grid; y the same with rows.
- The whole bounding box must fit inside the drawable area. If two parts share a cell, stack the second below the first (its height + 20) and log a WARN.
- Write each element into the project's embedded collection (<collection><category name="import">) and place it with type="embed://import/...". Copy the instance XML from my sample .qet: uuid, orientation, terminals, elementInformations.
- Fill elementInformations: label (the tag), function, manufacturer, manufacturer_reference, description. Show the label.
- Coloured parts: an element's colours are fixed in its definition, so make a colour variant (name__red.elmt) with its line colours swapped, using only colour names found in shipped elements; give it a new UUID and name. Add the colour code as a dynamic text on the instance.

# Phase 5: Device tags
- Tag = '-' + letter code + number. The letter code comes from the catalogue, or from the CSV letter code if given.
- Auto tags count per letter code across the whole project, in page order, then column, then row: -K1, -K2...
- A tag given in the CSV is kept and frozen. A duplicate tag is a FAIL.

# Phase 6: Wire numbers (renumber.py)
Run this only after I have drawn the wires in QET and closed it.
- Potentials: union-find over terminals joined by conductors, plus internal bridges from the catalogue, plus linked sheet-report pairs.
- A potential containing a terminal named in potentials.csv takes that name (L1, L2, L3, N, PE, 24V, 0V). Two different names in one potential is a FAIL.
- All other potentials get 101, 102... across the project, in page order, then by position.
- Keep numbers stable between runs: save output/wire_numbers.csv and reuse each net's number on the next run, so editing one wire does not renumber the rest.
- Write num on every conductor of the potential. Check what QET's one-text-per-potential option does and recommend a setting.
- A conductor with a free end is a WARN.
- Afterwards export the wiring list (`--export-wires` or `--export-cables`) to check.

# Phase 7: Sync after I edit the CSV
- `generate.py --sync` re-reads the CSVs and the existing .qet and updates it rather than rebuilding it.
- Same UUIDs, new positions and properties. Keep every conductor (they are attached by terminal and element UUID). Delete the stored path of any conductor whose part moved so QET re-routes it. Remove conductors to deleted parts and log a WARN.
- Never rebuild from scratch when a .qet exists without asking me.
- `export.py` reads positions back from the .qet into components.csv (col, row, dx, dy) for parts I moved in QET.

# Phase 8: Check and report
- Run every check the CLI offers (--check-elements, --info for unconnected terminals, --export-pdf) and look at the PNG renders.
- Write REPORT.md: what was built, every WARN and FAIL, and every default you chose.
- Keep the code in src/ with a README that lists the commands.
```

## CSV cheat sheet

You edit four small files in `input/`; the bot generates the starter versions on the first run. To move a part, change its `col`, `row` or `dx` and ask the bot to sync.

**project.csv** holds the title block values:

```csv
key,value
title,Atlantis Decanting Line
company,TechnoServe
plant,ATL
location,DEC
machine,Pneumatic Conveyor 1
drawn_by,L. Pienaar
checked_by,
revision,A
date,2026-10-22
```

**pages.csv** is the sheet list. Cover and index are added automatically if you leave them out.

```csv
page,type,title,template
1,cover,Cover,
2,index,Table of contents,
3,schematic,Power distribution,
4,schematic,24V DC control,
5,schematic,PLC inputs,
```

**components.csv** places the parts:

```csv
page,tag,element,col,row,dx,dy,rotation,colour,colour_code,function,manufacturer,ref,description
3,-Q1,breaker_3p,2,B,0,0,0,,,Main isolator,Schneider Electric,LV429003,
3,,contactor_3p,4,B,0,0,0,,,Conveyor motor,Schneider Electric,LC1D09BD,
3,,motor_3ph,4,E,0,0,0,,,Conveyor motor,,,
4,,psu_24v,2,B,0,0,0,,,24V supply,,,
4,,pilot_lamp,6,C,0,0,0,red,,Fault,,,
5,,plc_di_16,1,B,0,0,0,,,PLC inputs,Delta,AS16AP11R-A,
```

| Column | Meaning |
| --- | --- |
| page | sheet number from pages.csv |
| tag | blank gets the next free tag (-Q1, -K2…); a tag you type is kept |
| element | a key from library/catalogue.csv |
| col, row | grid cell: column 1 to 10, row A to F |
| dx, dy | nudge within the cell, in steps of 10 units |
| rotation | 0, 90, 180 or 270 |
| colour | line colour name; blank is black |
| colour\_code | IEC 60757 code shown on the part, such as RD or GN; blank derives it from colour |
| function to description | text shown in the part's information |

Two parts in the same cell are stacked, not overlapped, and the report says so. A row whose element is not in the catalogue is flagged rather than guessed.

**potentials.csv** (optional) names the potentials that are not just numbers:

```csv
page,tag,terminal,potential
3,-Q1,1,L1
3,-Q1,3,L2
3,-Q1,5,L3
4,-G1,+,24V
4,-G1,-,0V
```

Every other potential is numbered from 101 upwards, and a number is kept once given.

**library/catalogue.csv** is built by the bot and lists every part it can place:

```csv
key,path,letter_code,terminals,bridges,default_function
breaker_3p,common/10_electric/…/breaker_3p.elmt,Q,1;2;3;4;5;6,,Circuit breaker
terminal_2,user/10_qet_auto/50_terminals/terminal_2.elmt,X,1;2,1-2,Terminal
```

`bridges` lists terminals that are joined inside the part, like the two sides of a terminal block, so they share one wire number.

## Adding components properly

A part can be placed once it has a row in `library/catalogue.csv` pointing at an `.elmt` that passes the checks below. There are four ways to get one, best first:

1. **Reuse** an element from QET's common collection. Add its path to the catalogue; nothing is copied until a drawing uses it.
2. **Generate** it with `qet_element_gen.py`. For a new Delta, Lenze or Pilz family, extend the generator rather than hand-writing XML.
3. **Import** a vendor EPLAN part (`.edz`), if your QET build offers EDZ import. Check the result against the rules; imports often miss terminal names.
4. **Draw** it in QET's element editor (File > New element), save it into the user collection, then add its row. Or give the bot the datasheet and ask it to write one.

### Element rules

| Rule | Why | Result if broken |
| --- | --- | --- |
| Root `<definition type="element">` with `version` matching your QET | QET reads its own format | FAIL |
| `width` and `height` are multiples of 10 | keeps the box on the sheet grid | FAIL |
| `hotspot_x`, `hotspot_y` on the 10 grid | the placement point snaps to grid cells | FAIL |
| A unique `<uuid>` | QET tells parts apart by UUID | FAIL if duplicated |
| `<names>` in en, fr and de | the element panel shows the name in your language | WARN |
| `link_type` set right: `simple` for most parts, `master` for a coil, `slave` for its contacts, `terminal` for terminal blocks | cross-references and terminal reports depend on it | wrong references |
| Master and slave parts carry `<kindInformations>`: coil, protection or commutator for a master; simple, power or delay, state NO, NC or SW, and a contact count for a slave | QET needs these to link contacts to their coil | wrong references |
| `<elementInformations>` with manufacturer, manufacturer\_reference and description | fills the part information and the BOM | WARN |
| A dynamic text showing the label | the device tag appears on the drawing | WARN |
| Every terminal on the outside edge, facing outwards (`orientation` n, e, s or w) and on the 10 grid from the hotspot | wires connect cleanly and stay straight | WARN, bent wires |
| Every terminal has a unique `name` matching the datasheet marking, such as A1, A2, 13, 14, L1 or T1 | wire lists and potentials use the names | FAIL if duplicated, WARN if unnamed |
| Terminals joined inside the part are listed in the catalogue's `bridges` column | they share a potential, so they share a wire number | separate numbers on one wire |
| Colour variants use only colour names found in shipped elements, with a `__colour` name suffix and a new UUID | QET only draws colours it knows | part drawn black |

### Folder layout

The user collection gets one category per family under `10_qet_auto/`, such as `10_power`, `20_control`, `30_plc`, `40_drives` and `50_terminals`. Each folder needs a `qet_directory` file with its name in en, fr and de; without it the folder shows its raw name.

### Testing a new element

1. Run `qelectrotech --check-elements` on the file. It must pass with no FAIL.
2. Add a catalogue row and place the part on a test page in `components.csv`. Run the generator and look at the PNG, with terminals shown.
3. Open the project in QET and draw a wire to each terminal. Every wire should meet its terminal squarely.
4. Close QET, renumber, and check the wire numbers match the terminal names and potentials you expect.

## Sources

- [Automating QElectroTech](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/api_reference): CLI verbs, file formats
- [Elements XML](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/elements_XML) and [Linking elements](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/element_linking): element format, link types
- [Project XML](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/project_XML): project, sheets, embedded collection
- [Conductors](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/conductors): wire properties, one text per potential
- [Title block templates](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/title_blocks): .titleblock format and variables
- [Collections](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/collection_browser): common and user collection paths, embedded elements
- [Grid and element size](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/grid_and_element_size): grid spacing, page sizes
- [CLI reference](https://github.com/qelectrotech/qelectrotech-source-mirror/wiki/cli_reference): command line usage
