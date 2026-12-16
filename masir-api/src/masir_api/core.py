"""The Core calls only Masir makes, on top of the shared client."""

import logging
import re
import time
from typing import Any
from uuid import uuid4

import httpx

from masir_api import core_client
from masir_api.core_client import CoreClient, CoreError, path_id

logger = logging.getLogger(__name__)
JOB_PAGES = 10


class MasirCore(CoreClient):
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        super().__init__(transport)
        self._default_plan: tuple[float, dict[str, Any]] | None = None

    async def as_person(self, token: str, path: str) -> Any:
        """Read a person's own record with the token they sent. Masir's own credentials are not used."""
        if not self._base:
            raise CoreError(503, "Resana Core is unavailable", "upstream_unavailable")
        try:
            response = await self._http.get(
                f"{self._base}/platform/v1{path}", headers={"Authorization": f"Bearer {token}"}
            )
        except httpx.TransportError as exc:
            raise CoreError(503, "Resana Core is unavailable", "upstream_unavailable") from exc
        if response.is_error:
            raise CoreError(response.status_code, "Resana Core refused the request")
        return response.json()

    async def public(self, url: str, params: dict[str, Any]) -> Any:
        """A sibling product's public route, without any credential. ``None`` when it does not answer."""
        try:
            response = await self._http.get(url, params=params, timeout=4)
            return None if response.is_error else response.json()
        except (httpx.HTTPError, ValueError) as exc:
            asked = httpx.URL(url)
            logger.warning("%s%s did not answer: %s", asked.netloc.decode(), asked.path, type(exc).__name__)
            return None

    async def relation(self, *, org_id: str, user_id: str, relation: str) -> bool:
        """Does this person hold ``relation`` in the organisation? ``member`` is any membership."""
        body = await self.call(
            "POST",
            "/authz/check",
            org_id=org_id,
            retry=True,
            json={"user": user_id, "relation": relation, "org": org_id},
        )
        return bool(body.get("allowed"))

    async def default_plan(self) -> dict[str, Any]:
        """The plan a person has without a paying organisation, as Core publishes it."""
        if self._default_plan and time.monotonic() < self._default_plan[0]:
            return self._default_plan[1]
        body = await self.call("GET", "/plans", params={"product": core_client.PRODUCT})
        items = [p for p in body.get("items", []) if p.get("default")] or body.get("items", [])
        if not items:
            raise CoreError(503, "Masir has no plan in Resana Core", "no_plan")
        self._default_plan = (time.monotonic() + 300, dict(items[0]))
        return self._default_plan[1]

    async def jobs(self, query: str, *, posted_days: int, city: str | None = None) -> list[dict[str, Any]]:
        """Published job postings for a query, all pages up to a fixed ceiling."""
        found: dict[str, dict[str, Any]] = {}
        for page in range(1, JOB_PAGES + 1):
            body = await self.call(
                "GET",
                "/search/jobs",
                params={
                    "q": query,
                    "posted_days": posted_days,
                    "page": page,
                    "per_page": 50,
                    **({"city": city} if city else {}),
                },
            )
            items = body.get("items", [])
            found.update({str(item["id"]): item for item in items})
            if len(items) < 50:
                break
        return list(found.values())

    async def chat(
        self, messages: list[dict[str, str]], *, org_id: str | None, schema: dict[str, Any], timeout: float = 30
    ) -> str:
        """One answer in the shape of ``schema``. Core picks a model that can keep to it and checks the answer."""
        body = await self.call(
            "POST",
            "/ai/chat/completions",
            org_id=org_id,
            timeout=timeout,
            json={
                "messages": messages,
                "org_id": org_id,
                "temperature": 0.2,
                "route": "fast",  # a few sentences: a model that thinks for a minute adds nothing
                "max_tokens": 2000,  # what a model thinks counts too, and 600 cut the answer off
                "response_format": {
                    "type": "json_schema",
                    "json_schema": {"name": "answer", "strict": True, "schema": schema},
                },
            },
        )
        return str(body["choices"][0]["message"]["content"] or "")

    async def remind(
        self, *, user_id: str, title: str, text: str, link: str, channels: list[str], kind: str, key: str
    ) -> str:
        """One reminder through Core, which holds the addresses. Masir never sees a phone number."""
        body = await self.call(
            "POST",
            "/notifications",
            key=key,
            json={
                "recipient": {"user_id": user_id},
                "data": {"title": title, "text": text, "link": link},
                "channels": channels,
                "failover": True,
                "respect_quiet_hours": True,
                "kind": kind,
                "topic": "learning",  # the row of the person's notice table in Core
            },
        )
        if all(part["status"] == "skipped" for part in body["deliveries"]):
            # Core answers 202 also when the person has no address for the channel
            raise CoreError(422, "Resana Core has no address for this channel", "not_delivered")
        return str(body["notification_id"])

    async def share_grant(self, *, user_id: str, org_id: str, cohort_id: str) -> str:
        body = await self.call(
            "POST",
            "/grants",
            org_id=org_id,
            # The client retries this operation with one key. A later opt-in must
            # not replay the grant that the member has already withdrawn.
            key=f"masir-org-share-{uuid4().hex}",
            json={
                "user_id": user_id,
                "org_id": org_id,
                "purpose": "org_share",
                "resource": f"masir:cohort:{cohort_id}",
            },
        )
        grant_id = (body.get("grant_id") or body.get("id")) if isinstance(body, dict) else None
        if not isinstance(grant_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", grant_id):
            raise CoreError(503, "Core did not confirm consent")
        return grant_id

    async def withdraw_share(self, *, org_id: str, grant_id: str) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", grant_id):
            raise CoreError(422, "Invalid grant identifier")
        await self.call("DELETE", f"/grants/{path_id('grant_id', grant_id)}", org_id=org_id)

    async def organisation_name(self, org_id: str) -> str:
        body = await self.call("GET", f"/orgs/{path_id('org_id', org_id)}", org_id=org_id)
        return str(body.get("name") or org_id)


def get_core() -> MasirCore:
    """One client per process, shared with the modules that use the plain ``CoreClient``."""
    if not isinstance(core_client._client, MasirCore):
        core_client._client = MasirCore()
    return core_client._client
