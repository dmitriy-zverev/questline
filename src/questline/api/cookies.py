from fastapi import Response

from questline.infrastructure.settings import settings

REFRESH_COOKIE = "refresh_token"

# The SPA talks to the API through Caddy at /api/*, so the cookie only has to
# travel with auth calls; that also keeps it off every other request.
REFRESH_COOKIE_PATH = "/api/auth"

_SECONDS_PER_DAY = 24 * 60 * 60


def set_refresh_cookie(response: Response, token: str) -> None:
    """Hand the refresh token to the browser; only the HTTP layer decides where it lives."""
    response.set_cookie(
        key=REFRESH_COOKIE,
        value=token,
        max_age=settings.refresh_token_ttl_days * _SECONDS_PER_DAY,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
    )


def clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=REFRESH_COOKIE,
        path=REFRESH_COOKIE_PATH,
        httponly=True,
        secure=settings.app_env == "production",
        samesite="lax",
    )
