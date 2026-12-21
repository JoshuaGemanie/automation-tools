from delta_mcp.server import mcp

EXPECTED = {"check_project", "check_file", "import_order", "explain_compile_error", "remember_compile_error",
            "find_tags", "free_addresses", "compare_fb_copies", "compare_project_tags", "plc_status", "plc_read", "plc_read_tags", "plc_write"}


async def test_tools_registered():
    tools = await mcp.list_tools()
    assert {t.name for t in tools} == EXPECTED
    write = next(t for t in tools if t.name == "plc_write")
    assert write.annotations.destructive_hint is True


async def test_call_check_project(mini_project):
    res = await mcp.call_tool("check_project", {"folder": str(mini_project)})
    assert not res.is_error
    text = res.content[0].text
    assert '"error": 0' in text


async def test_call_explain(mini_project):
    res = await mcp.call_tool("explain_compile_error", {"message": "0500.0203 Unknown error",
                                                        "st_file": str(mini_project / "Main.st"), "line": 2})
    assert "Re-import" in res.content[0].text and ">>" in res.content[0].text
