## Configuration	                       Purpose
## pool_size = 5	          Maintains a pool of reusable connections
## max_overflow = 10	      Allows additional connections during traffic spikes
## pool_pre_ping = True	      Detects stale database connections
## pool_recycle = 1800	      Recycles older connections
## expire_on_commit = False	  Keeps loaded attributes available after commits
## AsyncSession	Enables non-blocking database operations

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings

engine = create_async_engine(
    settings.TOKENOPS_DATABASE_URL,
    pool_size=settings.DB_POOL_SIZE,
    max_overflow=settings.DB_MAX_OVERFLOW,
    pool_timeout=settings.DB_POOL_TIMEOUT,
    pool_recycle=settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,
    echo=False,
)


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
