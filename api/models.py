"""
Pydantic models for request/response validation.
"""

import uuid
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


# Health
class HealthResponse(BaseModel):
    status: str
    primary_ok: bool
    replica1_ok: bool
    replica2_ok: bool


# Replication
class ReplicationStatusRow(BaseModel):
    client_addr: str | None
    state: str | None
    sent_lsn: str | None
    write_lsn: str | None
    flush_lsn: str | None
    replay_lsn: str | None
    sync_state: str | None


class ReplicationStatusResponse(BaseModel):
    served_by: str
    replicas: list[ReplicationStatusRow]


# Tenants
class TenantOut(BaseModel):
    tenant_id: str
    name: str
    plan: str


class TenantsResponse(BaseModel):
    served_by: str
    tenants: list[TenantOut]


# Transactions
class TransactionCreate(BaseModel):
    tenant_id: uuid.UUID
    amount: Decimal = Field(ge=0)
    type: Literal["sale", "refund"] = "sale"
    status: Literal["pending", "completed", "failed"] = "pending"


class TransactionResponse(BaseModel):
    transaction_id: uuid.UUID
    tenant_id: uuid.UUID
    amount: Decimal
    type: str
    status: str
    created_at: str
    served_by: str


# Demo
class WriteBurstResponse(BaseModel):
    inserted: int
    served_by: str


class VisibilityLagResponse(BaseModel):
    marker_id: uuid.UUID
    primary_insert_time_ms: float
    replica_visible_time_ms: float
    lag_ms: float
    replica_used: str
