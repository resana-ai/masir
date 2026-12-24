"""Cohorts: Core decides who is an admin, the member decides what is shared. And the staff pages."""

from datetime import date
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import update

from masir_api.database import session_scope
from masir_api.models import Cohort, CohortMember, Goal, LearningResource
from masir_api.services.cohort_service import suppress
from masir_api.workers.relay import relay_once, send_audits, send_withdrawals
from tests.support import STAFF_SCOPES, Catalogue, FakeCore, auth, new_goal, rate

ORG = "org-1"


@pytest.fixture
async def cohort(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> dict[str, str]:
    core.relations |= {(ORG, "boss"): "admin", (ORG, "clerk"): "member", ("org-2", "rival"): "admin"}
    body = {"name": "Spring class", "role_id": str(catalogue.role), "capacity": 20}
    response = await client.post("/api/v1/org/cohorts", json=body, headers=auth("boss", org=ORG))
    assert response.status_code == 201, response.text
    return dict(response.json())


async def join(client: httpx.AsyncClient, cohort: dict[str, str], person: str, level: str = "aggregate_only") -> httpx.Response:
    body = {"code": cohort["join_code"], "share_level": level}
    return await client.post("/api/v1/org/join", json=body, headers=auth(person))


@pytest.mark.parametrize(("person", "org", "status"), [("clerk", ORG, 403), ("stranger", ORG, 403), ("boss", None, 400)])
async def test_only_an_admin_of_that_organisation(
    client: httpx.AsyncClient, cohort: dict[str, str], person: str, org: str | None, status: int
) -> None:
    for method, path, body in [
        ("GET", "/api/v1/org/cohorts", None),
        ("GET", f"/api/v1/org/cohorts/{cohort['id']}/analytics", None),
        ("GET", f"/api/v1/org/cohorts/{cohort['id']}/members", None),
        ("POST", "/api/v1/org/cohorts", {"name": "Mine"}),
        ("POST", f"/api/v1/org/cohorts/{cohort['id']}/close", None),
    ]:
        response = await client.request(method, path, json=body, headers=auth(person, org=org))
        assert response.status_code == status, path


async def test_a_role_claimed_in_the_token_or_request_counts_for_nothing(
    client: httpx.AsyncClient, cohort: dict[str, str]
) -> None:
    headers = auth("clerk", org=ORG, role="owner", org_role="admin") | {"X-Org-Role": "admin"}
    assert (await client.get("/api/v1/org/cohorts", headers=headers)).status_code == 403


async def test_another_organisations_cohort_looks_missing(client: httpx.AsyncClient, cohort: dict[str, str]) -> None:
    for part in ("analytics", "members"):
        for cohort_id in (cohort["id"], uuid4()):
            url = f"/api/v1/org/cohorts/{cohort_id}/{part}"
            assert (await client.get(url, headers=auth("rival", org="org-2"))).status_code == 404
    assert (await client.get("/api/v1/org/cohorts", headers=auth("rival", org="org-2"))).json() == []


async def test_core_outage_opens_nothing(client: httpx.AsyncClient, core: FakeCore, cohort: dict[str, str]) -> None:
    core.status["/authz"] = 500
    assert (await client.get("/api/v1/org/cohorts", headers=auth("boss", org=ORG))).status_code == 503


async def test_a_member_appears_only_with_their_consent(
    client: httpx.AsyncClient, core: FakeCore, cohort: dict[str, str]
) -> None:
    members = f"/api/v1/org/cohorts/{cohort['id']}/members"
    boss = auth("boss", org=ORG)
    joined = (await join(client, cohort, "sara")).json()
    assert (joined["organization_name"], joined["share_level"]) == ("Alborz University", "aggregate_only")
    assert (await client.get(members, headers=boss)).json() == []

    mine = f"/api/v1/me/cohorts/{cohort['id']}"
    await client.patch(mine, json={"share_level": "individual"}, headers=auth())
    [seen] = (await client.get(members, headers=boss)).json()
    assert (seen["user_id"], bool(seen["consented_at"])) == ("sara", True)
    assert [g["purpose"] for g in core.sent("/grants")] == ["org_share"]
    assert await send_audits()
    assert core.sent("/audit")[-1]["events"][0]["action"] == "masir.cohort.members_viewed"

    await client.patch(mine, json={"share_level": "aggregate_only"}, headers=auth())
    assert (await client.get(members, headers=boss)).json() == []
    assert (await client.delete(mine, headers=auth())).status_code == 204
    assert (await client.get("/api/v1/me/cohorts", headers=auth())).json() == []


async def test_join_codes(client: httpx.AsyncClient, cohort: dict[str, str]) -> None:
    assert (await client.post("/api/v1/org/join", json={"code": "WRONG-CODE"}, headers=auth())).status_code == 410
    assert (await join(client, cohort, "sara")).status_code == 200
    assert (await join(client, cohort, "sara")).status_code == 200  # again is no second membership
    await client.post(f"/api/v1/org/cohorts/{cohort['id']}/close", headers=auth("boss", org=ORG))
    assert (await join(client, cohort, "omid")).status_code == 410
    [listed] = (await client.get("/api/v1/org/cohorts", headers=auth("boss", org=ORG))).json()
    assert (listed["member_count"], listed["status"]) == (1, "closed")
    assert "join_code" not in listed
    async with session_scope() as session:
        stored = await session.get_one(Cohort, listed["id"])
        assert cohort["join_code"].replace("-", "") not in stored.join_code_hash


async def test_grant_required_for_individual_progress(
    client: httpx.AsyncClient, core: FakeCore, cohort: dict[str, str]
) -> None:
    await join(client, cohort, "sara")
    mine = f"/api/v1/me/cohorts/{cohort['id']}"
    members = f"/api/v1/org/cohorts/{cohort['id']}/members"
    core.status["/grants"] = 403
    response = await client.patch(mine, json={"share_level": "individual"}, headers=auth())
    assert response.status_code == 403
    assert (await client.get(members, headers=auth("boss", org=ORG))).json() == []
    assert (await client.get("/api/v1/me/cohorts", headers=auth())).json()[0]["share_level"] == "aggregate_only"
    assert (await join(client, cohort, "omid", "individual")).status_code == 403
    assert (await client.get("/api/v1/me/cohorts", headers=auth("omid"))).json() == []


async def test_opt_out_retries_privately_and_rejoining_creates_a_fresh_consent(
    client: httpx.AsyncClient, core: FakeCore, cohort: dict[str, str]
) -> None:
    assert (await join(client, cohort, "sara", "individual")).status_code == 200
    mine = f"/api/v1/me/cohorts/{cohort['id']}"
    members = f"/api/v1/org/cohorts/{cohort['id']}/members"
    core.status["/grants/"] = 403
    assert (await client.patch(mine, json={"share_level": "aggregate_only"}, headers=auth())).status_code == 200
    assert (await client.get(members, headers=auth("boss", org=ORG))).json() == []
    assert ("DELETE", "/grants/grant-sara", None) in core.calls

    class Broker:
        called = False

        async def send_and_wait(self, topic: str, **kwargs: object) -> object:
            self.called = True
            return None

    broker = Broker()
    assert await relay_once(broker) == 0
    assert not broker.called
    core.status.clear()
    assert await send_withdrawals() == 1
    assert await send_withdrawals() == 0
    for _ in range(2):
        assert (await client.patch(mine, json={"share_level": "individual"}, headers=auth())).status_code == 200
    keys = [k for (_, path, _), k in zip(core.calls, core.keys, strict=True) if path == "/grants"]
    assert len(keys) == 2 and keys[0] and keys[1] and keys[0] != keys[1]
    assert (await client.delete(mine, headers=auth())).status_code == 204
    assert core.calls.count(("DELETE", "/grants/grant-sara", None)) == 3


async def test_legacy_individual_without_grant_is_private_until_reconfirmed(
    client: httpx.AsyncClient, cohort: dict[str, str]
) -> None:
    assert (await join(client, cohort, "sara", "individual")).status_code == 200
    async with session_scope() as session:
        await session.execute(update(CohortMember).where(CohortMember.user_id == "sara").values(grant_id=None))
        await session.commit()
    members = f"/api/v1/org/cohorts/{cohort['id']}/members"
    assert (await client.get(members, headers=auth("boss", org=ORG))).json() == []
    assert (await client.get("/api/v1/me/cohorts", headers=auth())).json()[0]["share_level"] == "aggregate_only"
    assert (await join(client, cohort, "sara", "individual")).status_code == 200
    assert (await client.get(members, headers=auth("boss", org=ORG))).json()[0]["user_id"] == "sara"


async def test_totals_need_ten_members(client: httpx.AsyncClient, cohort: dict[str, str], catalogue: Catalogue) -> None:
    url = f"/api/v1/org/cohorts/{cohort['id']}/analytics"
    async with session_scope() as session:
        for n in range(9):
            session.add(CohortMember(cohort_id=cohort["id"], user_id=f"p{n}", share_level="aggregate_only"))
            session.add(_goal(catalogue, f"p{n}"))
        await session.commit()
    nine = (await client.get(url, headers=auth("boss", org=ORG))).json()
    assert (nine["member_count"], nine["k_anonymity_satisfied"]) == (9, False)
    assert nine["average_readiness_percentage"] is None
    assert nine["milestone_distribution"] is None
    assert "ده نفر" in nine["privacy_disclaimer_fa"]

    await join(client, cohort, "sara")
    assert (await client.get(url, headers=auth("boss", org=ORG))).json()["k_anonymity_satisfied"] is False  # no goal
    await new_goal(client, catalogue)
    await rate(client, {catalogue.skills["SQL"]: 3})
    ten = await client.get(url, headers=auth("boss", org=ORG))
    data = ten.json()
    assert (data["k_anonymity_satisfied"], data["average_readiness_percentage"]) == (True, 5)
    assert data["active_weekly_percentage"] is None  # nobody: that would describe everyone
    assert {s["skill_name_en"]: s["members_missing_percentage"] for s in data["top_challenging_skills"]} == {
        "Python": 100,
        "SQL": 90,
    }
    assert "sara" not in ten.text


def _goal(catalogue: Catalogue, person: str) -> Goal:
    return Goal(user_id=person, role_id=catalogue.role, status="active", weekly_hours=5, start_date=date.today(), target_readiness=0.7)


def test_small_groups_are_hidden() -> None:
    assert suppress({"0": 12, "1-2": 3, "3-5": 8, "6+": 0}) == {"0": 12, "1-2": None, "3-5": None, "6+": 0}
    assert suppress({"0": 12, "1-2": 3, "3-5": 2, "6+": 0}) == {"0": 12, "1-2": None, "3-5": None, "6+": 0}
    assert suppress({"0": 12, "1-2": 0, "3-5": 0, "6+": 0}) == {"0": 12, "1-2": 0, "3-5": 0, "6+": 0}


async def test_operator_moderation(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    staff = auth("operator", scope=STAFF_SCOPES)
    resource = catalogue.resources["SQL"]
    for person in ("sara", "omid", "nima"):
        await client.post(f"/api/v1/resources/{resource}/report-broken", json={"reason": "404"}, headers=auth(person))
    reports = await client.get("/api/v1/ops/reports/broken-links", headers=staff)
    assert len(reports.json()) == 3
    assert "sara" not in reports.text
    url = f"/api/v1/ops/reports/broken-links/{reports.json()[0]['id']}/resolve"
    assert (await client.post(url, json={"action": "replace_url", "resolution_notes": "x"}, headers=staff)).status_code == 422
    body = {"action": "replace_url", "new_url": "https://school.example/new", "resolution_notes": "moved"}
    done = (await client.post(url, json=body, headers=staff)).json()
    assert (done["status"], done["action_taken"]) == ("resolved", "replace_url")
    assert (await client.get("/api/v1/ops/reports/broken-links", headers=staff)).json() == []
    async with session_scope() as session:
        stored = await session.get_one(LearningResource, resource)
        assert (stored.url, stored.status) == ("https://school.example/new", "active")
    assert (await client.post(url, json=body, headers=staff)).status_code == 404


async def test_neutrality_audit_ranks_the_real_catalogue(client: httpx.AsyncClient, catalogue: Catalogue) -> None:
    staff = auth("operator", scope=STAFF_SCOPES)
    assert (await client.get("/api/v1/ops/audits/counterfactual", headers=staff)).json() == []
    result = (await client.post("/api/v1/ops/audits/run", headers=staff)).json()
    assert (result["total_resources_audited"], result["skills_audited"]) == (3, 3)
    assert (result["violations_count"], result["passed_neutrality_check"]) == (0, True)
    assert (await client.get("/api/v1/ops/audits/counterfactual", headers=staff)).json() == [result]


async def test_nothing_audited_is_not_a_pass(client: httpx.AsyncClient) -> None:
    result = (await client.post("/api/v1/ops/audits/run", headers=auth("operator", scope=STAFF_SCOPES))).json()
    assert result["passed_neutrality_check"] is None


async def test_recompute_demand(client: httpx.AsyncClient, core: FakeCore, catalogue: Catalogue) -> None:
    url = f"/api/v1/ops/demand/{catalogue.role}/recompute"
    staff = auth("operator", scope=STAFF_SCOPES)
    assert (await client.post(url, headers=staff)).json()["insufficient_data"] is True
    core.status["/search/jobs"] = 500
    assert (await client.post(url, headers=staff)).status_code == 503


async def test_my_preview_matches_the_only_granted_cohort_and_its_assistant(
    client: httpx.AsyncClient, cohort: dict[str, str], catalogue: Catalogue
) -> None:
    from tests.integration.test_mcp_server import ok
    from tests.support import agent

    boss = auth("boss", org=ORG)
    other = (await client.post("/api/v1/org/cohorts", headers=boss,
        json={"name":"Summer group", "capacity":15, "role_id":str(catalogue.role)})).json()
    await new_goal(client,catalogue)
    for program in (cohort,other):
        assert (await join(client, program, "sara")).status_code == 200
    mine = f"/api/v1/me/cohorts/{cohort['id']}"
    preview = mine+"/sharing-preview"
    data = await client.get(preview,headers=auth())
    assert data.status_code==200
    assert "no-store" in data.headers.get("cache-control","")
    fields=data.json()
    assert fields["user_id"]=="sara"
    assert fields["role_id"]==str(catalogue.role)
    assert fields["consented_at"] is None
    assert (await client.get(preview,headers=auth("omid"))).status_code==404
    assert (await client.get(preview,headers=agent())).status_code==403

    async def verify(program:dict[str,str],visible:bool) -> None:
        members=f"/api/v1/org/cohorts/{program['id']}/members"
        report=await client.get(members,headers=boss)
        assert report.status_code==200
        assert "no-store" in report.headers.get("cache-control","")
        admin=report.json()
        tool=await ok(client,"list_cohort_members",agent("boss",org_id=ORG),cohort_id=program["id"])
        if visible:
            assert len(admin)==1
            assert admin[0]["consented_at"]
            assert {**admin[0],"consented_at":None}==fields
            assert "sara" in str(tool["result"])
        else:
            assert admin==[]
            assert "sara" not in str(tool["result"])

    await verify(cohort,False)
    assert (await client.patch(mine,json={"share_level":"individual"},headers=auth())).status_code==200
    await verify(cohort,True)
    await verify(other,False)
    assert (await client.patch(mine,json={"share_level":"aggregate_only"},headers=auth())).status_code==200
    await verify(cohort,False)
    await verify(other,False)
