import asyncio
import time

import asyncpg
from asyncpg import Connection, Pool

from app.models import CREATE_USERS_TABLE


DATABASE_URL = "postgresql://postgres:postgres@db:5432/auth_db"
SECONDS_TO_CONNECT = 30


pool: Pool = None


async def wait_for_db():
    start_time = time.time()
    while time.time() - start_time < SECONDS_TO_CONNECT:
        try:
            test_pool = await asyncpg.create_pool(
                DATABASE_URL,
                min_size=1,
                max_size=1,
                timeout=5
            )
            await test_pool.close()
            return True
        except Exception as e:
            print(f"Waiting for database... {str(e)}")
            await asyncio.sleep(1)
    raise Exception(f"Could not connect to database after {SECONDS_TO_CONNECT} seconds")


async def create_db_and_tables():
    global pool
    await wait_for_db()
    
    pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=5,
        max_size=10,
        timeout=10
    )
    
    async with pool.acquire() as connection:
        await connection.execute(CREATE_USERS_TABLE)


async def close_db_connection():
    if pool:
        await pool.close()


async def get_db_connection() -> Connection:
    return await pool.acquire()
