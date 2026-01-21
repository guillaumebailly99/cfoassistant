from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field, ConfigDict


class OperationBase(BaseModel):
    """Base schema for an operation."""
    journal_code: str
    journal_label: Optional[str] = None
    operation_date: date
    account_number: str
    account_label: Optional[str] = None
    aux_account_number: Optional[str] = None
    aux_account_label: Optional[str] = None
    document_ref: Optional[str] = None
    document_date: Optional[date] = None
    operation_label: Optional[str] = None
    debit: Decimal = Field(default=Decimal("0.00"), decimal_places=2)
    credit: Decimal = Field(default=Decimal("0.00"), decimal_places=2)
    currency: str = "EUR"
    amount_currency: Optional[Decimal] = Field(None, decimal_places=2)


class OperationCreate(OperationBase):
    """Schema for creating a new operation."""
    source_file_id: UUID


class Operation(OperationBase):
    """Schema for an operation in the database."""
    model_config = ConfigDict(from_attributes=True)

    operation_id: UUID
    source_file_id: UUID


class OperationResponse(Operation):
    """Extended operation schema for API responses including source file info."""
    filename: Optional[str] = None
    imported_at: Optional[datetime] = None
    version: Optional[int] = None


class OperationFilters(BaseModel):
    """Filter parameters for querying operations."""
    period: Optional[str] = None
    account_number: Optional[str] = None
    journal_code: Optional[str] = None
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class OperationsSummary(BaseModel):
    """Summary statistics for a list of operations."""
    total_count: int = 0
    total_debit: Decimal = Field(default=Decimal("0.00"), decimal_places=2)
    total_credit: Decimal = Field(default=Decimal("0.00"), decimal_places=2)
    balance: Decimal = Field(default=Decimal("0.00"), decimal_places=2)


class OperationsListResponse(BaseModel):
    """Paginated list of operations with summary stats."""
    items: List[OperationResponse]
    total: int
    offset: int
    limit: int
    summary: OperationsSummary

