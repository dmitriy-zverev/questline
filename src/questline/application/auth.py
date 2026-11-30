from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from questline.domain.errors import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    InvalidRefreshToken,
    RefreshTokenReuse,
)
from questline.domain.models import RefreshToken, User
from questline.infrastructure.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    new_refresh_token,
    verify_password,
)
from questline.infrastructure.settings import settings


def normalize_email(email: str) -> str:
    return email.strip().lower()


async def register_user(session: AsyncSession, email: str, password: str) -> User:
    normalized = normalize_email(email)
    user = User(email=normalized, password_hash=hash_password(password))
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise EmailAlreadyRegistered(normalized) from exc
    return user


async def authenticate(session: AsyncSession, email: str, password: str) -> User:
    user = await session.scalar(select(User).where(User.email == normalize_email(email)))
    # Verify against a dummy hash when the user is unknown, so timing does not
    # reveal which emails exist.
    if user is None:
        verify_password(password, _DUMMY_HASH)
        raise InvalidCredentials(email)
    if not verify_password(password, user.password_hash):
        raise InvalidCredentials(email)
    return user


_DUMMY_HASH = hash_password("not-a-real-password-placeholder")


def _add_refresh_token(session: AsyncSession, user_id: UUID, family_id: UUID, now: datetime) -> str:
    raw = new_refresh_token()
    session.add(
        RefreshToken(
            user_id=user_id,
            token_hash=hash_refresh_token(raw),
            family_id=family_id,
            expires_at=now + timedelta(days=settings.refresh_token_ttl_days),
        )
    )
    return raw


async def issue_tokens(session: AsyncSession, user: User) -> tuple[str, str]:
    """Start a new token family (login / registration)."""
    now = datetime.now(UTC)
    raw_refresh = _add_refresh_token(session, user.id, uuid4(), now)
    await session.commit()
    return create_access_token(user.id), raw_refresh


async def rotate_tokens(session: AsyncSession, raw_refresh: str) -> tuple[str, str]:
    """Exchange a refresh token for a new pair, revoking the old one.

    Reuse of an already-rotated token revokes the entire family: that pattern
    means the token leaked.
    """
    token = await session.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_refresh_token(raw_refresh))
        .with_for_update()
    )
    now = datetime.now(UTC)

    if token is None:
        raise InvalidRefreshToken("unknown refresh token")

    if token.revoked_at is not None:
        await session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == token.family_id)
            .values(revoked_at=now)
        )
        await session.commit()
        raise RefreshTokenReuse("refresh token reuse detected")

    if token.expires_at <= now:
        raise InvalidRefreshToken("expired refresh token")

    token.revoked_at = now
    raw_new = _add_refresh_token(session, token.user_id, token.family_id, now)
    await session.commit()
    return create_access_token(token.user_id), raw_new


async def revoke_refresh_token(session: AsyncSession, raw_refresh: str) -> None:
    token = await session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_refresh))
    )
    if token is None or token.revoked_at is not None:
        return
    token.revoked_at = datetime.now(UTC)
    await session.commit()
