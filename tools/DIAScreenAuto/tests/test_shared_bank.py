"""shared_bank.py: several screens' pictures in as few banks as possible, each identical picture once
(no DIAScreen needed)."""
import openpyxl
import pytest

from shared_bank import pack, plan_banks, write_banks


def screen(folder, name, pictures, background=True, table_pictures=None):
    """A stitch2table-like output: <name>_pictures.txt, elements/<files>, <name>.svg, <name>_table.xlsx."""
    d = folder / name
    (d / "elements").mkdir(parents=True)
    names = []
    for fname, content in pictures.items():
        (d / "elements" / fname).write_text(content, encoding="utf-8")
        names.append(fname)
    if background:
        (folder / f"{name}.svg").write_text(f"<svg>{name} background</svg>", encoding="utf-8")
        names.append(f"{name}.svg")
    (d / f"{name}_pictures.txt").write_text("\n".join(sorted(names)) + "\n", encoding="utf-8")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Screen"
    ws.append(["Type", "X", "Y", "Picture 0", "Picture 1", "Source"])
    for i, (p0, p1) in enumerate(table_pictures or []):
        ws.append(["Momentary", 10 * i, 10, p0, p1, f"e{i}"])
    wb.save(d / f"{name}_table.xlsx")
    return d / f"{name}_pictures.txt"


LAMP_OFF, LAMP_ON = "<svg>grey dot</svg>", "<svg>green dot</svg>"


def test_identical_pictures_are_kept_once(tmp_path):
    a = screen(tmp_path, "conv1", {"lamp_off.svg": LAMP_OFF, "lamp_on.svg": LAMP_ON})
    b = screen(tmp_path, "conv2", {"lamp_off.svg": LAMP_OFF, "lamp_on.svg": LAMP_ON})
    p = plan_banks([a, b], "Line", 20)
    assert len(p["banks"]) == 1
    assert sorted(p["banks"][0]["files"]) == ["conv1.svg", "conv2.svg", "lamp_off.svg", "lamp_on.svg"]
    assert p["screens"]["conv1"]["bank"] == p["screens"]["conv2"]["bank"] == "Line1"


def test_same_name_different_picture_is_renamed_for_the_second_screen(tmp_path):
    a = screen(tmp_path, "conv1", {"E09_btn-start_button.svg": "<svg>start A</svg>"})
    b = screen(tmp_path, "conv2", {"E09_btn-start_button.svg": "<svg>start B</svg>"})
    p = plan_banks([a, b], "Line", 20)
    assert p["screens"]["conv1"]["rename"] == {}
    assert p["screens"]["conv2"]["rename"] == {"E09_btn-start_button.svg": "conv2__E09_btn-start_button.svg"}
    assert "conv2__E09_btn-start_button.svg" in p["banks"][0]["files"]


def test_different_name_same_picture_uses_the_first_name(tmp_path):
    a = screen(tmp_path, "conv1", {"E09_lamp-run_lamp.svg": LAMP_ON})
    b = screen(tmp_path, "conv2", {"E12_lamp-run_lamp.svg": LAMP_ON})
    p = plan_banks([a, b], "Line", 20)
    assert p["screens"]["conv2"]["rename"] == {"E12_lamp-run_lamp.svg": "E09_lamp-run_lamp.svg"}
    assert sum(1 for f in p["banks"][0]["files"] if "lamp-run" in f) == 1


def test_screens_go_to_a_new_bank_when_one_is_full():
    # 3 screens of 8 pictures each, 4 of them shared: 4 + 4*3 = 16 fits in one bank of 20, but not of 12
    shared = {f"s{i}" for i in range(4)}
    screens = {n: shared | {f"{n}{i}" for i in range(4)} for n in ("a", "b", "c")}
    assert pack(screens, 20) == [["a", "b", "c"]]
    assert pack(screens, 12) == [["a", "b"], ["c"]]


def test_a_screen_with_too_many_pictures_is_an_error():
    with pytest.raises(SystemExit, match="big.*21 pictures"):
        pack({"big": {str(i) for i in range(21)}}, 20)


def test_invisible_buttons_drop_button_pictures_and_set_style(tmp_path):
    pics = {"E03_btn-mode-auto_button.svg": "<svg>auto</svg>", "E03_btn-mode-auto_button_pressed.svg": "<svg>p</svg>",
            "E10_lamp-infeed_lamp.svg": LAMP_ON}
    a = screen(tmp_path, "conv1", pics, table_pictures=[
        ("E03_btn-mode-auto_button.svg", "E03_btn-mode-auto_button_pressed.svg"), ("", "E10_lamp-infeed_lamp.svg")])
    p = plan_banks([a], "Line", 20, invisible_buttons=True)
    assert sorted(p["banks"][0]["files"]) == ["E10_lamp-infeed_lamp.svg", "conv1.svg"]
    write_banks(p, tmp_path / "banks")
    ws = openpyxl.load_workbook(tmp_path / "conv1" / "conv1_table.xlsx")["Screen"]
    head = {c.value: c.column for c in ws[1]}
    assert ws.cell(row=2, column=head["Picture 0"]).value in (None, "")
    assert ws.cell(row=2, column=head["Picture 1"]).value in (None, "")
    assert ws.cell(row=2, column=head["Style"]).value == "Invisible"
    assert ws.cell(row=3, column=head["Picture 1"]).value == "E10_lamp-infeed_lamp.svg"
    assert ws.cell(row=3, column=head["Style"]).value in (None, "")


def test_missing_pictures_lists_are_skipped(tmp_path):
    a = screen(tmp_path, "conv1", {"lamp_off.svg": LAMP_OFF})
    m = a.with_name("conv1_missing_pictures.txt")
    m.write_text("Draw these ...\nE23 lamp state 1 E23_on.svg\n", encoding="utf-8")
    p = plan_banks([a, m], "Line", 20)                   # a shell glob *_pictures.txt picks both up
    assert list(p["screens"]) == ["conv1"]


def test_missing_picture_file_is_an_error(tmp_path):
    a = screen(tmp_path, "conv1", {"lamp_off.svg": LAMP_OFF})
    (tmp_path / "conv1" / "elements" / "lamp_off.svg").unlink()
    with pytest.raises(SystemExit, match="lamp_off.svg"):
        plan_banks([a], "Line", 20)


def test_write_banks_copies_files_lists_sorted_and_renames_in_tables(tmp_path):
    a = screen(tmp_path, "conv1", {"E09_btn.svg": "<svg>A</svg>"}, table_pictures=[("E09_btn.svg", "")])
    b = screen(tmp_path, "conv2", {"E09_btn.svg": "<svg>B</svg>"}, table_pictures=[("E09_btn.svg", "")])
    out = tmp_path / "banks"
    p = plan_banks([a, b], "Line", 20)
    cmds = write_banks(p, out)
    lst = (out / "Line1" / "Line1.txt").read_text(encoding="utf-8").split()
    assert lst == sorted(lst) and "conv2__E09_btn.svg" in lst
    assert (out / "Line1" / "conv2__E09_btn.svg").read_text(encoding="utf-8") == "<svg>B</svg>"
    ws = openpyxl.load_workbook(tmp_path / "conv2" / "conv2_table.xlsx")["Screen"]
    assert ws.cell(row=2, column=4).value == "conv2__E09_btn.svg"
    assert (tmp_path / "conv2" / "conv2_table.before_shared_bank.xlsx").exists()
    ws1 = openpyxl.load_workbook(tmp_path / "conv1" / "conv1_table.xlsx")["Screen"]
    assert ws1.cell(row=2, column=4).value == "E09_btn.svg"
    assert any("import_pictures.py --bank Line1" in c for c in cmds)
    assert any("conv2_table.xlsx" in c and "--background conv2.svg" in c for c in cmds)
