from types import SimpleNamespace

from delta_mcp.stcheck import DutInfo, check_body, parse_dut, tokenize


def decl(*names):
    return {n.upper(): SimpleNamespace(name=n) for n in names}


def codes(res):
    return [i.code for i in res.issues]


def test_comments_and_strings_ignored():
    src = "(* m_xNope (* nested *) still comment *)\n// m_xAlsoNope\nm_xA := TRUE; (* tail *)\n"
    r = check_body(src, decl("m_xA"))
    assert codes(r) == []


def test_undeclared_with_suggestion():
    r = check_body("m_xRunning := m_xRuning;\n", decl("m_xRunning"))
    msgs = [i.message for i in r.issues]
    assert codes(r) == ["ST-UNDECLARED"] and "did you mean 'm_xRunning'" in msgs[0]
    assert r.issues[0].line == 1


def test_named_args_members_devices_enums():
    src = ("FB_X_1(i_xRun := m_xA, q_xDone => m_xB);\n"
           "m_xC := FB_X_1.q_xDone AND X1.6 AND NOT M216 AND D800.3 AND SM402;\n"
           "IF m_etMode = E_mode.MODE_AUTO THEN m_xA := T4; END_IF;\n")
    dut = DutInfo({"E_mode"}, {"MODE_AUTO"})
    r = check_body(src, decl("FB_X_1", "m_xA", "m_xB", "m_xC", "m_etMode"), dut)
    assert codes(r) == []


def test_bad_devices():
    r = check_body("m_xA := X1 OR X1.16 OR M9000;\n", decl("m_xA"))
    assert codes(r).count("ST-DEVICE") == 3


def test_unknown_function_vs_instruction():
    r = check_body("MOV(m_wA, D10);\nm_wA := INT_TO_WORD(m_iB);\nFoo(1);\n", decl("m_wA", "m_iB"))
    assert [i.message for i in r.issues] == ["Unknown function / FB instance 'Foo' - add it to a variable table (CSV) and import it"]


def test_tmr_unconditional():
    r = check_body("TMR(m_tmrA, D1);\nIF m_xGo THEN TMR(m_tmrB, D1); END_IF;\n", decl("m_tmrA", "m_tmrB", "m_xGo"))
    assert codes(r) == ["ST-TMR-UNCOND"]


def test_unclosed_block_and_comment():
    r = check_body("IF m_xA THEN\n m_xA := FALSE;\n(* open\n", decl("m_xA"))
    assert "ST-BLOCK" in codes(r) and "ST-COMMENT" in codes(r)


def test_offblock_rules():
    src = ("q_xRun := m_xGo;\nq_xHeld := FALSE;\nq_xFaultLamp := m_xGo;\nq_xValve := m_xGo;\n"
           "IF m_xAllOutputsOff THEN\n  q_xRun := FALSE;\nEND_IF;\nq_xValve := TRUE;\n")
    names = decl("q_xRun", "q_xHeld", "q_xFaultLamp", "q_xValve", "m_xGo", "m_xAllOutputsOff")
    r = check_body(src, names, y_outputs={"Q_XRUN", "Q_XHELD", "Q_XFAULTLAMP", "Q_XVALVE"})
    c = codes(r)
    assert c.count("ST-OFFBLOCK") == 1 and "q_xValve" in r.issues[[i.code for i in r.issues].index("ST-OFFBLOCK")].message
    assert c.count("ST-AFTER-OFFBLOCK") == 1
    assert r.offblock == (5, 7)


def test_sm_clock_and_t_devices():
    r = check_body("m_xA := SM407;\nT10 := FALSE;\n", decl("m_xA"))
    assert codes(r) == ["ST-SM-CLOCK"] and r.t_devices == {"T10": 2}


def test_parse_dut():
    d = parse_dut("(* x *)\nTYPE E_m :\n( A := 0, B := 1 );\nEND_TYPE\n")
    assert d.types == {"E_m"} and d.values == {"A", "B"}
    assert parse_dut("m_xA := TRUE;") is None


def test_tokenize_lines():
    toks, _ = tokenize("a\n(* x\ny *)\nb")
    assert [(t.text, t.line) for t in toks] == [("a", 1), ("b", 4)]


def test_32bit_d_form_of_instruction():
    r = check_body("DPLSVC(1, m_diSpeed);\nDMOV(m_diA, m_diSpeed);\nINITC(2);\n", decl("m_diSpeed", "m_diA"))
    assert codes(r) == []
    r = check_body("DNOPE(1);\n", decl())
    assert codes(r) == ["ST-UNDECLARED"]
