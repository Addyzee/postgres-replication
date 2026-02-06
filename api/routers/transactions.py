"""
Transaction and tenant endpoints.
"""

from typing import Literal

from fastapi import APIRouter, Query, HTTPException
from sqlalchemy import text

from db import get_primary, get_replica
from models import (
    TransactionCreate,
    TransactionResponse,
    TenantOut,
    TenantsResponse,
)

router = APIRouter(tags=["transactions"])


@router.get("/tenants", response_model=TenantsResponse)
async def list_tenants():
    """List all tenants (for convenience when creating transactions)."""
    engine = get_primary()

    async with engine.connect() as conn:
        result = await conn.execute(
            text("SELECT tenant_id, name, plan FROM tenants ORDER BY name LIMIT 20")
        )
        rows = result.fetchall()

    tenants = [
        TenantOut(tenant_id=str(row[0]), name=row[1], plan=row[2])
        for row in rows
    ]
    return TenantsResponse(served_by="primary", tenants=tenants)


@router.post("/transactions", response_model=TransactionResponse)
async def create_transaction(txn: TransactionCreate):
    """Insert a transaction on the primary database."""
    engine = get_primary()

    async with engine.begin() as conn:
        result = await conn.execute(
            text("""
                INSERT INTO transactions (tenant_id, amount, type, status)
                VALUES (:tenant_id, :amount, :type, :status)
                RETURNING transaction_id, tenant_id, amount, type, status, created_at
            """),
            {
                "tenant_id": txn.tenant_id,
                "amount": txn.amount,
                "type": txn.type,
                "status": txn.status,
            },
        )
        row = result.fetchone()

    return TransactionResponse(
        transaction_id=row[0],
        tenant_id=row[1],
        amount=row[2],
        type=row[3],
        status=row[4],
        created_at=row[5].isoformat(),
        served_by="primary",
    )


@router.get("/transactions/latest", response_model=TransactionResponse)
async def get_latest_transaction(
    replica: Literal["rr", "1", "2"] = Query(
        default="rr",
        description="Replica selection: rr=round-robin, 1=replica1, 2=replica2",
    ),
):
    """Read the latest transaction from a replica."""
    engine, replica_name = get_replica(replica)

    async with engine.connect() as conn:
        result = await conn.execute(
            text("""
                SELECT transaction_id, tenant_id, amount, type, status, created_at
                FROM transactions
                ORDER BY created_at DESC
                LIMIT 1
            """)
        )
        row = result.fetchone()

    if not row:
        raise HTTPException(status_code=404, detail="No transactions found")

    return TransactionResponse(
        transaction_id=row[0],
        tenant_id=row[1],
        amount=row[2],
        type=row[3],
        status=row[4],
        created_at=row[5].isoformat(),
        served_by=replica_name,
    )
