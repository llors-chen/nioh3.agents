import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import anyio
import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.memory import create_connected_server_and_client_session

from nioh.mcp.server import create_server
from tests.mcp.support import make_service, sample_docs

ROOT = Path(__file__).resolve().parents[2]
TOOLS = {
    "search_knowledge",
    "ask_nioh",
    "recommend_build",
    "find_affixes",
    "lookup_equipment",
    "lookup_set_or_grace",
    "evaluate_loadout",
    "match_affix_lines",
    "recognize_screenshot",
    "search_graph",
}


def test_mcp_tools_resources_and_prompts():
    server = create_server(make_service())

    async def scenario():
        async with create_connected_server_and_client_session(server) as session:
            init = await session.initialize()
            assert init.serverInfo.name == "nioh3-agents"
            assert init.instructions and "本地优先" in init.instructions
            tools = await session.list_tools()
            assert {tool.name for tool in tools.tools} == TOOLS
            schema = next(t for t in tools.tools if t.name == "search_knowledge").inputSchema
            assert "question" in schema["properties"]
            result = await session.call_tool("search_knowledge", {"question": "琢技"})
            assert not result.isError and result.structuredContent
            data = json.loads(result.content[0].text)
            assert data["hits"][0]["section"] == "琢技"
            result = await session.call_tool("recommend_build", {"goal": "刺击伤害"})
            data = json.loads(result.content[0].text)
            assert not result.isError and data["mode"] == "配装试算"
            assert "4.2%" in data["answer"] and data["request"]["goal"] == "刺击伤害"
            result = await session.call_tool("lookup_set_or_grace", {"name": "大黑天"})
            assert (
                json.loads(result.content[0].text)["matches"][0]["tiers"]["7件"] == "忍术威力 +83"
            )
            result = await session.call_tool("evaluate_loadout", {"style": "忍者", "choices": {}})
            assert not result.isError and "totals" in json.loads(result.content[0].text)
            bad = await session.call_tool("search_knowledge", {"question": "琢技", "source": "bad"})
            assert bad.isError and "source" in bad.content[0].text
            resources = await session.list_resources()
            uris = {str(resource.uri) for resource in resources.resources}
            assert uris == {
                "nioh://status",
                "nioh://guide",
                "nioh://sources",
                "nioh://sets",
                "nioh://graces",
                "nioh://rules",
            }
            templates = await session.list_resource_templates()
            assert any(
                template.uriTemplate == "nioh://equipment/{style}/{slot}"
                for template in templates.resourceTemplates
            )
            status = await session.read_resource("nioh://status")
            assert json.loads(status.contents[0].text)["mcp_tools"] == 10
            equipment = await session.read_resource(
                "nioh://equipment/%E6%AD%A6%E5%A3%AB/%E6%89%8B%E8%87%82"
            )
            assert json.loads(equipment.contents[0].text)["items"][0]["item"] == "恶鬼手甲"
            prompts = await session.list_prompts()
            assert {prompt.name for prompt in prompts.prompts} == {
                "answer_with_nioh",
                "build_with_nioh",
                "review_screenshot",
            }
            prompt = await session.get_prompt("answer_with_nioh", {"question": "琢技怎么充能"})
            assert "ask_nioh" in prompt.messages[0].content.text

    anyio.run(scenario)


def _snapshot(tmp_path):
    path = tmp_path / "knowledge.json"
    path.write_text(
        json.dumps({"docs": sample_docs(), "updated": "2026-01-01T00:00:00+00:00"}),
        encoding="utf8",
    )
    return path


def _child_env():
    return {**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}


def test_mcp_stdio_transport(tmp_path):
    snapshot = _snapshot(tmp_path)

    async def scenario():
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "nioh.mcp", "--offline", "--data", str(snapshot)],
            cwd=str(ROOT),
            env=_child_env(),
        )
        async with (
            stdio_client(params) as (read, write),
            ClientSession(read, write) as session,
        ):
            init = await session.initialize()
            assert init.serverInfo.name == "nioh3-agents"
            names = {tool.name for tool in (await session.list_tools()).tools}
            assert names == TOOLS
            result = await session.call_tool("search_knowledge", {"question": "琢技"})
            assert not result.isError and json.loads(result.content[0].text)["total"] == 1
            answer = await session.call_tool("ask_nioh", {"question": "琢技如何充能？"})
            assert "琢技测试充能" in json.loads(answer.content[0].text)["answer"]

    anyio.run(scenario)


def _free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def test_mcp_streamable_http_transport(tmp_path):
    snapshot = _snapshot(tmp_path)
    port = _free_port()
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "nioh.mcp",
            "--http",
            "--port",
            str(port),
            "--offline",
            "--data",
            str(snapshot),
        ],
        cwd=str(ROOT),
        env=_child_env(),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            if proc.poll() is not None:
                pytest.fail("MCP HTTP server exited early")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        else:
            pytest.fail("MCP HTTP server did not start")

        async def scenario():
            async with (
                streamable_http_client(f"http://127.0.0.1:{port}/mcp") as (
                    read,
                    write,
                    _,
                ),
                ClientSession(read, write) as session,
            ):
                init = await session.initialize()
                assert init.serverInfo.name == "nioh3-agents"
                tools = await session.list_tools()
                assert {tool.name for tool in tools.tools} == TOOLS
                result = await session.call_tool("search_knowledge", {"question": "琢技"})
                assert not result.isError
                assert json.loads(result.content[0].text)["total"] == 1

        anyio.run(scenario)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=8)
