from datetime import UTC, datetime, timedelta
from hashlib import sha256
from secrets import token_urlsafe
from uuid import UUID

import jwt
from pwdlib import PasswordHash

from questline.infrastructure.settings import settings

# argon2id, parameters chosen by pwdlib (OWASP-recommended defaults).
_password_hash = PasswordHash.recommended()


class TokenError(Exception):
    """Raised when an access token is missing, malformed, expired or of the wrong type."""


def hash_password(raw: str) -> str:
    return _password_hash.hash(raw)


def verify_password(raw: str, hashed: str) -> bool:
    return _password_hash.verify(raw, hashed)


def create_access_token(user_id: UUID) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_ttl_minutes),
    }
    return jwt.encode(
        payload,
        settings.jwt_secret.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> UUID:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("invalid or expired access token") from exc

    if payload.get("type") != "access":
        raise TokenError("wrong token type")

    try:
        return UUID(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise TokenError("malformed subject claim") from exc


def new_refresh_token() -> str:
    return token_urlsafe(48)


def hash_refresh_token(raw: str) -> str:
    """Refresh tokens are stored hashed: a DB leak must not grant sessions."""
    return sha256(raw.encode()).hexdigest()
