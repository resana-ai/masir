"""A disabled deployment sends no text or audio to the gateway."""

import httpx
import pytest

from masir_api.core_client import CoreClient, CoreError


@pytest.mark.parametrize("setting", ["false", "off", "0", "invalid"])
async def test_ai_off_never_starts_an_http_request(monkeypatch: pytest.MonkeyPatch, setting: str) -> None:
    monkeypatch.setenv("MASIR_AI_ENABLED", setting)

    def unexpected(request: httpx.Request) -> httpx.Response:
        pytest.fail("The disabled AI client made a network request")

    client = CoreClient(httpx.MockTransport(unexpected))
    try:
        for path in ("/ai/chat/completions", "/ai/openai/v1/chat/completions", "/ai/audio/transcriptions"):
            with pytest.raises(CoreError) as caught:
                await client.call("POST", path, json={})
            assert (caught.value.status, caught.value.code) == (503, "ai_disabled")
    finally:
        await client.aclose()
