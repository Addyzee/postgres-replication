"""
Demo endpoints for lag testing.
"""

from typing import Literal

from fastapi import APIRouter, Query, HTTPException
from sqlalchemy import text

from db import get_primary, get_replica
from models import WriteBurstResponse, VisibilityLagResponse
from services import measure_visibility_lag

router = APIRouter(prefix="/demo", tags=["demo"])


@router.post("/write-burst", response_model=WriteBurstResponse)
async def write_burst(
    n: int = Query(
        default=1000, ge=1, le=100000, description="Number of rows to insert"
    ),
):
    """
    Bulk insert n transactions on primary to generate WAL and induce replication lag.
    Uses a random tenant for simplicity.
    """
    engine = get_primary()

    async with engine.begin() as conn:
        # Get a random tenant_id
        result = await conn.execute(
            text("SELECT tenant_id FROM tenants ORDER BY random() LIMIT 1")
        )
        tenant_row = result.fetchone()
        if not tenant_row:
            raise HTTPException(status_code=500, detail="No tenants found")
        tenant_id = tenant_row[0]

        # Bulk insert using generate_series
        await conn.execute(
            text("""
                INSERT INTO transactions (tenant_id, amount, type, status)
                SELECT
                    :tenant_id,
                    round((random() * 1000)::numeric, 2),
                    CASE WHEN random() < 0.1 THEN 'refund' ELSE 'sale' END,
                    'completed'
                FROM generate_series(1, :n)
            """),
            {"tenant_id": tenant_id, "n": n},
        )

    return WriteBurstResponse(inserted=n, served_by="primary")


@router.get("/visibility-lag", response_model=VisibilityLagResponse)
async def visibility_lag(
    replica: Literal["1", "2"] = Query(
        default="1", description="Which replica to test: 1 or 2"
    ),
    timeout_ms: int = Query(
        default=5000, ge=100, le=30000, description="Max wait time in ms"
    ),
):
    """
    Measure replication lag by:
    1. Inserting a marker transaction on primary
    2. Polling the chosen replica until the marker appears
    3. Returning the time delta
    """
    primary = get_primary()
    replica_engine, replica_name = get_replica(replica)

    # Get a tenant for the marker
    async with primary.connect() as conn:
        result = await conn.execute(text("SELECT tenant_id FROM tenants LIMIT 1"))
        tenant_row = result.fetchone()
        if not tenant_row:
            raise HTTPException(status_code=500, detail="No tenants found")
        tenant_id = tenant_row[0]

    try:
        lag_result = await measure_visibility_lag(
            primary=primary,
            replica=replica_engine,
            replica_name=replica_name,
            tenant_id=tenant_id,
            timeout_ms=timeout_ms,
        )
    except TimeoutError as e:
        raise HTTPException(status_code=408, detail=str(e))

    return VisibilityLagResponse(**lag_result)
