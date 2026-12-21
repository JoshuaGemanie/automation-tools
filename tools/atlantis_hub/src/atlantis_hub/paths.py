"""Makes DIAScreenAuto (dpa_file.py, dpa_cli.py) importable. They are scripts, not an installed package."""
import os
import sys

DIASCREEN_AUTO = os.environ.get("DIASCREEN_AUTO", os.path.expanduser(r"C:\Users\DELL\OneDrive - TechnoServe\Desktop\code\tools\DIAScreenAuto"))
if DIASCREEN_AUTO not in sys.path:
    sys.path.insert(0, DIASCREEN_AUTO)
