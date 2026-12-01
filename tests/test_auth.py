import pytest
from httpx import AsyncClient, Response

from questline.infrastructure.settings import settings

REGISTER = "/auth/register"
LOGIN = "/auth/login"
REFRESH = "/auth/refresh"
LOGOUT = "/auth/logout"
ME = "/auth/me"

REFRESH_COOKIE = "refresh_token"


def refresh_cookie(response: Response) -> str:
    """Value the browser would store for the refresh cookie ("" once deleted)."""
    _, attributes = cookie_header(response).split("=", 1)
    # A cleared cookie goes out as refresh_token=""; the browser strips the quotes.
    return attributes.split(";", 1)[0].strip('"')


def cookie_header(response: Response) -> str:
    return response.headers["set-cookie"]


async def test_health_ok(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_register_returns_access_token_only(client: AsyncClient, credentials: dict) -> None:
    response = await client.post(REGISTER, json=credentials)
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert "refresh_token" not in body


async def test_register_sets_the_refresh_cookie(client: AsyncClient, credentials: dict) -> None:
    response = await client.post(REGISTER, json=credentials)
    assert response.status_code == 201, response.text
    assert refresh_cookie(response)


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


async def test_login_sets_the_refresh_cookie_and_hides_it_from_the_body(
    client: AsyncClient, credentials: dict
) -> None:
    await client.post(REGISTER, json=credentials)
    response = await client.post(LOGIN, json=credentials)
    assert "refresh_token" not in response.json()
    assert refresh_cookie(response)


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


async def test_refresh_cookie_is_http_only_lax_and_scoped_to_auth(
    client: AsyncClient, credentials: dict
) -> None:
    response = await client.post(REGISTER, json=credentials)
    header = cookie_header(response)
    assert "HttpOnly" in header
    assert "SameSite=lax" in header
    assert "Path=/api/auth" in header
    assert f"Max-Age={settings.refresh_token_ttl_days * 24 * 3600}" in header


async def test_refresh_cookie_is_not_secure_in_development(
    client: AsyncClient, credentials: dict
) -> None:
    response = await client.post(REGISTER, json=credentials)
    assert "Secure" not in cookie_header(response)


async def test_refresh_cookie_is_secure_in_production(
    client: AsyncClient, credentials: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "app_env", "production")
    response = await client.post(REGISTER, json=credentials)
    assert "Secure" in cookie_header(response)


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


async def test_refresh_rotates_the_cookie(client: AsyncClient, credentials: dict) -> None:
    issued = await client.post(REGISTER, json=credentials)
    first_cookie = refresh_cookie(issued)

    response = await client.post(REFRESH, cookies={REFRESH_COOKIE: first_cookie})
    assert response.status_code == 200
    rotated = response.json()
    assert "refresh_token" not in rotated
    assert refresh_cookie(response) != first_cookie

    me = await client.get(ME, headers={"Authorization": f"Bearer {rotated['access_token']}"})
    assert me.status_code == 200


async def test_refresh_reuse_revokes_the_family(client: AsyncClient, credentials: dict) -> None:
    issued = await client.post(REGISTER, json=credentials)
    stolen = refresh_cookie(issued)
    first = await client.post(REFRESH, cookies={REFRESH_COOKIE: stolen})
    assert first.status_code == 200

    # Replaying the already-rotated cookie must fail ...
    replay = await client.post(REFRESH, cookies={REFRESH_COOKIE: stolen})
    assert replay.status_code == 401

    # ... and must also kill the token that was legitimately issued.
    killed = await client.post(REFRESH, cookies={REFRESH_COOKIE: refresh_cookie(first)})
    assert killed.status_code == 401


async def test_refresh_reuse_clears_the_cookie(client: AsyncClient, credentials: dict) -> None:
    issued = await client.post(REGISTER, json=credentials)
    stolen = refresh_cookie(issued)
    await client.post(REFRESH, cookies={REFRESH_COOKIE: stolen})

    replay = await client.post(REFRESH, cookies={REFRESH_COOKIE: stolen})
    assert replay.status_code == 401
    assert refresh_cookie(replay) == ""
    assert "Max-Age=0" in cookie_header(replay)


async def test_refresh_without_a_cookie_is_401(client: AsyncClient) -> None:
    response = await client.post(REFRESH)
    assert response.status_code == 401


async def test_refresh_ignores_a_token_supplied_in_the_body(
    client: AsyncClient, credentials: dict
) -> None:
    issued = await client.post(REGISTER, json=credentials)
    token = refresh_cookie(issued)

    response = await client.post(REFRESH, json={"refresh_token": token})
    assert response.status_code == 401

    # The body token was never read, so the cookie still works.
    still_valid = await client.post(REFRESH, cookies={REFRESH_COOKIE: token})
    assert still_valid.status_code == 200


async def test_refresh_unknown_cookie_is_401_and_cleared(client: AsyncClient) -> None:
    response = await client.post(REFRESH, cookies={REFRESH_COOKIE: "nope"})
    assert response.status_code == 401
    assert refresh_cookie(response) == ""


async def test_logout_revokes_the_cookie_token(client: AsyncClient, credentials: dict) -> None:
    issued = await client.post(REGISTER, json=credentials)
    token = refresh_cookie(issued)

    response = await client.post(LOGOUT, cookies={REFRESH_COOKIE: token})
    assert response.status_code == 204

    after = await client.post(REFRESH, cookies={REFRESH_COOKIE: token})
    assert after.status_code == 401


async def test_logout_clears_the_cookie(client: AsyncClient, credentials: dict) -> None:
    issued = await client.post(REGISTER, json=credentials)
    response = await client.post(LOGOUT, cookies={REFRESH_COOKIE: refresh_cookie(issued)})
    assert response.status_code == 204
    assert refresh_cookie(response) == ""
    assert "Max-Age=0" in cookie_header(response)


async def test_logout_without_a_cookie_is_204(client: AsyncClient) -> None:
    response = await client.post(LOGOUT)
    assert response.status_code == 204
    assert refresh_cookie(response) == ""


async def test_logout_with_an_unknown_cookie_is_204(client: AsyncClient) -> None:
    response = await client.post(LOGOUT, cookies={REFRESH_COOKIE: "nope"})
    assert response.status_code == 204


async def test_password_is_never_stored_or_returned_in_plaintext(
    client: AsyncClient, credentials: dict, session
) -> None:
    from sqlalchemy import select

    from questline.domain.models import User

    await client.post(REGISTER, json=credentials)
    user = (await session.scalars(select(User))).one()
    assert user.password_hash != credentials["password"]
    assert user.password_hash.startswith("$argon2")
