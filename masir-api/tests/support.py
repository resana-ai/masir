"""Signed tokens, a stand-in for Core's HTTP API and a small catalogue."""

import json
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import httpx
import jwt
import yaml
from cryptography.hazmat.primitives.asymmetric import rsa
from sqlalchemy import select

from masir_api.database import session_scope
from masir_api.models import (
    LearningResource,
    OutboxEvent,
    ResourceProvider,
    ResourceSkillTag,
    Role,
    RoleSkillRequirement,
    Skill,
)
from masir_api.services.outbox import AUDIT
from masir_api.utils.jalali import get_jalali_week_info


def week(ahead: int = 0) -> str:
    """The Jalali week some weeks from now, as ``1405/28``."""
    year, number, _ = get_jalali_week_info(date.today() + timedelta(weeks=ahead))
    return f"{year}/{number}"


def week_code(ahead: int = 0) -> str:
    return get_jalali_week_info(date.today() + timedelta(weeks=ahead))[2]


KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = KEY.public_key()
PERSON_SCOPES = (
    "masir.roles:read masir.goals:read masir.goals:write masir.resources:write masir.settings:write masir.org:read"
)
STAFF_SCOPES = "masir.ops:read masir.ops:write"


def token(sub: str = "sara", *, key: Any = KEY, scope: str = PERSON_SCOPES, **claims: Any) -> str:
    now = int(time.time())
    body = {
        "iss": "https://core.test",
        "aud": "resana",
        "sub": sub,
        "iat": now,
        "exp": now + 300,
        "scope": scope,
        **claims,
    }
    return jwt.encode({k: v for k, v in body.items() if v is not None}, key, algorithm="RS256")


def auth(sub: str = "sara", *, org: str | None = None, **claims: Any) -> dict[str, str]:
    headers = {"Authorization": f"Bearer {token(sub, **claims)}"}
    return headers | ({"X-Resana-Org": org} if org else {})


def agent(sub: str = "sara", **claims: Any) -> dict[str, str]:
    """Resana's own assistant acting for the person, as Core's token exchange describes a run."""
    act = {"sub": "resana-core", "run": "run-1", "agent": "coach"}
    return auth(sub, **{"aud": "masir", "token_type": "exchanged", "azp": "resana-core", "act": act, **claims})


def outside_app(sub: str = "sara", **claims: Any) -> dict[str, str]:
    """An app the person connected to Resana's gateway: the same exchange, but its own client asked first."""
    return agent(sub, azp="app_1", **claims)


class FakeCore:
    """Answers the Core routes Masir uses, in the shapes of Core's own code. Records what was sent."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str, Any]] = []
        self.keys: list[str | None] = []  # the Idempotency-Key of each call
        self.status: dict[str, int] = {}
        self.relations: dict[tuple[str, str], str] = {}
        self.entitlements: dict[str, dict[str, Any]] = {}
        self.jobs: list[dict[str, Any]] = []
        self.users: dict[str, dict[str, Any]] = {}
        self.chat = ""
        self.not_installed = False  # the organisation has not switched Masir on
        self.not_json = 0  # so many answers of the model are refused by Core before Masir sees them
        self.delivery = "accepted"
        self.products: list[dict[str, Any]] = []
        self.public: dict[str, Any] = {}  # answers of sibling products, by "host/path"

    def sent(self, path: str) -> list[Any]:
        return [body for _, called, body in self.calls if called == path]

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.host != "core.test":
            return self._sibling(request)
        path = request.url.path.removeprefix("/platform/v1")
        kind = request.headers.get("content-type", "")
        body = json.loads(request.content) if kind.startswith("application/json") and request.content else None
        self.calls.append((request.method, path, body))
        self.keys.append(request.headers.get("idempotency-key"))
        for prefix, status in self.status.items():
            if path.startswith(prefix):
                return httpx.Response(status, json={"title": "refused", "detail": "refused by the test"})
        answer = self._refusal(path) or self._answer(request, path, body)
        return answer if isinstance(answer, httpx.Response) else httpx.Response(200, json=answer)

    def _refusal(self, path: str) -> httpx.Response | None:
        if path == "/ai/chat/completions" and self.not_json:
            self.not_json -= 1
            return httpx.Response(502, json={"title": "Bad Gateway", "code": "CORE_AI_INVALID_OUTPUT"})
        if self.not_installed and path in {"/entitlements", "/authz/check"}:
            return httpx.Response(403, json={"title": "Org not installed", "code": "CORE_ORG_NOT_INSTALLED"})
        return None

    def _sibling(self, request: httpx.Request) -> httpx.Response:
        """Public routes of other products: asked without credentials."""
        assert "authorization" not in request.headers
        where = f"{request.url.host}{request.url.path}"
        self.calls.append((request.method, where, dict(request.url.params)))
        answer = self.public.get(where)
        if answer is None:
            return httpx.Response(503)
        return httpx.Response(200, json=answer(request.url.params) if callable(answer) else answer)

    def _answer(self, request: httpx.Request, path: str, body: Any) -> Any:
        if path == "/oauth/token":
            return {"access_token": "service", "expires_in": 300}
        if path.startswith("/products/"):
            found = [item for item in self.products if item["id"] == path.rpartition("/")[2]]
            return found[0] if found else httpx.Response(404, json={"title": "Not found"})
        if path == "/plans":
            return {"items": [{"id": "masir-free", "name": {"fa": "رایگان", "en": "Free"}, "default": True, "limits": {"active_roadmaps": 1}}]}
        if path == "/entitlements":
            return self.entitlements[request.url.params["org_id"]]
        if path == "/authz/check":
            role = self.relations.get((body["org"], body["user"]))
            allowed = role is not None and (body["relation"] == "member" or role in {"admin", "owner"})
            return {"allowed": allowed, "role": role}
        if path == "/search/jobs":
            page, size = int(request.url.params["page"]), int(request.url.params["per_page"])
            return {"items": self.jobs[(page - 1) * size : page * size], "total": len(self.jobs)}
        if path == "/ai/chat/completions":
            return {"choices": [{"message": {"content": self.chat}}]}
        if path == "/grants":
            return {"grant_id": f"grant-{body['user_id']}"}
        if path.startswith("/users/"):
            return self.users[path.rsplit("/", 1)[1]]
        if path.startswith("/orgs/"):
            return {"id": path.rsplit("/", 1)[1], "name": "Alborz University"}
        if path == "/notifications":
            return {
                "id": "notification-1",
                "notification_id": "notification-1",
                "deliveries": [{"channel": body["channels"][0], "status": self.delivery}],
            }
        return {}


@dataclass(frozen=True)
class Catalogue:
    role: UUID
    other_role: UUID
    skills: dict[str, UUID]
    resources: dict[str, UUID]


async def seed_catalogue() -> Catalogue:
    """Two roles. The first needs SQL (3) and Python (2), and Power BI (2) as a bonus."""
    async with session_scope() as session:
        names = {"SQL": "اس‌کیوال", "Python": "پایتون", "Power BI": "پاور بی‌آی"}
        skills = {en: Skill(name_fa=fa, name_en=en, category="data") for en, fa in names.items()}
        provider = ResourceProvider(name="Example School", website_url="https://school.example", affiliate_program=False)
        session.add_all([*skills.values(), provider])
        await session.flush()
        skills["Python"].prerequisite_skill_ids = [str(skills["SQL"].id)]

        def role(slug: str, fa: str, en: str, needs: list[tuple[str, str, int]]) -> Role:
            return Role(
                slug=slug,
                title_fa=fa,
                title_en=en,
                description_fa=fa,
                description_en=en,
                level="junior",
                category="data",
                skill_requirements=[
                    RoleSkillRequirement(
                        skill_id=skills[name].id,
                        skill_name_fa=names[name],
                        skill_name_en=name,
                        importance=importance,
                        min_level=level,
                    )
                    for name, importance, level in needs
                ],
            )

        roles = [
            role(
                "data-analyst",
                "تحلیلگر داده",
                "Data Analyst",
                [("SQL", "essential", 3), ("Python", "essential", 2), ("Power BI", "bonus", 2)],
            ),
            role("bi-developer", "توسعه‌دهنده هوش تجاری", "BI Developer", [("Power BI", "essential", 3)]),
        ]
        resources = {
            name: LearningResource(
                provider_id=provider.id,
                title=f"{name} course",
                url=f"https://school.example/{number}",
                language="fa",
                format="video",
                duration_hours=12,
                price_toman=0,
                level="beginner",
                access_label="direct",
                is_affiliate=False,
                quality_score=4.0,
                skill_tags=[ResourceSkillTag(skill_id=skill.id, relevance_score=1.0)],
            )
            for number, (name, skill) in enumerate(skills.items())
        }
        session.add_all([*roles, *resources.values()])
        await session.commit()
        return Catalogue(
            role=roles[0].id,
            other_role=roles[1].id,
            skills={name: skill.id for name, skill in skills.items()},
            resources={name: resource.id for name, resource in resources.items()},
        )


async def new_goal(client: httpx.AsyncClient, catalogue: Catalogue, sub: str = "sara", **fields: Any) -> str:
    body = {"role_id": str(catalogue.role), "weekly_hours": 10, **fields}
    response = await client.post("/api/v1/goals", json=body, headers=auth(sub))
    assert response.status_code == 201, response.text
    return str(response.json()["id"])


async def new_roadmap(client: httpx.AsyncClient, goal_id: str, sub: str = "sara", *, activate: bool = True) -> dict[str, Any]:
    job = await client.post("/api/v1/roadmaps", json={"goal_id": goal_id, "mode": "simple"}, headers=auth(sub))
    assert job.status_code == 202, job.text
    done = (await client.get(f"/api/v1/jobs/{job.json()['job_id']}", headers=auth(sub))).json()
    assert done["status"] == "completed", done
    url = f"/api/v1/roadmaps/{done['result_id']}"
    response = await (client.post(f"{url}/activate", headers=auth(sub)) if activate else client.get(url, headers=auth(sub)))
    assert response.status_code == 200, response.text
    return dict(response.json())


async def rate(client: httpx.AsyncClient, levels: dict[UUID, int], sub: str = "sara") -> None:
    items = [{"skill_id": str(skill), "level": level} for skill, level in levels.items()]
    response = await client.post("/api/v1/me/skills", json={"skills": items}, headers=auth(sub))
    assert response.status_code == 200, response.text


async def published(kind: str | None = None) -> list[dict[str, Any]]:
    async with session_scope() as session:
        events = [row.event for row in (await session.scalars(select(OutboxEvent).where(OutboxEvent.topic != AUDIT))).all()]
    return [event for event in events if kind in (None, event["type"])]




def manifest() -> dict[str, Any]:
    return dict(yaml.safe_load((Path(__file__).parents[2] / "deploy/resana/product.yaml").read_text()))
