"""Starts one of the plugin's MCP servers:  python run.py delta|atlantis|qet

delta and atlantis run in the venv that setup.ps1 makes (%LOCALAPPDATA%\\automation-tools\\venv), with their
source taken straight from this plugin, so `claude plugin update` updates them without reinstalling.
qet runs the qet_mcp.py that ships with the QElectroTech build (it finds QElectroTech next to itself).
Any setting below can be overridden by setting the variable before Claude starts.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
VENV_PY = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "automation-tools" / "venv" / "Scripts" / "python.exe"

def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    env = dict(os.environ)
    if name == "qet":
        qet_dir = Path(env.get("QET_DIR", r"C:\Program Files\QElectroTech"))
        script = qet_dir / "mcp" / "qet_mcp.py"
        env.setdefault("QET_BINARY", str(qet_dir / "bin" / "qelectrotech.exe"))
        env.setdefault("QET_MCP_WORKSPACE", str(Path.home() / "QET_Automation"))
        env.setdefault("QET_ENABLE_SCRIPTING", "1")
        if not script.is_file():
            sys.stderr.write(f"qet: {script} not found. Install the same QElectroTech build, or set QET_DIR.\n")
            return 1
        return subprocess.call([sys.executable, str(script)], env=env)
    if name not in ("delta", "atlantis"):
        sys.stderr.write("usage: run.py delta|atlantis|qet\n")
        return 2
    if not VENV_PY.is_file():
        sys.stderr.write(f"{name}: {VENV_PY} is missing. Run setup.ps1 from the plugin folder once.\n")
        return 1
    src = [str(TOOLS / "delta-mcp" / "src"), str(TOOLS / "atlantis_hub" / "src")]
    env["PYTHONPATH"] = os.pathsep.join(src + [env["PYTHONPATH"]] if env.get("PYTHONPATH") else src)
    env.setdefault("DIASCREEN_AUTO", str(TOOLS / "DIAScreenAuto"))
    if not env.get("DELTA_TARGETS") or env["DELTA_TARGETS"].startswith("${"):
        env["DELTA_TARGETS"] = "sim=127.0.0.1:10002"
    env.setdefault("DELTA_DEFAULT_TARGET", "sim")
    env.setdefault("DELTA_WRITE_ALLOW_SIM", "M0-M8191,D0-D29999")
    env.setdefault("DELTA_WRITE_ALLOW_PLC", "")      # real PLC: read only
    module = "delta_mcp" if name == "delta" else "atlantis_hub.server"
    return subprocess.call([str(VENV_PY), "-m", module], env=env)

if __name__ == "__main__":
    sys.exit(main())
