"""Resana Core's platform API as Masir calls it, with its own client credentials.

There is no pretend mode. Without ``CORE_API_URL`` and ``CORE_CLIENT_SECRET`` every call raises
``CoreError(503)``, and the caller tells the person the service is unavailable.
"""

import os
import re
import time
from typing import Any
from urllib.parse import quote
from uuid import UUID

import anyio
import httpx

PRODUCT = "masir"
_RETRYABLE = {502, 503, 504}


class CoreError(Exception):
    """Core refused or could not be reached. ``code`` is the machine name from Core's problem body."""

    def __init__(self, status: int, detail: str, code: str = "") -> None:
        super().__init__(detail)
        self.status, self.detail, self.code = status, detail, code


def path_id(field: str, value: object) -> str:
    """Validate one identifier before obtaining credentials or preparing a tool action."""
    text = str(value)
    if (
        isinstance(value, bool)
        or (field == "dsr_id" and not isinstance(value, str))
        or not isinstance(value, (str, int, UUID))
        or text in {".", ".."}
        or not re.fullmatch(r"[A-Za-z0-9_.:-]+", text)
    ):
        raise CoreError(422, f"Invalid identifier for {field}", "invalid_identifier")
    return quote(text, safe="")


def _unavailable() -> CoreError:
    return CoreError(503, "Resana Core is unavailable", "upstream_unavailable")


class CoreClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._base = os.environ.get("CORE_API_URL", "").rstrip("/")
        self._client_id = os.environ.get("CORE_CLIENT_ID", f"{PRODUCT}-api")
        self._secret = os.environ.get("CORE_CLIENT_SECRET", "")
        self._http = httpx.AsyncClient(transport=transport, timeout=10, headers={"User-Agent": f"{PRODUCT}-api"})
        self._token, self._expires = "", 0.0
        self._lock = anyio.Lock()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _bearer(self) -> str:
        async with self._lock:
            if self._token and time.monotonic() < self._expires - 60:
                return self._token
            response = await self._http.post(
                f"{self._base}/oauth/token",
                data={"grant_type": "client_credentials", "scope": "platform"},
                auth=(self._client_id, self._secret),
            )
            if response.is_error:
                raise _unavailable()
            body = response.json()
            self._token = str(body["access_token"])
            self._expires = time.monotonic() + float(body.get("expires_in", 300))
            return self._token

    async def call(
        self,
        method: str,
        path: str,
        *,
        org_id: str | None = None,
        key: str | None = None,
        retry: bool | None = None,
        timeout: float | None = None,
        **kwargs: Any,
    ) -> Any:
        """One request. ``key`` is the Idempotency-Key, which also makes a write safe to repeat."""
        if path.startswith("/ai/") and os.getenv("MASIR_AI_ENABLED", "true").strip().lower() not in {
            "true",
            "yes",
            "on",
            "1",
        }:
            raise CoreError(503, "AI is disabled for this deployment", "ai_disabled")
        if not self._base or not self._secret:
            raise _unavailable()
        safe = retry if retry is not None else method in {"GET", "PUT", "DELETE"} or key is not None
        attempts = 3 if safe else 1
        for attempt in range(1, attempts + 1):
            try:
                headers = {"Authorization": f"Bearer {await self._bearer()}"}
                if org_id:
                    headers["X-Resana-Org"] = org_id
                if key:
                    headers["Idempotency-Key"] = key
                extra: dict[str, Any] = {"timeout": timeout} if timeout else {}
                response = await self._http.request(
                    method, f"{self._base}/platform/v1{path}", headers=headers, **extra, **kwargs
                )
            except httpx.TransportError as exc:
                if attempt == attempts:
                    raise _unavailable() from exc
                await anyio.sleep(0.2 * 2**attempt)
                continue
            if response.status_code in _RETRYABLE and attempt < attempts:
                await anyio.sleep(0.2 * 2**attempt)
                continue
            if response.is_error:
                try:
                    problem = response.json()
                except ValueError:
                    problem = {}
                if not isinstance(problem, dict):
                    problem = {}
                raise CoreError(
                    response.status_code,
                    str(problem.get("detail") or problem.get("title") or "Resana Core refused the request"),
                    str(problem.get("code") or "").removeprefix("CORE_").lower(),  # Core writes CORE_ORG_NOT_INSTALLED
                )
            return response.json() if response.content else None
        raise _unavailable()

    # people and organisations
    async def user(self, user_id: str) -> dict[str, Any]:
        return dict(await self.call("GET", f"/users/{path_id('user_id', user_id)}"))

    async def entitlements(self, org_id: str) -> dict[str, Any]:
        return dict(await self.call("GET", "/entitlements", params={"org_id": org_id}))

    async def report_usage(self, *, org_id: str, unit: str, quantity: int, key: str) -> None:
        await self.call("POST", "/usage", key=key, json={"org_id": org_id, "unit": unit, "quantity": quantity})

    # messages
    async def notify(
        self, *, user_id: str, kind: str, title: dict[str, str], body: dict[str, str], link: str, key: str
    ) -> None:
        """In Core's inbox. ``title`` and ``body`` are ``{"fa": …, "en": …}``."""
        await self.call(
            "POST",
            "/notifications",
            key=key,
            json={"user_ids": [user_id], "kind": kind, "title": title, "body": body, "link": link},
        )

    async def send_email(self, *, to: str, subject: str, body: str, key: str, locale: str = "fa") -> None:
        await self.call(
            "POST",
            "/messages",
            key=key,
            json={
                "channel": "email",
                "to": to,
                "subject": subject,
                "body": body,
                "locale": locale,
                "transactional": True,
                "retain_recipient": False,
            },
        )

    # files
    async def store_file(
        self, *, name: str, content_type: str, data: bytes, purpose: str, org_id: str | None = None
    ) -> dict[str, Any]:
        """``{file_id, scan, …}``. Do not hand a file on until its scan is clean or skipped."""
        form = {"purpose": purpose, **({"org_id": org_id} if org_id else {})}
        return dict(
            await self.call(
                "POST", "/files/direct", org_id=org_id, data=form, files={"file": (name, data, content_type)}
            )
        )

    async def file_url(self, file_id: str, *, ttl: int = 300, download: bool = False) -> str:
        body = await self.call("GET", f"/files/{path_id('file_id', file_id)}/url", params={"ttl": ttl, "download": download})
        return str(body["url"])

    async def delete_file(self, file_id: str) -> None:
        try:
            await self.call("DELETE", f"/files/{path_id('file_id', file_id)}")
        except CoreError as exc:
            if exc.status != 404:  # already gone is the goal
                raise

    async def parse_document(self, *, file_id: str, kind: str, locale: str = "fa") -> dict[str, Any]:
        return dict(
            await self.call(
                "POST",
                "/documents/parse",
                retry=True,
                timeout=60,
                json={"file_id": file_id, "kind": kind, "retain": True, "locale": locale},
            )
        )

    async def transcribe(self, *, file_id: str, language: str = "fa") -> str:
        body = await self.call(
            "POST", "/ai/audio/transcriptions", timeout=60, json={"file_id": file_id, "language": language}
        )
        return str(body["text"])

    # payments: always an organisation's (the person's chosen workspace), always in rials
    async def checkout(self, *, org_id: str, item: str, amount_irr: int, return_url: str, key: str) -> dict[str, Any]:
        """``{id, url, status}``. Core announces the payment with ``core.invoice.paid`` (``payment_id``)."""
        return dict(
            await self.call(
                "POST",
                "/checkout-sessions",
                org_id=org_id,
                key=key,
                json={"item": item, "amount": amount_irr, "org_id": org_id, "return_url": return_url},
            )
        )

    # agents
    async def policy(
        self,
        *,
        agent: str,
        subject: str,
        action: str,
        org_id: str | None,
        tool_class: str | None = None,
        run_id: str | None = None,
        content: dict[str, Any] | None = None,
    ) -> tuple[str, str | None]:
        """``allow``, ``approval`` or ``deny``, and the approval it rests on. An approval counts exactly once.

        ``content`` is what the assistant asked for, word for word: an approval of something else does not
        cover it. ``request_approval`` must carry the same object as its ``payload``."""
        body = await self.call(
            "POST",
            "/policies/check",
            org_id=org_id,
            json={
                "agent": agent,
                "subject": subject,
                "action": action,
                "org_id": org_id,
                **({"tool_class": tool_class} if tool_class else {}),
                **({"run_id": run_id} if run_id else {}),
                **({"arguments": content} if content is not None else {}),
            },
        )
        return str(body["decision"]), body.get("approval_id")

    async def request_approval(
        self, *, agent: str, subject: str, action: str, summary: str, payload: dict[str, Any], org_id: str | None
    ) -> str:
        body = await self.call(
            "POST",
            "/approvals",
            org_id=org_id,
            json={
                "agent": agent,
                "subject": subject,
                "action": action,
                "summary": summary,
                "payload": payload,
                "org_id": org_id,
            },
        )
        return str(body.get("approval_id") or body["id"])

    # privacy and audit
    async def dsr_result(self, *, dsr_id: str, summary: dict[str, Any], export_file_id: str | None = None) -> None:
        await self.call(
            "POST",
            f"/dsr/{path_id('dsr_id', dsr_id)}/result",
            retry=True,
            json={"status": "completed", "summary": summary, "export_file_id": export_file_id},
        )

    async def audit(self, entry: dict[str, Any]) -> None:
        """One entry. Its key lets Core notice an entry that arrives twice; the outbox is what tries again."""
        await self.call("POST", "/audit", key=entry["meta"]["entry_id"], retry=False, json={"events": [entry]})


_client: CoreClient | None = None


def get_core_client() -> CoreClient:
    global _client
    if _client is None:
        _client = CoreClient()
    return _client
