"""
Replication status endpoint.
"""

from fastapi import APIRouter
from sqlalchemy import text

from db import get_primary
from models import ReplicationStatusRow, ReplicationStatusResponse

router = APIRouter(prefix="/replication", tags=["replication"])


@router.get("/status", response_model=ReplicationStatusResponse)
async def replication_status():
    """Query pg_stat_replication from primary to show connected replicas."""
    engine = get_primary()

    async with engine.connect() as conn:
        result = await conn.execute(
            text("""
                SELECT
                    client_addr::text,
                    state,
                    sent_lsn::text,
                    write_lsn::text,
                    flush_lsn::text,
                    replay_lsn::text,
                    sync_state
                FROM pg_stat_replication
            """)
        )
        rows = result.fetchall()

    replicas = [
        ReplicationStatusRow(
            client_addr=row[0],
            state=row[1],
            sent_lsn=row[2],
            write_lsn=row[3],
            flush_lsn=row[4],
            replay_lsn=row[5],
            sync_state=row[6],
        )
        for row in rows
    ]

    return ReplicationStatusResponse(served_by="primary", replicas=replicas)
