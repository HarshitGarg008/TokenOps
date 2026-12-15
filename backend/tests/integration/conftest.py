## 1 Connect to isolated test database
## 2 Create database tables
## 3 Execute integration test
## 4 Verify database operations
## 5 Drop test tables
## 6 Dispose database connection

import os
import uuid
from pathlib import Path

import pytest_asyncio
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.db.base import Base
from app.models import UsageLog  # noqa: F401
from app.models.organization import Organization

ROOT_DIR = Path(__file__).resolve().parents[3]

load_dotenv(ROOT_DIR / ".env")

TEST_DATABASE_LOCK = 817263540


@pytest_asyncio.fixture
async def db():
    database_url = os.getenv("TOKENOPS_TEST_DATABASE_URL")

    if not database_url:
        raise RuntimeError("Test database URL is missing")

    if make_url(database_url).database != "tokenops_test":
        raise RuntimeError("Tests must use the tokenops_test database")

    engine = create_async_engine(database_url)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    try:
        async with engine.connect() as lock_connection:
            # Prevent concurrent test database modifications.
            await lock_connection.execute(
                text("SELECT pg_advisory_lock(:key)"),
                {"key": TEST_DATABASE_LOCK},
            )

            await lock_connection.commit()

            try:
                # Clean up any tables left by previous tests.
                async with engine.begin() as connection:
                    await connection.run_sync(Base.metadata.drop_all)

                    await connection.run_sync(Base.metadata.create_all)

                # Execute the integration test.
                async with session_factory() as session:
                    yield session

            finally:
                try:
                    async with engine.begin() as connection:
                        await connection.run_sync(Base.metadata.drop_all)

                finally:
                    # Release the database lock.
                    await lock_connection.execute(
                        text("SELECT pg_advisory_unlock(:key)"),
                        {"key": TEST_DATABASE_LOCK},
                    )

                    await lock_connection.commit()

    finally:
        await engine.dispose()


@pytest_asyncio.fixture
async def organization(db):
    org = Organization(
        name="Test Organization",
        slug=f"test-org-{uuid.uuid4().hex[:8]}",
        is_active=True,
    )

    db.add(org)

    await db.commit()
    await db.refresh(org)

    return org
