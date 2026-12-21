import sys
from pathlib import Path

import pymupdf  # noqa: F401  load before PyQt5 (DLL conflict, see s2s/check.py)
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

PUMP_ZIP = ROOT / "stitch_pump_panel_hmi_dashboard.zip"
NEXUS_DIR = Path("C:/Users/DELL/Downloads/stitch_modern_industrial_automation_interface")


@pytest.fixture(scope="session")
def pump_zip():
    if not PUMP_ZIP.exists():
        pytest.skip("pump sample zip missing")
    return PUMP_ZIP


@pytest.fixture(scope="session")
def nexus_dir():
    if not (NEXUS_DIR / "code.html").exists():
        pytest.skip("nexus sample folder missing")
    return NEXUS_DIR


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture(scope="session")
def pump_screen(pump_zip, tmp_path_factory):
    from s2s.inputs import collect_screens
    return collect_screens(pump_zip, tmp_path_factory.mktemp("pump"))[0]


@pytest.fixture(scope="session")
def pump_rendered(browser, pump_screen):
    from s2s.render import render_screen
    return render_screen(browser, pump_screen, (1024, 600), None)
