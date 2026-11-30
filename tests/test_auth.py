from httpx import AsyncClient

REGISTER = "/auth/register"
LOGIN = "/auth/login"
REFRESH = "/auth/refresh"
LOGOUT = "/auth/logout"
ME = "/auth/me"


async def test_health_ok(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_register_returns_token_pair(client: AsyncClient, credentials: dict) -> None:
    response = await client.post(REGISTER, json=credentials)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


async def test_register_duplicate_email_conflicts(client: AsyncClient, credentials: dict) -> None:
    await client.post(REGISTER, json=credentials)
    response = await client.post(REGISTER, json=credentials)
    assert response.status_code == 409


async def test_register_normalizes_email_case(client: AsyncClient, credentials: dict) -> None:
    await client.post(REGISTER, json=credentials)
    response = await client.post(
        REGISTER, json={"email": credentials["email"].upper(), "password": "another pass phrase"}
    )
    assert response.status_code == 409


async def test_register_rejects_short_password(client: AsyncClient) -> None:
    response = await client.post(REGISTER, json={"email": "a@b.co", "password": "short"})
    assert response.status_code == 422


async def test_login_success(client: AsyncClient, credentials: dict) -> None:
    await client.post(REGISTER, json=credentials)
    response = await client.post(LOGIN, json=credentials)
    assert response.status_code == 200
    assert response.json()["access_token"]


async def test_login_wrong_password_is_401(client: AsyncClient, credentials: dict) -> None:
    await client.post(REGISTER, json=credentials)
    response = await client.post(
        LOGIN, json={"email": credentials["email"], "password": "wrong password here"}
    )
    assert response.status_code == 401


async def test_login_unknown_email_is_401(client: AsyncClient) -> None:
    response = await client.post(
        LOGIN, json={"email": "nobody@example.com", "password": "whatever password"}
    )
    assert response.status_code == 401


async def test_me_requires_token(client: AsyncClient) -> None:
    response = await client.get(ME)
    assert response.status_code == 401


async def test_me_rejects_garbage_token(client: AsyncClient) -> None:
    response = await client.get(ME, headers={"Authorization": "Bearer not-a-jwt"})
    assert response.status_code == 401


async def test_me_returns_current_user(client: AsyncClient, credentials: dict) -> None:
    tokens = (await client.post(REGISTER, json=credentials)).json()
    response = await client.get(ME, headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == credentials["email"]
    assert body["daily_target_xp"] == 100
    assert body["timezone"] == "Europe/Moscow"


async def test_refresh_rotates_the_token(client: AsyncClient, credentials: dict) -> None:
    tokens = (await client.post(REGISTER, json=credentials)).json()
    response = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 200
    rotated = response.json()
    assert rotated["refresh_token"] != tokens["refresh_token"]

    me = await client.get(ME, headers={"Authorization": f"Bearer {rotated['access_token']}"})
    assert me.status_code == 200


async def test_refresh_reuse_revokes_the_family(client: AsyncClient, credentials: dict) -> None:
    tokens = (await client.post(REGISTER, json=credentials)).json()
    first = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert first.status_code == 200

    # Replaying the already-rotated token must fail ...
    replay = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert replay.status_code == 401

    # ... and must also kill the token that was legitimately issued.
    killed = await client.post(REFRESH, json={"refresh_token": first.json()["refresh_token"]})
    assert killed.status_code == 401


async def test_refresh_unknown_token_is_401(client: AsyncClient) -> None:
    response = await client.post(REFRESH, json={"refresh_token": "nope"})
    assert response.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient, credentials: dict) -> None:
    tokens = (await client.post(REGISTER, json=credentials)).json()
    response = await client.post(LOGOUT, json={"refresh_token": tokens["refresh_token"]})
    assert response.status_code == 204

    after = await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})
    assert after.status_code == 401


async def test_password_is_never_stored_or_returned_in_plaintext(
    client: AsyncClient, credentials: dict, session
) -> None:
    from sqlalchemy import select

    from questline.domain.models import User

    await client.post(REGISTER, json=credentials)
    user = (await session.scalars(select(User))).one()
    assert user.password_hash != credentials["password"]
    assert user.password_hash.startswith("$argon2")
