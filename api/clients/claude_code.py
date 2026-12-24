"""Generate text with the user's own Claude Code and its existing login.

For personal use on the machine where you are signed in to Claude Code.
"""

import asyncio
import json
import os
import shutil
import tempfile
from collections.abc import AsyncIterator

# Longest wait for the next line of output before giving up.
IDLE_TIMEOUT = 600

SYSTEM_PROMPT = "You write accurate documentation about source code. Follow the instructions in the message."


class ClaudeCodeClient:
    """Runs `claude -p` for one reply, with nothing that could act on the machine."""

    async def stream(self, prompt: str, model: str) -> AsyncIterator[str]:
        program = shutil.which(os.environ.get("CLAUDE_CODE_BIN", "claude"))
        if not program:
            raise RuntimeError("Claude Code was not found. Install it and sign in, or set CLAUDE_CODE_BIN.")

        # An API key in the environment would be billed instead of the subscription.
        env = {k: v for k, v in os.environ.items() if k not in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")}

        # The prompt quotes repository files, so the model gets no tools, MCP
        # servers, hooks or project settings, and starts in an empty folder.
        with tempfile.TemporaryDirectory() as empty:
            process = await asyncio.create_subprocess_exec(
                program, "-p",
                "--model", model,
                "--tools", "",
                "--strict-mcp-config",
                "--setting-sources", "",
                "--disable-slash-commands",
                "--no-session-persistence",
                "--system-prompt", SYSTEM_PROMPT,
                "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL,
                cwd=empty,
                env=env,
                limit=16 * 1024 * 1024,  # one line can hold a whole reply
            )
            try:
                # The app's prompts start with a marker for local models. Claude
                # Code would read it as a slash command.
                process.stdin.write(prompt.removeprefix("/no_think ").encode())
                await process.stdin.drain()
                process.stdin.close()
                while line := await asyncio.wait_for(process.stdout.readline(), IDLE_TIMEOUT):
                    event = json.loads(line)
                    if event.get("type") == "stream_event":
                        delta = event["event"].get("delta", {})
                        if delta.get("type") == "text_delta":
                            yield delta["text"]
                    elif event.get("type") == "result":
                        if event.get("is_error"):
                            raise RuntimeError(event.get("result") or event.get("subtype") or "Claude Code failed")
                        return
                raise RuntimeError("Claude Code stopped without finishing its reply.")
            except asyncio.TimeoutError:
                raise RuntimeError(
                    f"Claude Code sent nothing for {IDLE_TIMEOUT} seconds. Check your connection "
                    "and that the computer did not sleep."
                ) from None
            finally:
                if process.returncode is None:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    await process.wait()
