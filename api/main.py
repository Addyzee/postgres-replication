"""
FastAPI application entry point.

Demonstrates PostgreSQL streaming replication with read/write splitting.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI

from db import init_engines, close_engines
from routers import health_router, replication_router, transactions_router, demo_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize DB pools on startup, close on shutdown."""
    await init_engines()
    yield
    await close_engines()


app = FastAPI(
    title="Replication Demo API",
    description="Demonstrates PostgreSQL streaming replication with read/write splitting",
    lifespan=lifespan,
)

# Include routers
app.include_router(health_router)
app.include_router(replication_router)
app.include_router(transactions_router)
app.include_router(demo_router)
