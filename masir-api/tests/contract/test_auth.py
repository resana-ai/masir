"""Sign-in, scopes and ownership on every route."""

import time
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from tests.support import (
    PERSON_SCOPES,
    STAFF_SCOPES,
    Catalogue,
    FakeCore,
    agent,
    auth,
    new_goal,
    new_roadmap,
    token,
    week,
)

PUBLIC = {
    "/api/v1/roles",
    "/api/v1/roles/{slug}",
    "/api/v1/roles/{role_id}/market",
    "/api/v1/roles/{role_id}/openings",
    "/api/v1/resources/compare",
    "/api/v1/course-sources",
    "/api/v1/exercises",
    "/api/v1/labour-market",
    "/api/v1/skills",
    "/api/v1/skills/{skill_id}/assessment",
    "/api/v1/resources",
    "/api/v1/resources/{resource_id}",
    "/api/v1/resources/{resource_id}/alternatives",
    "/api/v1/calendar/feed/{token}.ics",  # the unguessable address is the key
    "/api/v1/shared-months/{token}",  # likewise
    "/",
    "/health",
}


async def test_every_route_that_is_not_public_needs_a_token(client: httpx.AsyncClient) -> None:
    schema = (await client.get("/openapi.json")).json()
    checked, public = 0, set()
    for path, methods in schema["paths"].items():
        for method, operation in methods.items():
            if not operation.get("security"):
                public.add(path)
                continue
            url = path
            for name in [part[1:-1] for part in path.split("/") if part.startswith("{")]:
                url = url.replace(f"{{{name}}}", "tavan" if name == "kind" else "1" if name in {"year", "week"} else str(uuid4()))
            response = await client.request(method, url, json={})
            assert response.status_code == 401, (method, path, response.text)
            assert response.headers["www-authenticate"] == "Bearer"
            checked += 1
    assert public == PUBLIC
    assert checked >= 40


@pytest.mark.parametrize(
    "bad",
    [
        token(key=rsa.generate_private_key(public_exponent=65537, key_size=2048)),
        token(iat=int(time.time()) - 900, exp=int(time.time()) - 600),
        token(aud="tavan"),
        token(iss="https://evil.test"),
        token(exp=None),
        jwt.encode({"sub": "sara", "aud": "resana", "iss": "https://core.test"}, None, algorithm="none"),
        jwt.encode(
            {"sub": "sara", "aud": "resana", "iss": "https://core.test", "iat": 1, "exp": 9999999999},
            "a shared secret that is long enough for sha256",
            algorithm="HS256",
        ),
        "test-token-sara",
    ],
    ids=["forged", "expired", "wrong audience", "wrong issuer", "no expiry", "unsigned", "shared secret", "not a jwt"],
)
async def test_bad_tokens_are_refused(client: httpx.AsyncClient, bad: str) -> None:
    response = await client.get("/api/v1/goals", headers={"Authorization": f"Bearer {bad}", "X-User-ID": "sara"})
    assert response.status_code == 401


async def test_a_user_id_header_signs_nobody_in(client: httpx.AsyncClient) -> None:
    assert (await client.get("/api/v1/goals", headers={"X-User-ID": "sara"})).status_code == 401


@pytest.mark.parametrize(
    ("method", "path", "scope"),
    [
        ("GET", "/api/v1/goals", "masir.goals:write"),
        ("POST", "/api/v1/goals", "masir.goals:read"),
        ("DELETE", "/api/v1/me", "masir.goals:read masir.goals:write"),
        ("GET", "/api/v1/org/cohorts", "masir.goals:read"),
        ("GET", "/api/v1/ops/reports/broken-links", "masir.goals:read masir.org:read"),
        ("POST", "/api/v1/ops/audits/run", "masir.ops:read"),
    ],
)
async def test_missing_scope(client: httpx.AsyncClient, method: str, path: str, scope: str) -> None:
    response = await client.request(method, path, json={"role_id": str(uuid4())}, headers=auth(scope=scope))
    assert response.status_code == 403
    assert response.headers["content-type"] == "application/problem+json"


async def test_a_service_token_is_not_a_person(client: httpx.AsyncClient) -> None:
    headers = auth("masir-api", aud="masir", token_type="service")
    assert (await client.get("/api/v1/goals", headers=headers)).status_code == 403


async def test_an_agent_cannot_do_what_only_the_person_may(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal, activate=False)
    milestone = roadmap["milestones"][0]["id"]
    assert (await client.get("/api/v1/goals", headers=agent())).status_code == 200
    skill = {"skills": [{"skill_id": str(catalogue.skills["SQL"]), "level": 4}]}
    for method, path, body in [
        ("POST", f"/api/v1/roadmaps/{roadmap['id']}/activate", None),
        ("POST", f"/api/v1/roadmaps/{roadmap['id']}/milestones/{milestone}/complete", {}),
        ("DELETE", f"/api/v1/goals/{goal}", None),
        ("POST", "/api/v1/me/skills", skill),
        ("DELETE", "/api/v1/me", None),
        ("GET", "/api/v1/me/export", None),
        ("POST", "/api/v1/org/join", {"code": "ABCD-EFGH-JKLM", "share_level": "individual"}),
        ("GET", "/api/v1/ops/audits/counterfactual", None),
    ]:
        headers = agent(scope=f"{PERSON_SCOPES} {STAFF_SCOPES}")
        assert (await client.request(method, path, json=body, headers=headers)).status_code == 403, path


async def test_somebody_elses_rows_look_missing(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    goal = await new_goal(client, catalogue)
    roadmap = await new_roadmap(client, goal)
    job = (await client.post("/api/v1/roadmaps", json={"goal_id": goal}, headers=auth())).json()["job_id"]
    await client.get("/api/v1/me/settings/notifications", headers=auth())
    plan = (await client.get(f"/api/v1/weekly-plans/{week()}", headers=auth())).json()
    milestones = [m["id"] for m in roadmap["milestones"]]
    base = f"/api/v1/roadmaps/{roadmap['id']}"

    def paths(goal: str, base: str, milestone: str, job: str, task: str) -> list[tuple[str, str, object]]:
        return [
            ("GET", f"/api/v1/goals/{goal}", None),
            ("PATCH", f"/api/v1/goals/{goal}", {"weekly_hours": 3}),
            ("DELETE", f"/api/v1/goals/{goal}", None),
            ("GET", f"/api/v1/goals/{goal}/gaps", None),
            ("GET", f"/api/v1/goals/{goal}/readiness", None),
            ("GET", f"/api/v1/goals/{goal}/readiness/history", None),
            ("GET", f"/api/v1/goals/{goal}/busy-periods", None),
            ("POST", "/api/v1/roadmaps", {"goal_id": goal}),
            ("GET", f"/api/v1/jobs/{job}", None),
            ("GET", base, None),
            ("POST", f"{base}/activate", None),
            ("PUT", f"{base}/milestones/{milestone}", {"title": "mine now"}),
            ("POST", f"{base}/milestones/{milestone}/complete", {}),
            ("POST", f"/api/v1/weekly-plans/{week()}/tasks/{task}/complete", {"status": "completed"}),
        ]

    theirs = paths(goal, base, milestones[0], job, plan["tasks"][0]["id"])
    missing = paths(str(uuid4()), f"/api/v1/roadmaps/{uuid4()}", str(uuid4()), str(uuid4()), str(uuid4()))
    for (method, path, body), (_, unknown, unknown_body) in zip(theirs, missing, strict=True):
        response = await client.request(method, path, json=body, headers=auth("omid"))
        other = await client.request(method, unknown, json=unknown_body, headers=auth("omid"))
        assert response.status_code == other.status_code == 404, (method, path, response.text)
        assert response.json()["detail"] == other.json()["detail"]
    assert (await client.get(f"/api/v1/goals/{goal}", headers=auth())).json()["weekly_hours"] == 10
    assert (await client.get("/api/v1/roadmaps", headers=auth("omid"))).json() == []


async def test_core_outage_is_an_honest_503(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    core.status["/plans"] = 500
    response = await client.post("/api/v1/goals", json={"role_id": str(catalogue.role)}, headers=auth())
    assert response.status_code == 503
    assert response.headers["retry-after"]
