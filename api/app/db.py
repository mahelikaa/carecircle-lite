import os

import asyncpg

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql://carecircle:carecircle@localhost:5434/carecircle"
)


async def create_pool() -> asyncpg.Pool:
    return await asyncpg.create_pool(DATABASE_URL, min_size=1, max_size=10)