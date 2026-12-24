"""Who is signed in: the name and the organisations come from Core, never from the token or a header."""

import httpx
import pytest

from tests.support import PERSON_SCOPES, STAFF_SCOPES, FakeCore, agent, auth

ORGS = [{"id": "org-1", "name": "Alborz University"}, {"id": "org-2", "name": "Damavand"}]


@pytest.fixture
def person(core: FakeCore) -> FakeCore:
    core.users["sara"] = {"id": "sara", "name": "Sara", "orgs": ORGS}
    core.relations |= {("org-1", "sara"): "member", ("org-2", "sara"): "owner"}
    return core


@pytest.mark.parametrize(
    ("header", "org", "admin"), [(None, "org-1", False), ("org-2", "org-2", True), ("org-9", "org-1", False)]
)
async def test_the_chosen_organisation_must_be_their_own(
    client: httpx.AsyncClient, person: FakeCore, header: str | None, org: str, admin: bool
) -> None:
    body = (await client.get("/api/v1/me", headers=auth(org=header))).json()
    assert body == {"id": "sara", "name": "Sara", "org_id": org, "orgs": ORGS, "is_org_admin": admin, "is_staff": False}


async def test_a_person_without_an_organisation(client: httpx.AsyncClient, core: FakeCore) -> None:
    core.users["sara"] = {"id": "sara", "name": "Sara", "orgs": []}
    body = (await client.get("/api/v1/me", headers=auth(scope=f"{PERSON_SCOPES} {STAFF_SCOPES}"))).json()
    assert (body["org_id"], body["is_org_admin"], body["is_staff"]) == (None, False, True)


async def test_not_for_agents_or_visitors(client: httpx.AsyncClient, person: FakeCore) -> None:
    assert (await client.get("/api/v1/me", headers=agent())).status_code == 403
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_an_organisation_without_masir_does_not_stop_its_people(client: httpx.AsyncClient, core: FakeCore) -> None:
    core.users["sara"] = {"id": "sara", "name": "Sara", "orgs": [{"id": "org-1", "name": "Alborz University"}]}
    core.not_installed = True
    me = await client.get("/api/v1/me", headers=auth(org="org-1"))
    assert (me.status_code, me.json()["is_org_admin"]) == (200, False)
    quota = await client.get("/api/v1/me/quota", headers=auth(org="org-1"))
    assert (quota.status_code, quota.json()["tier"]) == (200, "free")
