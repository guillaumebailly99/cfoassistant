from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_calculation_engine
from app.models.aggregate import (
    AggregateBreakdown,
    AggregateComparison,
    AggregateDefinition,
    AggregateResult,
)
from app.services.calculation.aggregate_loader import load_aggregates
from app.services.calculation.calculation_engine import CalculationEngine

router = APIRouter(prefix="/aggregates", tags=["aggregates"])


@router.get("", response_model=List[AggregateDefinition])
async def list_aggregates(config: str = "default"):
    """
    List all defined aggregates with their metadata.
    """
    try:
        return load_aggregates(config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/all", response_model=List[AggregateResult])
async def calculate_all(
    period: str = Query(..., description="Natural language period (e.g., '2023', 'Q3 2025')"),
    config: str = "default",
    engine: CalculationEngine = Depends(get_calculation_engine)
):
    """
    Calculate all aggregates for a given period.
    """
    try:
        return engine.calculate_all_aggregates(period, config)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "INVALID_PERIOD", "message": str(e)}}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{code}", response_model=AggregateResult)
async def get_aggregate(
    code: str,
    period: str = Query(..., description="Natural language period"),
    config: str = "default",
    engine: CalculationEngine = Depends(get_calculation_engine)
):
    """
    Calculate a specific aggregate for a given period.
    """
    try:
        result = engine.calculate_aggregate(code, period, config)
        if not result:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "AGGREGATE_NOT_FOUND",
                        "message": f"Aggregate {code} not found"
                    }
                }
            )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "INVALID_PERIOD", "message": str(e)}}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{code}/breakdown", response_model=AggregateBreakdown)
async def get_breakdown(
    code: str,
    period: str = Query(..., description="Natural language period"),
    config: str = "default",
    engine: CalculationEngine = Depends(get_calculation_engine)
):
    """
    Get breakdown by account for a specific aggregate.
    """
    try:
        result = engine.get_aggregate_breakdown(code, period, config)
        if not result:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "AGGREGATE_NOT_FOUND",
                        "message": f"Aggregate {code} not found"
                    }
                }
            )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "INVALID_PERIOD", "message": str(e)}}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{code}/compare", response_model=AggregateComparison)
async def compare_aggregate(
    code: str,
    period1: str = Query(..., description="First period (base)"),
    period2: str = Query(..., description="Second period (comparison)"),
    config: str = "default",
    engine: CalculationEngine = Depends(get_calculation_engine)
):
    """
    Compare an aggregate across two periods.
    """
    try:
        result = engine.compare_aggregate(code, period1, period2, config)
        if not result:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": {
                        "code": "AGGREGATE_NOT_FOUND",
                        "message": f"Aggregate {code} not found"
                    }
                }
            )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail={"error": {"code": "INVALID_PERIOD", "message": str(e)}}
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
