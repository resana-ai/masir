"""Core identities stay in one segment, before token exchange and on the wire."""

import httpx
import pytest

from masir_api.core_client import CoreClient, CoreError

OUTSIDE = ("", ".", "..", "a/b", "a\\b", "a?b", "a#b", "a b", "a\n", "../", "%2e%2e%2f", "a%3Ab")


@pytest.mark.parametrize("bad", OUTSIDE)
@pytest.mark.asyncio
async def test_invalid_identifiers_stop_before_credentials(monkeypatch: pytest.MonkeyPatch, bad: str) -> None:
    attempted: list[str] = []

    def reject(req: httpx.Request) -> httpx.Response:
        attempted.append(req.url.path)
        return httpx.Response(400, json={})

    monkeypatch.setenv("CORE_API_URL", "https://core.invalid")
    monkeypatch.setenv("CORE_CLIENT_SECRET", "test-only")
    client = CoreClient(transport=httpx.MockTransport(reject))
    try:
        for method, name in (
            (client.user, "user_id"),
            (client.file_url, "file_id"),
            (client.delete_file, "file_id"),
        ):
            with pytest.raises(CoreError) as exc:
                await method(bad)
            assert exc.value.status == 422 and name in exc.value.detail
        with pytest.raises(CoreError) as exc:
            await client.dsr_result(dsr_id=bad, summary={})
        assert exc.value.status == 422 and "dsr_id" in exc.value.detail
        assert not attempted
    finally:
        await client.aclose()


@pytest.mark.asyncio
async def test_valid_key_is_encoded_exactly_once(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, bytes]] = []

    def inspect(req: httpx.Request) -> httpx.Response:
        if req.url.path == "/oauth/token":
            return httpx.Response(200, json={"access_token": "test-only", "expires_in": 600})
        seen.append((req.method, req.url.raw_path.split(b"?")[0]))
        return httpx.Response(200, json={"url": "https://files.invalid"})

    monkeypatch.setenv("CORE_API_URL", "https://core.invalid")
    monkeypatch.setenv("CORE_CLIENT_SECRET", "test-only")
    client = CoreClient(transport=httpx.MockTransport(inspect))
    try:
        identifier = "id:9b-1_x.2"
        await client.user(identifier)
        await client.file_url(identifier)
        await client.delete_file(identifier)
        await client.dsr_result(dsr_id=identifier, summary={})
        assert seen == [
            ("GET", b"/platform/v1/users/id%3A9b-1_x.2"),
            ("GET", b"/platform/v1/files/id%3A9b-1_x.2/url"),
            ("DELETE", b"/platform/v1/files/id%3A9b-1_x.2"),
            ("POST", b"/platform/v1/dsr/id%3A9b-1_x.2/result"),
        ]
    finally:
        await client.aclose()
