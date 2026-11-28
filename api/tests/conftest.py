import asyncio
import os
from pathlib import Path

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient

ADMIN_URL = os.environ.get(
    "TEST_ADMIN_URL", "postgresql://carecircle:carecircle@localhost:5434/carecircle"
)
TEST_DB = "carecircle_test"
TEST_URL = ADMIN_URL.rsplit("/", 1)[0] + "/" + TEST_DB
DB_DIR = Path(__file__).resolve().parents[2] / "db"


async def _create_test_database() -> None:
    admin = await asyncpg.connect(ADMIN_URL)
    try:
        await admin.execute(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)")
        await admin.execute(f"CREATE DATABASE {TEST_DB}")
    finally:
        await admin.close()

    conn = await asyncpg.connect(TEST_URL)
    try:
        await conn.execute((DB_DIR / "schema.sql").read_text())
        await conn.execute((DB_DIR / "seed.sql").read_text())
    finally:
        await conn.close()


@pytest.fixture(scope="session")
def test_database():
    asyncio.run(_create_test_database())


@pytest.fixture
async def pool(test_database):
    pool = await asyncpg.create_pool(TEST_URL, min_size=2, max_size=10)
    await pool.execute("TRUNCATE task, ai_interaction RESTART IDENTITY")
    yield pool
    await pool.close()


@pytest.fixture
async def client(pool):
    from app.main import app

    app.state.pool = pool
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c