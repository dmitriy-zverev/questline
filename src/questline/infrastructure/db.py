from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from questline.infrastructure.settings import settings


class Base(DeclarativeBase):
    pass


engine = create_async_engine(settings.database_url, pool_pre_ping=True)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with async_session_factory() as session:
        yield session


@asynccontextmanager
async def transaction(session: AsyncSession) -> AsyncGenerator[None, None]:
    """Commit once on success; roll back on any failure and re-raise unchanged.

    Driver errors deliberately escape untouched: only the caller knows whether a
    unique violation means "email taken" or "template cap reached", so the mapping
    to a domain error stays at the call site.
    """
    try:
        yield
        await session.commit()
    except BaseException:
        await session.rollback()
        raise
