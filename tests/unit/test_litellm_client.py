"""LiteLLMClient must talk chat-completions to any OpenAI-compatible endpoint."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from adalflow.core.types import ModelType

from api.clients import LiteLLMClient


def test_constructs_and_uses_env_base_url(monkeypatch):
    monkeypatch.setenv("LITELLM_BASE_URL", "http://example.test/api/v1")

    client = LiteLLMClient()

    assert str(client.sync_client.base_url) == "http://example.test/api/v1/"


def test_llm_call_goes_to_chat_completions():
    client = LiteLLMClient(api_key="k", base_url="http://example.test")
    create = AsyncMock(return_value="stream")
    client.async_client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )

    api_kwargs = client.convert_inputs_to_api_kwargs(
        input="hi", model_kwargs={"model": "m", "stream": True}, model_type=ModelType.LLM
    )
    result = asyncio.run(
        client.acall(api_kwargs=api_kwargs, model_type=ModelType.LLM)
    )

    assert result == "stream"
    create.assert_awaited_once_with(
        model="m", stream=True, messages=[{"role": "user", "content": "hi"}]
    )
