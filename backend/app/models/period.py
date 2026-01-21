from datetime import date
from pydantic import BaseModel


class PeriodRange(BaseModel):
    """
    Represents a date range for period-based queries.
    Used for filtering operations.
    """

    start_date: date
    end_date: date

