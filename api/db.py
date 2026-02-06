"""
Database connection pools and routing helpers.

Creates 3 async connection pools (primary, replica1, replica2) and exposes:
- get_primary(): returns primary engine for writes
- get_replica(strategy): returns replica engine based on strategy
"""

from contextlib import asynccontextmanager
from typing import Literal
import itertools

from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine

from settings import settings


# Async engines (initialized on startup)
primary_engine: AsyncEngine | None = None
replica1_engine: AsyncEngine | None = None
replica2_engine: AsyncEngine | None = None

# Round-robin iterator for replica selection
_replica_cycle: itertools.cycle | None = None


async def init_engines() -> None:
    """Initialize all database engines on application startup."""
    global primary_engine, replica1_engine, replica2_engine, _replica_cycle

    primary_engine = create_async_engine(
        settings.primary_dsn,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    replica1_engine = create_async_engine(
        settings.replica1_dsn,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )
    replica2_engine = create_async_engine(
        settings.replica2_dsn,
        pool_size=5,
        max_overflow=10,
        echo=False,
    )

    _replica_cycle = itertools.cycle([replica1_engine, replica2_engine])


async def close_engines() -> None:
    """Dispose all database engines on application shutdown."""
    global primary_engine, replica1_engine, replica2_engine

    if primary_engine:
        await primary_engine.dispose()
    if replica1_engine:
        await replica1_engine.dispose()
    if replica2_engine:
        await replica2_engine.dispose()


def get_primary() -> AsyncEngine:
    """Get the primary database engine for write operations."""
    if primary_engine is None:
        raise RuntimeError("Database engines not initialized")
    return primary_engine


ReplicaStrategy = Literal["rr", "1", "2"]


def get_replica(strategy: ReplicaStrategy = "rr") -> tuple[AsyncEngine, str]:
    """
    Get a replica database engine for read operations.

    Args:
        strategy: "rr" for round-robin, "1" for replica1, "2" for replica2

    Returns:
        Tuple of (engine, replica_name) where replica_name is "replica1" or "replica2"
    """
    if replica1_engine is None or replica2_engine is None:
        raise RuntimeError("Database engines not initialized")

    if strategy == "1":
        return replica1_engine, "replica1"
    elif strategy == "2":
        return replica2_engine, "replica2"
    else:
        # Round-robin
        if _replica_cycle is None:
            raise RuntimeError("Database engines not initialized")
        engine = next(_replica_cycle)
        name = "replica1" if engine is replica1_engine else "replica2"
        return engine, name


def get_all_engines() -> dict[str, AsyncEngine]:
    """Get all engines for health checks."""
    if primary_engine is None or replica1_engine is None or replica2_engine is None:
        raise RuntimeError("Database engines not initialized")
    return {
        "primary": primary_engine,
        "replica1": replica1_engine,
        "replica2": replica2_engine,
    }
