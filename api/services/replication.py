"""
Replication-related business logic.
"""

import asyncio
import time
import uuid

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine


async def measure_visibility_lag(
    primary: AsyncEngine,
    replica: AsyncEngine,
    replica_name: str,
    tenant_id: uuid.UUID,
    timeout_ms: int = 5000,
) -> dict:
    """
    Measure replication lag by inserting a marker on primary
    and polling the replica until it appears.

    Returns:
        dict with marker_id, timing info, and lag_ms

    Raises:
        TimeoutError if marker doesn't appear within timeout
    """
    # Insert marker on primary and record time
    start_time = time.perf_counter()
    async with primary.begin() as conn:
        result = await conn.execute(
            text("""
                INSERT INTO transactions (tenant_id, amount, type, status)
                VALUES (:tenant_id, 0.01, 'sale', 'completed')
                RETURNING transaction_id
            """),
            {"tenant_id": tenant_id},
        )
        marker_id = result.fetchone()[0]
    insert_time_ms = (time.perf_counter() - start_time) * 1000

    # Poll replica until marker appears or timeout
    deadline = time.perf_counter() + (timeout_ms / 1000)
    visible_time_ms = None

    while time.perf_counter() < deadline:
        async with replica.connect() as conn:
            result = await conn.execute(
                text("SELECT 1 FROM transactions WHERE transaction_id = :marker_id"),
                {"marker_id": marker_id},
            )
            if result.fetchone():
                visible_time_ms = (time.perf_counter() - start_time) * 1000
                break
        await asyncio.sleep(0.001)  # 1ms polling interval

    if visible_time_ms is None:
        raise TimeoutError(
            f"Marker not visible on {replica_name} within {timeout_ms}ms timeout"
        )

    lag_ms = visible_time_ms - insert_time_ms

    return {
        "marker_id": marker_id,
        "primary_insert_time_ms": round(insert_time_ms, 3),
        "replica_visible_time_ms": round(visible_time_ms, 3),
        "lag_ms": round(lag_ms, 3),
        "replica_used": replica_name,
    }
