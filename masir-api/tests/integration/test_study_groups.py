"""Study groups: a code, a shared plan, and nothing about anybody's progress."""

import httpx

from tests.support import auth

URL = "/api/v1/me/study-groups"


async def test_a_group_plans_together_and_ends_with_its_last_member(client: httpx.AsyncClient) -> None:
    made = (await client.post(URL, json={"name": "پایتون‌خوان‌ها"}, headers=auth())).json()
    topic = {"title": "فصل اول", "due_on": "2027-01-02", "url": "https://book.example/1"}
    group = f"{URL}/{made['id']}"
    assert (await client.post(f"{group}/topics", json=topic, headers=auth("omid"))).status_code == 404
    joined = await client.post(f"{URL}/join", json={"code": made["code"].lower()}, headers=auth("omid"))
    assert (joined.json()["members"], joined.json()["organiser"]) == (2, False)
    planned = (await client.post(f"{group}/topics", json=topic, headers=auth("omid"))).json()
    assert [(one["title"], one["due_on"], one["url"]) for one in planned["topics"]] == [tuple(topic.values())]
    [seen] = (await client.get(URL, headers=auth())).json()
    assert (seen["organiser"], seen["members"]) == (True, 2)
    assert "omid" not in str(seen)

    assert (await client.post(f"{group}/code", headers=auth("omid"))).status_code == 403
    fresh = (await client.post(f"{group}/code", headers=auth())).json()["code"]
    assert (await client.post(f"{URL}/join", json={"code": made["code"]}, headers=auth("lale"))).status_code == 410

    assert (await client.delete(f"{group}/membership", headers=auth())).status_code == 204
    [left] = (await client.get(URL, headers=auth("omid"))).json()
    assert (left["organiser"], left["members"]) == (True, 1)  # the next one organises it
    exported = (await client.get("/api/v1/me/export", headers=auth("omid"))).text
    assert "join_code_hash" not in exported
    assert (await client.delete("/api/v1/me", headers=auth("omid"))).status_code < 300
    assert (await client.post(f"{URL}/join", json={"code": fresh}, headers=auth("lale"))).status_code == 410


async def test_limits(client: httpx.AsyncClient) -> None:
    codes = [(await client.post(URL, json={"name": f"گروه {n}"}, headers=auth())).json()["code"] for n in range(5)]
    assert (await client.post(URL, json={"name": "ششم"}, headers=auth())).status_code == 409
    for n in range(19):
        assert (await client.post(f"{URL}/join", json={"code": codes[0]}, headers=auth(f"p{n}"))).status_code == 200
    assert (await client.post(f"{URL}/join", json={"code": codes[0]}, headers=auth("late"))).status_code == 410
    assert (await client.post(f"{URL}/join", json={"code": codes[0]}, headers=auth())).status_code == 200  # already in
    assert (await client.get(URL)).status_code == 401
