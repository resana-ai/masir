"""PostgreSQL connection: one engine per process, sessions for requests and workers."""

import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy import MetaData, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.pool import NullPool

logger = logging.getLogger(__name__)

SCHEMA = "api"


class ApiBase(DeclarativeBase):
    """Every table Masir owns lives in the ``api`` schema."""

    metadata = MetaData(schema=SCHEMA)


def database_url() -> URL:
    """``DATABASE_URL``, or the ``POSTGRES_*`` parts. The driver is always asyncpg."""
    raw = os.environ.get("DATABASE_URL")
    if raw:
        return make_url(raw).set(drivername="postgresql+asyncpg")
    return URL.create(
        "postgresql+asyncpg",
        username=os.environ.get("POSTGRES_USER", "masir"),
        password=os.environ.get("POSTGRES_PASSWORD"),
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=os.environ.get("POSTGRES_DB", "masir"),
    )


_engine: AsyncEngine | None = None
_sessions: async_sessionmaker[AsyncSession] | None = None


def init_db(url: URL | str | None = None, *, pooled: bool = True) -> async_sessionmaker[AsyncSession]:
    """Create the engine once. Connecting happens on first use, so ``/readyz`` reports an outage."""
    global _engine, _sessions
    if _sessions is None:
        target = url or database_url()
        if pooled:
            _engine = create_async_engine(
                target,
                pool_size=int(os.environ.get("DB_POOL_SIZE", "5")),
                max_overflow=int(os.environ.get("DB_MAX_OVERFLOW", "10")),
                pool_pre_ping=True,
                pool_recycle=3600,
                hide_parameters=True,  # an error in the log names the statement, not the person's text
            )
        else:
            _engine = create_async_engine(target, poolclass=NullPool, hide_parameters=True)
        _sessions = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _sessions


async def close_db() -> None:
    global _engine, _sessions
    if _engine is not None:
        await _engine.dispose()
    _engine = _sessions = None


@asynccontextmanager
async def session_scope() -> AsyncGenerator[AsyncSession]:
    """A session outside a request (workers, MCP tools). The caller commits."""
    async with init_db()() as session:
        yield session


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with session_scope() as session:
        yield session


async def release(session: AsyncSession) -> None:
    """After reading and before waiting for another service: the connection goes back to the pool, the rows stay usable."""
    await session.commit()


async def database_ready() -> bool:
    try:
        async with session_scope() as session:
            return bool(await session.scalar(text("SELECT 1")) == 1)
    except Exception:
        logger.exception("database health check failed")
        return False
