"""Copies the shareable tools from their working folders into this plugin repo.

Run it from anywhere:  python export.py
It replaces the copies under tools/, projects/ and QET_Library/ (never your originals), then lists what it
skipped by size. Commit and push afterwards; your colleague runs `claude plugin update`.
"""
import fnmatch
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1]                      # ...\Desktop\code
HOME = Path.home()

# (source, destination in repo, extra excluded dir names)
SOURCES = [
    (CODE / "tools/delta-mcp", "tools/delta-mcp", set()),
    (CODE / "tools/atlantis_hub", "tools/atlantis_hub", {"docs", "reports"}),
    (CODE / "tools/DIAScreenAuto", "tools/DIAScreenAuto", {"speedtest"}),
    (CODE / "tools/SimTestKit", "tools/SimTestKit", set()),
    (CODE / "tools/AgentPrompts", "tools/AgentPrompts", set()),
    (CODE / "tools/hmi_graphics", "tools/hmi_graphics", set()),
    (CODE / "tools/StitchtoDIA", "tools/StitchtoDIA", {"Projects", "hmi_out", "svg_out", "spike", "sample project",
                                                      "stitch_pump_panel_hmi_dashboard"}),
    (CODE / "tools/StitchHMIdesign", "tools/StitchHMIdesign", {"build*", "svg_out", "svg_bg", "bank", "_bak*",
                                                              "_snap*", "pictures*"}),
    (CODE / "tools/TOOLS_INDEX.md", "tools/TOOLS_INDEX.md", set()),
    (CODE / "tools/HOW_TO_USE_THE_GUIDES.md", "tools/HOW_TO_USE_THE_GUIDES.md", set()),
    (CODE / "tools/NEW_TOOL_BRIEF.md", "tools/NEW_TOOL_BRIEF.md", set()),
    (CODE / "tools/QElectroTech CSV Automation — Claude Code Prompt.md",
     "tools/QElectroTech CSV Automation — Claude Code Prompt.md", set()),
    (CODE / "projects/Template/CLAUDE.md", "projects/Template/CLAUDE.md", set()),
    (CODE / "projects/Template/DELTA_MCP_GUIDE.md", "projects/Template/DELTA_MCP_GUIDE.md", set()),
    (CODE / "projects/Template/Conveyor_Ishida_BagMaker/DeskCheck",
     "projects/Template/Conveyor_Ishida_BagMaker/DeskCheck", set()),
    (CODE / "projects/Template/Conveyor_Ishida_BagMaker/Sim_IO/make_gvl_all_sim.py",
     "projects/Template/Conveyor_Ishida_BagMaker/Sim_IO/make_gvl_all_sim.py", set()),
    (CODE / "projects/godot/OIP_GUIDE.md", "projects/godot/OIP_GUIDE.md", set()),
    (CODE / "projects/godot/OIP_SIM_PLAN.md", "projects/godot/OIP_SIM_PLAN.md", set()),
    (HOME / "QET_Library", "QET_Library", {"output"}),
]

SKIP_DIRS = {"__pycache__", ".remember", ".pytest_cache", ".git", "graphify-out", ".superpowers", "node_modules", "venv", ".venv"}
SKIP_DIR_GLOBS = ["*.egg-info", "backup*"]
KEEP_EXT = {".py", ".ps1", ".bat", ".md", ".txt", ".json", ".csv", ".toml", ".svg", ".html", ".css", ".js",
            ".elmt", ".xml", ".ini", ".cfg", ".yaml", ".yml"}
SKIP_FILE_GLOBS = ["*.bak*", "*probe*", "uia_dump.txt", "*_before_*"]
PNG_DIRS = {"DIAScreen Images", "static"}   # pictures the scripts load at run time
MAX_BYTES = 1_000_000

def wanted(path: Path) -> bool:
    if any(fnmatch.fnmatch(path.name, g) for g in SKIP_FILE_GLOBS):
        return False
    ext = path.suffix.lower()
    return ext in KEEP_EXT or (ext == ".png" and bool(PNG_DIRS & set(path.parts)))

def skip_dir(name: str, extra: set) -> bool:
    return name in SKIP_DIRS or any(fnmatch.fnmatch(name, g) for g in SKIP_DIR_GLOBS + list(extra))

def main() -> None:
    too_big, copied = [], 0
    for src, dest, extra in SOURCES:
        out = HERE / dest
        if not src.exists():
            print(f"missing, skipped: {src}")
            continue
        if src.is_file():
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            copied += 1
            continue
        shutil.rmtree(out, ignore_errors=True)
        for f in src.rglob("*"):
            rel = f.relative_to(src)
            if not f.is_file() or any(skip_dir(p, extra) for p in rel.parts[:-1]) or not wanted(f):
                continue
            if f.stat().st_size > MAX_BYTES:
                too_big.append(f)
                continue
            (out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, out / rel)
            copied += 1
    print(f"copied {copied} files")
    for f in too_big:
        print(f"over 1 MB, skipped: {f}")

if __name__ == "__main__":
    main()
