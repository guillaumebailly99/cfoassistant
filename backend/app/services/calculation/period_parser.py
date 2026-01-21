import re
import calendar
from datetime import date, timedelta
from typing import Optional

from app.models.period import PeriodRange
from app.repositories.operation_repository import OperationRepository


class PeriodParser:
    """
    Parses natural language and formatted period references into date ranges.
    Supports English and French month names, quarters, years, and relative periods.
    """

    MONTHS_EN = {
        "january": 1,
        "february": 2,
        "march": 3,
        "april": 4,
        "may": 5,
        "june": 6,
        "july": 7,
        "august": 8,
        "september": 9,
        "october": 10,
        "november": 11,
        "december": 12,
        "jan": 1,
        "feb": 2,
        "mar": 3,
        "apr": 4,
        "jun": 6,
        "jul": 7,
        "aug": 8,
        "sep": 9,
        "oct": 10,
        "nov": 11,
        "dec": 12,
    }
    MONTHS_FR = {
        "janvier": 1,
        "février": 2,
        "mars": 3,
        "avril": 4,
        "mai": 5,
        "juin": 6,
        "juillet": 7,
        "août": 8,
        "septembre": 9,
        "octobre": 10,
        "novembre": 11,
        "décembre": 12,
        "janv": 1,
        "févr": 2,
        "avr": 4,
        "sept": 9,
        "octo": 10,
        "nove": 11,
        "déce": 12,
    }

    # Combined month mapping
    MONTH_MAP = {**MONTHS_EN, **MONTHS_FR}

    def __init__(
        self,
        operation_repo: Optional[OperationRepository] = None,
        default_year: Optional[int] = None,
    ):
        """
        Initialize the period parser.

        Args:
            operation_repo: Optional repository to fetch the latest year from data.
            default_year: Optional explicit default year. Takes precedence over repository.
        """
        self._operation_repo = operation_repo
        self._explicit_default_year = default_year
        self._cached_default_year = None

    @property
    def default_year(self) -> int:
        """Get the default year, either explicit, from data, or current year."""
        if self._explicit_default_year:
            return self._explicit_default_year

        if self._cached_default_year:
            return self._cached_default_year

        if self._operation_repo:
            latest_year = self._operation_repo.get_latest_operation_year()
            if latest_year:
                self._cached_default_year = latest_year
                return latest_year

        # Fallback to current year
        self._cached_default_year = date.today().year
        return self._cached_default_year

    def parse(self, period_str: str) -> PeriodRange:
        """
        Parse a period string into a PeriodRange.

        Supported formats:
        - YYYY-MM
        - QN YYYY or QN
        - YYYY
        - Month name (English/French) [YYYY]
        - "last month"
        - "ytd"
        """
        period_str = period_str.strip().lower()

        # 1. YYYY-MM
        match = re.match(r"^(\d{4})-(\d{2})$", period_str)
        if match:
            year, month = map(int, match.groups())
            if 1 <= month <= 12:
                return self._get_month_range(year, month)

        # 2. QN YYYY or QN
        match = re.match(r"^q([1-4])(?:\s+(\d{4}))?$", period_str)
        if match:
            quarter, year = match.groups()
            year_val = int(year) if year else self.default_year
            return self._get_quarter_range(year_val, int(quarter))

        # 3. YYYY
        match = re.match(r"^(\d{4})$", period_str)
        if match:
            year_val = int(match.group(1))
            return PeriodRange(
                start_date=date(year_val, 1, 1), end_date=date(year_val, 12, 31)
            )

        # 4. Month names (with optional year)
        # Sort keys by length descending to match longer names first
        sorted_month_names = sorted(self.MONTH_MAP.keys(), key=len, reverse=True)
        month_pattern = "|".join(re.escape(name) for name in sorted_month_names)
        regex = r"^({})(?:\s+(\d{{4}}))?$".format(month_pattern)
        match = re.match(regex, period_str)
        if match:
            month_name, year = match.groups()
            month = self.MONTH_MAP[month_name]
            year_val = int(year) if year else self.default_year
            return self._get_month_range(year_val, month)

        # 5. Relative periods
        if period_str == "last month":
            today = date.today()
            first_day_current_month = today.replace(day=1)
            last_day_last_month = first_day_current_month - timedelta(days=1)
            return self._get_month_range(
                last_day_last_month.year, last_day_last_month.month
            )

        if period_str == "ytd":
            # Year to date: Jan 1st of current/latest year until the end of the current month.
            today = date.today()
            year_val = self.default_year
            # For YTD, if we are in the default year, we go until current month.
            # If default year is in the past, we go until end of that year.
            if year_val < today.year:
                return PeriodRange(
                    start_date=date(year_val, 1, 1), end_date=date(year_val, 12, 31)
                )
            else:
                _, last_day = calendar.monthrange(year_val, today.month)
                return PeriodRange(
                    start_date=date(year_val, 1, 1),
                    end_date=date(year_val, today.month, last_day),
                )

        raise ValueError(f"Could not parse period string: {period_str}")

    def _get_month_range(self, year: int, month: int) -> PeriodRange:
        _, last_day = calendar.monthrange(year, month)
        return PeriodRange(
            start_date=date(year, month, 1), end_date=date(year, month, last_day)
        )

    def _get_quarter_range(self, year: int, quarter: int) -> PeriodRange:
        start_month = (quarter - 1) * 3 + 1
        end_month = start_month + 2
        _, last_day = calendar.monthrange(year, end_month)
        return PeriodRange(
            start_date=date(year, start_month, 1),
            end_date=date(year, end_month, last_day),
        )

