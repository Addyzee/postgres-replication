"""
Health check endpoint.
"""

from fastapi import APIRouter
from sqlalchemy import text

from db import get_all_engines
from models import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Check API and all database connections."""
    engines = get_all_engines()
    results = {}

    for name, engine in engines.items():
        try:
            async with engine.connect() as conn:
                await conn.execute(text("SELECT 1"))
            results[name] = True
        except Exception:
            results[name] = False

    all_ok = all(results.values())
    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        primary_ok=results["primary"],
        replica1_ok=results["replica1"],
        replica2_ok=results["replica2"],
    )
