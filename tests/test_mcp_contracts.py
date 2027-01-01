"""Compare the MCP skills with the servers that they describe.

The server tests need a server executable and are skipped without one:

- NAMESIGNAL_MCP_SERVER: path of the NameSignal MCP server.
- MEDIAOPS_MCP_SERVER: path of the MediaOps command.
- MCP_HOSTED=1: permit requests to the hosted LLM Proxy endpoint.

Each test uses an invalid identity. No test signs in, uses credits, or starts a job.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import select
import subprocess
import time
import urllib.error
import urllib.request

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPLY_SECONDS = 40
LLM_PROXY = "https://llm-proxy-api.mprlab.com"


class Server:
    """Exchange JSON-RPC messages with a stdio MCP server."""

    def __init__(self, command: list[str], environment: dict[str, str]) -> None:
        self.process = subprocess.Popen(command, env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.identifier = 0

    def send(self, message: dict) -> None:
        self.process.stdin.write(json.dumps({"jsonrpc": "2.0", **message}) + "\n")
        self.process.stdin.flush()

    def request(self, method: str, parameters: dict) -> dict:
        self.identifier += 1
        self.send({"id": self.identifier, "method": method, "params": parameters})
        deadline = time.monotonic() + REPLY_SECONDS
        while time.monotonic() < deadline:
            if not select.select([self.process.stdout], [], [], 1)[0]:
                continue
            line = self.process.stdout.readline()
            assert line, f"The server closed the connection during {method}"
            message = json.loads(line)
            if message.get("id") == self.identifier:
                assert "error" not in message, message
                return message["result"]
        raise AssertionError(f"The server did not answer {method}")

    def connect(self) -> dict[str, dict]:
        """Complete the handshake and return the input schema of each tool."""
        self.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                    "clientInfo": {"name": "skills-contract-test", "version": "1"}})
        self.send({"method": "notifications/initialized"})
        return {tool["name"]: tool["inputSchema"] for tool in self.request("tools/list", {})["tools"]}

    def close(self) -> None:
        self.process.kill()
        self.process.communicate()


def executable(variable: str) -> str:
    path = os.environ.get(variable)
    if not path:
        pytest.skip(f"{variable} does not select a server")
    return path


@pytest.fixture
def namesignal(tmp_path: Path):
    server = Server([executable("NAMESIGNAL_MCP_SERVER"), "--api-origin", "https://namesignal-api.mprlab.com"],
                    {"PATH": os.environ["PATH"], "HOME": str(tmp_path),
                     "TAUTH_SESSION_COOKIE_NAME": "app_session_namesignal",
                     "NAMESIGNAL_SESSION_COOKIE": "invalid-test-session"})
    yield server
    server.close()


@pytest.fixture
def mediaops(tmp_path: Path):
    command = executable("MEDIAOPS_MCP_SERVER")
    configuration = tmp_path / "client.yml"
    configuration.write_text("api:\n  base_url: https://mediaops-api.mprlab.com\n  bearer_token: invalid-test-token\n")
    server = Server([command, "--config", str(configuration), "mcp", "serve", "--workspace-root", str(tmp_path)],
                    {"PATH": os.environ["PATH"], "HOME": str(tmp_path)})
    yield server
    server.close()


def skill_text(skill: str) -> str:
    return "\n".join(path.read_text() for path in sorted((ROOT / skill).rglob("*.md")))


def test_namesignal_skill_matches_the_server(namesignal: Server) -> None:
    tools = namesignal.connect()
    text = skill_text("namesignal")
    named = set(re.findall(r"`((?:searches|names|balance|pricing|settings)_[a-z]+)`", text))
    assert named == set(tools)
    for tool, arguments in {
        "searches_create": {"request_id", "business_description", "quoted_names", "quoted_credits"},
        "names_check": {"request_id", "quoted_names", "quoted_credits"},
    }.items():
        assert arguments <= set(tools[tool]["required"])
        assert all(f"`{argument}`" in text for argument in arguments)
    result = namesignal.request("tools/call", {"name": "balance_get", "arguments": {}})
    assert result["isError"] is True
    assert "sign in" in result["content"][0]["text"].lower()


def test_mediaops_skill_matches_the_server(mediaops: Server) -> None:
    tools = mediaops.connect()
    text = skill_text("mediaops-mcp")
    named = set(re.findall(r"`(mediaops\.[a-z_.]+)`", text))
    assert named and named <= set(tools)
    request = tools["mediaops.jobs.create"]["properties"]["request"]
    assert {"operation", "arguments", "inputs", "dry_run"} == set(request["required"])
    assert {"confirm_provider_spend", "confirm_mutation"} <= set(request["properties"])
    result = mediaops.request("tools/call", {"name": "mediaops.workflows.list", "arguments": {}})
    assert result["isError"] is True
    assert result["structuredContent"]["error"]["code"]


def test_hosted_llm_proxy_starts_authorization() -> None:
    if os.environ.get("MCP_HOSTED") != "1":
        pytest.skip("MCP_HOSTED does not permit hosted requests")
    request = urllib.request.Request(f"{LLM_PROXY}/mcp", method="POST", data=b'{"jsonrpc":"2.0","id":1,"method":"ping"}',
                                     headers={"Content-Type": "application/json", "User-Agent": "skills-contract-test",
                                              "Accept": "application/json, text/event-stream"})
    with pytest.raises(urllib.error.HTTPError) as failure:
        urllib.request.urlopen(request, timeout=REPLY_SECONDS)
    assert failure.value.code == 401
    metadata = re.search(r'resource_metadata="([^"]+)"', failure.value.headers["WWW-Authenticate"])[1]
    metadata_request = urllib.request.Request(metadata, headers={"User-Agent": "skills-contract-test"})
    with urllib.request.urlopen(metadata_request, timeout=REPLY_SECONDS) as response:
        resource = json.load(response)
    assert resource["resource"] == f"{LLM_PROXY}/mcp"
    assert resource["authorization_servers"]
