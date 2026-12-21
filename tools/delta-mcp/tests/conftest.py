from pathlib import Path

import pytest

HEADER = "Class,Identifiers,Address,Type,Initial Value,Comment"


def write_csv(path: Path, rows: list[str], crlf: bool = True) -> Path:
    nl = "\r\n" if crlf else "\n"
    path.write_bytes((nl.join([HEADER] + rows) + nl).encode("ascii"))
    return path


@pytest.fixture
def mini_project(tmp_path: Path) -> Path:
    """A small, clean project in the user's layout."""
    d = tmp_path / "prj"
    d.mkdir()
    (d / "E_machinemode.st").write_text("TYPE E_machinemode :\n(\n MODE_ESTOP := 0,\n MODE_AUTO := 2\n);\nEND_TYPE\n")
    write_csv(d / "INPUTS.CSV", ["VAR,i_xEStop,X0.0,BOOL,,E-stop", "VAR,i_xStart,X0.1,BOOL,,Start"])
    write_csv(d / "OUTPUTS.CSV", ["VAR,q_xVSD1_Run,Y0.3,BOOL,,VSD1", "VAR,q_xTrippedLamp,Y0.0,BOOL,,Lamp"])
    write_csv(d / "GVL_HMI.csv", ["VAR,hmi_wPulseTime,D1,WORD,2,Pulse x100 ms", "VAR,hmi_diCount,D6,DINT,,Count (D6-D7)"])
    (d / "FB_Pulse.st").write_text(
        "(* pulse *)\nIF i_xTrigger AND NOT xOld THEN\n    xActive := TRUE;\nEND_IF;\nxOld := i_xTrigger;\n"
        "IF xActive THEN\n    TMR(T0, i_wTime);\n    IF T0 THEN xActive := FALSE; T0 := FALSE; END_IF;\nEND_IF;\nq_xPulse := xActive;\n")
    write_csv(d / "FB_Pulse_Vars.csv", ["VAR_INPUT,i_xTrigger,,BOOL,,", "VAR_INPUT,i_wTime,,WORD,,",
                                        "VAR_OUTPUT,q_xPulse,,BOOL,,", "VAR,xOld,,BOOL,,", "VAR,xActive,,BOOL,,"])
    (d / "Main.st").write_text(
        "IF SM402 THEN m_etMode := E_machinemode.MODE_ESTOP; END_IF;\n"
        "FB_Pulse_Instance_1(i_xTrigger := i_xStart, i_wTime := hmi_wPulseTime, q_xPulse => m_xPulse);\n"
        "q_xVSD1_Run := m_xPulse AND i_xEStop;\n"
        "q_xTrippedLamp := NOT i_xEStop;\n"
        "D800.0 := NOT i_xEStop;\n"
        "IF m_xAllOutputsOff THEN\n    q_xVSD1_Run := FALSE;\nEND_IF;\n")
    write_csv(d / "Main_Local.csv", ["VAR,FB_Pulse_Instance_1,,FB_Pulse,,", "VAR,m_xPulse,,BOOL,,",
                                     "VAR,m_etMode,,E_machinemode,,", "VAR,m_xAllOutputsOff,,BOOL,,"])
    return d
