from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from sqlalchemy.engine import make_url

from app.core.config import settings


def checkpoint_database_url() -> str:
    url = make_url(settings.TOKENOPS_DATABASE_URL)

    return url.set(drivername="postgresql").render_as_string(hide_password=False)


@asynccontextmanager
async def checkpoint_session() -> AsyncIterator[AsyncPostgresSaver]:
    async with AsyncPostgresSaver.from_conn_string(
        checkpoint_database_url()
    ) as checkpointer:
        yield checkpointer


async def initialize_checkpoint_storage() -> None:
    async with checkpoint_session() as checkpointer:
        await checkpointer.setup()
