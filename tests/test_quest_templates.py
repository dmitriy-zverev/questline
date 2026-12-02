"""HTTP contract for /quest-templates (issue #1). Red until the endpoints exist."""

from datetime import datetime

from httpx import AsyncClient, Response

REGISTER = "/auth/register"
TEMPLATES = "/quest-templates"

PASSWORD = "correct horse battery"
CAP = 50


def payload(**overrides: object) -> dict[str, object]:
    body: dict[str, object] = {
        "title": "Read 20 pages",
        "notes": "photo of the last page",
        "xp_reward": 20,
    }
    body.update(overrides)
    return body


async def register(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post(REGISTER, json={"email": email, "password": PASSWORD})
    assert response.status_code == 201, response.text
    return {"authorization": f"Bearer {response.json()['access_token']}"}


async def create(client: AsyncClient, headers: dict[str, str], **overrides: object) -> Response:
    return await client.post(TEMPLATES, json=payload(**overrides), headers=headers)


def assert_timestamp(value: str) -> None:
    parsed = datetime.fromisoformat(value)
    assert parsed.tzinfo is not None, f"{value} carries no offset"


# --- authentication and ownership --------------------------------------------


async def test_create_requires_authentication(client: AsyncClient) -> None:
    response = await client.post(TEMPLATES, json=payload())

    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Not authenticated"


async def test_list_requires_authentication(client: AsyncClient) -> None:
    assert (await client.get(TEMPLATES)).status_code == 401


async def test_templates_of_one_user_are_invisible_to_another(client, auth_headers) -> None:
    created = await create(client, auth_headers)
    assert created.status_code == 201, created.text
    template_id = created.json()["id"]

    other = await register(client, "other@example.com")

    listed = await client.get(TEMPLATES, headers=other)
    assert listed.json() == {"items": [], "total": 0}

    assert (await client.get(f"{TEMPLATES}/{template_id}", headers=other)).status_code == 404
    assert (
        await client.patch(f"{TEMPLATES}/{template_id}", json={"title": "mine"}, headers=other)
    ).status_code == 404
    assert (await client.delete(f"{TEMPLATES}/{template_id}", headers=other)).status_code == 404


# --- create -------------------------------------------------------------------


async def test_create_returns_the_stored_template(client, auth_headers) -> None:
    response = await create(client, auth_headers)

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["title"] == "Read 20 pages"
    assert body["notes"] == "photo of the last page"
    assert body["xp_reward"] == 20
    assert set(body) == {"id", "title", "notes", "xp_reward", "created_at", "updated_at"}
    assert_timestamp(body["created_at"])
    assert_timestamp(body["updated_at"])


async def test_create_trims_the_title(client, auth_headers) -> None:
    response = await create(client, auth_headers, title="   Read 20 pages   ")

    assert response.status_code == 201, response.text
    assert response.json()["title"] == "Read 20 pages"


async def test_create_allows_notes_to_be_omitted(client, auth_headers) -> None:
    response = await client.post(
        TEMPLATES, json={"title": "Walk", "xp_reward": 10}, headers=auth_headers
    )

    assert response.status_code == 201, response.text
    assert response.json()["notes"] is None


async def test_create_rejects_a_blank_title(client, auth_headers) -> None:
    assert (await create(client, auth_headers, title="   ")).status_code == 422


async def test_create_rejects_a_title_over_120_characters(client, auth_headers) -> None:
    assert (await create(client, auth_headers, title="x" * 121)).status_code == 422


async def test_create_rejects_xp_outside_the_allowed_range(client, auth_headers) -> None:
    assert (await create(client, auth_headers, xp_reward=0)).status_code == 422
    assert (await create(client, auth_headers, xp_reward=201)).status_code == 422


async def test_create_rejects_notes_over_2000_characters(client, auth_headers) -> None:
    assert (await create(client, auth_headers, notes="x" * 2001)).status_code == 422


async def test_the_fifty_first_template_is_a_conflict(client, auth_headers) -> None:
    for index in range(CAP):
        response = await create(client, auth_headers, title=f"Quest {index}")
        assert response.status_code == 201, response.text

    assert (await create(client, auth_headers, title="One too many")).status_code == 409


# --- read ---------------------------------------------------------------------


async def test_list_is_empty_for_a_new_account(client, auth_headers) -> None:
    response = await client.get(TEMPLATES, headers=auth_headers)

    assert response.status_code == 200, response.text
    assert response.json() == {"items": [], "total": 0}


async def test_list_returns_newest_first(client, auth_headers) -> None:
    for index in range(3):
        assert (await create(client, auth_headers, title=f"Quest {index}")).status_code == 201

    body = (await client.get(TEMPLATES, headers=auth_headers)).json()

    assert [item["title"] for item in body["items"]] == ["Quest 2", "Quest 1", "Quest 0"]
    assert body["total"] == 3


async def test_list_paginates_without_losing_the_total(client, auth_headers) -> None:
    for index in range(5):
        await create(client, auth_headers, title=f"Quest {index}")

    response = await client.get(TEMPLATES, params={"limit": 2, "offset": 2}, headers=auth_headers)

    body = response.json()
    assert response.status_code == 200
    assert len(body["items"]) == 2
    assert body["total"] == 5


async def test_list_rejects_a_limit_over_100(client, auth_headers) -> None:
    assert (
        await client.get(TEMPLATES, params={"limit": 101}, headers=auth_headers)
    ).status_code == 422


async def test_get_returns_one_template(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    response = await client.get(f"{TEMPLATES}/{created['id']}", headers=auth_headers)

    assert response.status_code == 200, response.text
    assert response.json()["id"] == created["id"]


async def test_get_unknown_id_is_404(client, auth_headers) -> None:
    # The create proves the route exists, so a 404 here cannot be a missing router.
    assert (await create(client, auth_headers)).status_code == 201
    unknown = "00000000-0000-0000-0000-000000000000"

    assert (await client.get(f"{TEMPLATES}/{unknown}", headers=auth_headers)).status_code == 404


# --- update and delete ---------------------------------------------------------


async def test_patch_changes_only_the_given_fields(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    response = await client.patch(
        f"{TEMPLATES}/{created['id']}", json={"title": "Read 40 pages"}, headers=auth_headers
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["title"] == "Read 40 pages"
    assert body["notes"] == created["notes"]
    assert body["xp_reward"] == created["xp_reward"]
    assert body["created_at"] == created["created_at"]


async def test_patch_with_an_empty_body_is_422(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    assert (
        await client.patch(f"{TEMPLATES}/{created['id']}", json={}, headers=auth_headers)
    ).status_code == 422


async def test_patch_validates_like_create(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    response = await client.patch(
        f"{TEMPLATES}/{created['id']}", json={"xp_reward": 0}, headers=auth_headers
    )

    assert response.status_code == 422


async def test_delete_removes_the_template(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    assert (
        await client.delete(f"{TEMPLATES}/{created['id']}", headers=auth_headers)
    ).status_code == 204
    assert (
        await client.get(f"{TEMPLATES}/{created['id']}", headers=auth_headers)
    ).status_code == 404


async def test_delete_twice_is_404_the_second_time(client, auth_headers) -> None:
    created = (await create(client, auth_headers)).json()

    assert (
        await client.delete(f"{TEMPLATES}/{created['id']}", headers=auth_headers)
    ).status_code == 204
    assert (
        await client.delete(f"{TEMPLATES}/{created['id']}", headers=auth_headers)
    ).status_code == 404
