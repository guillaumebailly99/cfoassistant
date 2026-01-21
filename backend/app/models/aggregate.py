from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator


class AggregateDefinition(BaseModel):
    """Definition of a financial aggregate/KPI."""
    code: str
    name: str
    formula: Literal["SUM", "CALC"]
    accounts: Optional[List[str]] = None
    expression: Optional[str] = None
    sign: int = Field(1, description="Multiplier for the result (1 or -1)")

    @model_validator(mode="after")
    def validate_formula_requirements(self) -> "AggregateDefinition":
        if self.formula == "SUM":
            if not self.accounts:
                raise ValueError("Formula 'SUM' requires 'accounts' to be specified.")
            if self.expression:
                raise ValueError("Formula 'SUM' should not have an 'expression'.")
        elif self.formula == "CALC":
            if not self.expression:
                raise ValueError("Formula 'CALC' requires 'expression' to be specified.")
            if self.accounts:
                raise ValueError("Formula 'CALC' should not have 'accounts'.")
        return self


class AggregateConfig(BaseModel):
    """Configuration for a set of aggregates."""
    name: Optional[str] = None
    version: str = "1.0"
    aggregates: List[AggregateDefinition]


class AggregateResult(BaseModel):
    """Result of an aggregate calculation."""
    code: str
    name: str
    value: float
    period: str  # Original period query string
    start_date: date
    end_date: date
    currency: str = "EUR"
    accounts_matched: int = 0
    source_files: List[str] = Field(default_factory=list)


class AccountBreakdownItem(BaseModel):
    """Breakdown of an aggregate by account."""
    account_number: str
    account_label: Optional[str] = None
    value: float
    percentage: float = 0.0
    match_count: int


class AggregateBreakdown(BaseModel):
    """Full breakdown of an aggregate calculation."""
    code: str
    name: str
    total_value: float
    period: str
    start_date: date
    end_date: date
    currency: str = "EUR"
    contributions: List[AccountBreakdownItem]
    calculated_at: Optional[date] = None


class AccountVarianceItem(BaseModel):
    """Variance analysis at account level."""
    account_number: str
    account_label: Optional[str] = None
    period1_value: float
    period2_value: float
    absolute_change: float


class AggregateComparison(BaseModel):
    """Comparison of an aggregate across two periods."""
    code: str
    name: str
    period1_value: float
    period2_value: float
    absolute_change: float
    percent_change: Optional[float] = None
    period1: str
    period2: str
    top_drivers: List[AccountVarianceItem]

