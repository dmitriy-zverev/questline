import os
import subprocess
import sys
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from questline.infrastructure.db import get_session
from questline.main import create_app

PROJECT_ROOT = Path(__file__).resolve().parents[1]
TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+asyncpg://questline:questline@localhost:5435/questline_test",
)


@pytest.fixture(scope="session", autouse=True)
def migrated_database() -> None:
    """Run the real migrations against the test DB: migrations are part of the code."""
    env = {**os.environ, "DATABASE_URL": TEST_DATABASE_URL}
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=PROJECT_ROOT,
        env=env,
        check=True,
        capture_output=True,
    )


@pytest.fixture
async def engine() -> AsyncIterator:
    """Function-scoped: each test gets an engine bound to its own event loop."""
    test_engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    try:
        yield test_engine
    finally:
        await test_engine.dispose()


@pytest.fixture
async def session(engine) -> AsyncIterator[AsyncSession]:
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db_session:
        yield db_session


@pytest.fixture(autouse=True)
async def clean_tables(migrated_database: None, engine) -> AsyncIterator[None]:
    async with engine.begin() as connection:
        await connection.execute(text("TRUNCATE refresh_tokens, users CASCADE"))
    yield


@pytest.fixture
async def client(engine) -> AsyncIterator[AsyncClient]:
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session() -> AsyncIterator[AsyncSession]:
        async with factory() as db_session:
            yield db_session

    app = create_app()
    app.dependency_overrides[get_session] = override_session
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http_client:
        yield http_client
    app.dependency_overrides.clear()


@pytest.fixture
def credentials() -> dict[str, str]:
    return {"email": "tester@example.com", "password": "correct horse battery"}


@pytest.fixture
async def auth_headers(client: AsyncClient, credentials: dict[str, str]) -> dict[str, str]:
    response = await client.post("/auth/register", json=credentials)
    token = response.json()["access_token"]
    return {"authorization": f"Bearer {token}"}
