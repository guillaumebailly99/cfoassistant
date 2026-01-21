from fastapi import APIRouter, Depends, Query
from typing import Optional

from app.models.operation import OperationsListResponse, OperationFilters
from app.repositories.operation_repository import OperationRepository

router = APIRouter(prefix="/operations", tags=["operations"])


@router.get("", response_model=OperationsListResponse)
async def get_operations(
    filters: OperationFilters = Depends(),
    repo: OperationRepository = Depends(OperationRepository)
):
    """
    Get a paginated list of operations with optional filters and summary statistics.
    """
    items, total = repo.get_operations(
        period=filters.period,
        account_number=filters.account_number,
        journal_code=filters.journal_code,
        limit=filters.limit,
        offset=filters.offset
    )
    
    summary = repo.get_summary(
        period=filters.period,
        account_number=filters.account_number,
        journal_code=filters.journal_code
    )
    
    return OperationsListResponse(
        items=items,
        total=total,
        offset=filters.offset,
        limit=filters.limit,
        summary=summary
    )

