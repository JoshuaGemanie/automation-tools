import json

from helpers import FIXTURE_DPA, make_dia_project, node

from atlantis_hub.server import mcp

EXPECTED = {"signal_list", "check_signals", "hmi_bind_preview"}


def data(res):
    assert not res.is_error, res.content[0].text
    return json.loads(res.content[0].text)


async def test_tools_listed():
    tools = await mcp.list_tools()
    assert {t.name for t in tools} == EXPECTED
    assert all(t.annotations.read_only_hint for t in tools)


async def test_signal_list(tmp_path):
    prj = make_dia_project(tmp_path, {"T": [node("hmi_xA", "BOOL", "M220"), node("q_x", "BOOL", "Y0.1")]})
    d = data(await mcp.call_tool("signal_list", {"project": str(prj)}))
    assert {r["tag"] for r in d["rows"]} == {"hmi_xA", "q_x"}


async def test_signal_list_problems_only(tmp_path):
    prj = make_dia_project(tmp_path, {"T": [node("a1", "BOOL", "M1"), node("a2", "BOOL", "M1"), node("b", "BOOL", "M2")]})
    d = data(await mcp.call_tool("signal_list", {"project": str(prj), "problems_only": True}))
    assert {r["tag"] for r in d["rows"]} == {"a1", "a2"}


async def test_check_signals_counts(tmp_path):
    prj = make_dia_project(tmp_path, {"T": [node("a1", "BOOL", "M1"), node("a2", "BOOL", "M1"), node("b", "BOOL", "M2")]})
    d = data(await mcp.call_tool("check_signals", {"project": str(prj)}))
    assert d["counts"] == {"shared_address": 2} and d["signals"] == 3
    assert {r["tag"] for r in d["problems"]} == {"a1", "a2"}


async def test_hmi_bind_preview(tmp_path):
    prj = make_dia_project(tmp_path, {"Default_Tag_Table": [node("hmi_xL1", "BOOL", "M260")]})
    d = data(await mcp.call_tool("hmi_bind_preview", {"dpa": str(FIXTURE_DPA), "tags": str(prj)}))
    assert d["bound"] == 1 and "M400" in d["no_tag"]


async def test_bind_preview_bad_tags_path_is_a_tool_error(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    import pytest
    from mcp.server.mcpserver.exceptions import UnexpectedToolError
    with pytest.raises(UnexpectedToolError) as e:   # an ordinary tool error, not SystemExit (which ends the server)
        await mcp.call_tool("hmi_bind_preview", {"dpa": str(FIXTURE_DPA), "tags": str(empty)})
    assert isinstance(e.value.__cause__, ValueError) and "DiaTag" in str(e.value.__cause__)


async def test_hmi_bind_preview_warns_without_dia_tag_source(tmp_path):
    prj = make_dia_project(tmp_path, {"Default_Tag_Table": [node("hmi_xL1", "BOOL", "M260")]})
    d = data(await mcp.call_tool("hmi_bind_preview", {"dpa": str(FIXTURE_DPA), "tags": str(prj)}))
    assert any("DIATagResource=0" in w for w in d["warnings"])
