"""ClaudeCodeClient runs the user's own Claude Code; a fake program stands in here."""

import asyncio
import json
import sys

import pytest

from api.clients import ClaudeCodeClient

FAKE = """#!{python}
import json, os, sys
prompt = sys.stdin.read()
seen = {{"args": sys.argv[1:], "prompt": prompt, "key": os.environ.get("ANTHROPIC_API_KEY")}}
open({log!r}, "w").write(json.dumps(seen))
for line in {lines!r}:
    print(line)
"""


def delta(text):
    return json.dumps(
        {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": text}}}
    )


def result(is_error=False, text=""):
    return json.dumps({"type": "result", "is_error": is_error, "result": text})


def fake(tmp_path, monkeypatch, lines):
    log = tmp_path / "seen.json"
    program = tmp_path / "claude"
    program.write_text(FAKE.format(python=sys.executable, log=str(log), lines=lines))
    program.chmod(0o755)
    monkeypatch.setenv("CLAUDE_CODE_BIN", str(program))
    return log


def collect(prompt="hi", model="haiku"):
    async def run():
        return [text async for text in ClaudeCodeClient().stream(prompt, model)]

    return asyncio.run(run())


def test_streams_text_with_tools_hooks_and_api_key_off(tmp_path, monkeypatch):
    log = fake(tmp_path, monkeypatch, [delta("Hel"), delta("lo"), result()])
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-be-used")

    assert collect() == ["Hel", "lo"]
    seen = json.loads(log.read_text())
    args = seen["args"]
    assert seen["prompt"] == "hi"
    assert seen["key"] is None
    assert args[args.index("--model") + 1] == "haiku"
    assert args[args.index("--tools") + 1] == ""
    assert args[args.index("--setting-sources") + 1] == ""
    assert "--strict-mcp-config" in args


def test_an_error_result_raises(tmp_path, monkeypatch):
    fake(tmp_path, monkeypatch, [result(is_error=True, text="usage limit reached")])
    with pytest.raises(RuntimeError, match="usage limit reached"):
        collect()


def test_stopping_without_a_result_raises(tmp_path, monkeypatch):
    fake(tmp_path, monkeypatch, [delta("half")])
    with pytest.raises(RuntimeError, match="without finishing"):
        collect()


def test_missing_program_says_so(monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_BIN", "/nonexistent/claude")
    with pytest.raises(RuntimeError, match="Claude Code was not found"):
        collect()


@pytest.mark.parametrize("config", ["generator.json", "openrouter/generator.json"])
def test_provider_is_offered_by_each_provider_list(config):
    from pathlib import Path

    path = Path(__file__).parents[2] / "api" / "config" / config
    assert json.loads(path.read_text())["providers"]["claude-code"]["default_model"] == "haiku"


def test_silence_is_reported_in_words(tmp_path, monkeypatch):
    program = tmp_path / "claude"
    program.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(30)\n")
    program.chmod(0o755)
    monkeypatch.setenv("CLAUDE_CODE_BIN", str(program))
    monkeypatch.setattr("api.clients.claude_code.IDLE_TIMEOUT", 0.2)

    with pytest.raises(RuntimeError, match="sent nothing for"):
        collect()


def test_a_leading_no_think_marker_is_not_sent_as_a_command(tmp_path, monkeypatch):
    log = fake(tmp_path, monkeypatch, [result()])
    collect("/no_think Write the page.")
    assert json.loads(log.read_text())["prompt"] == "Write the page."
