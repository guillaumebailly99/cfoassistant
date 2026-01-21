import pytest
from datetime import date
from unittest.mock import MagicMock
from app.services.calculation.period_parser import PeriodParser
from app.models.period import PeriodRange


def test_parse_yyyy_mm():
    parser = PeriodParser()
    result = parser.parse("2023-01")
    assert result.start_date == date(2023, 1, 1)
    assert result.end_date == date(2023, 1, 31)


def test_parse_quarter():
    parser = PeriodParser()
    result = parser.parse("Q1 2023")
    assert result.start_date == date(2023, 1, 1)
    assert result.end_date == date(2023, 3, 31)

    result = parser.parse("Q4 2023")
    assert result.start_date == date(2023, 10, 1)
    assert result.end_date == date(2023, 12, 31)


def test_parse_year():
    parser = PeriodParser()
    result = parser.parse("2023")
    assert result.start_date == date(2023, 1, 1)
    assert result.end_date == date(2023, 12, 31)


def test_parse_month_names_en():
    parser = PeriodParser(default_year=2023)
    result = parser.parse("January")
    assert result.start_date == date(2023, 1, 1)
    assert result.end_date == date(2023, 1, 31)

    result = parser.parse("March 2024")
    assert result.start_date == date(2024, 3, 1)
    assert result.end_date == date(2024, 3, 31)


def test_parse_month_names_fr():
    parser = PeriodParser(default_year=2023)
    result = parser.parse("Janvier")
    assert result.start_date == date(2023, 1, 1)
    assert result.end_date == date(2023, 1, 31)

    result = parser.parse("Février 2024")
    assert result.start_date == date(2024, 2, 1)
    assert result.end_date == date(2024, 2, 29)  # 2024 is leap year


def test_parse_relative_last_month():
    parser = PeriodParser()
    # This depends on current date, so we'll just check it returns a PeriodRange
    result = parser.parse("last month")
    assert isinstance(result, PeriodRange)
    assert result.start_date < result.end_date
    assert result.start_date.day == 1


def test_parse_relative_ytd():
    parser = PeriodParser(default_year=2023)
    result = parser.parse("ytd")
    assert result.start_date == date(2023, 1, 1)
    # Since 2023 is in the past, it should go until end of year
    assert result.end_date == date(2023, 12, 31)

    # If default year is current year
    current_year = date.today().year
    parser_current = PeriodParser(default_year=current_year)
    result_current = parser_current.parse("ytd")
    assert result_current.start_date == date(current_year, 1, 1)
    assert result_current.end_date.year == current_year


def test_parse_invalid():
    parser = PeriodParser()
    with pytest.raises(ValueError):
        parser.parse("invalid-period")


def test_default_year_inference():
    # Mock the OperationRepository
    mock_repo = MagicMock()
    mock_repo.get_latest_operation_year.return_value = 2022

    parser = PeriodParser(operation_repo=mock_repo)
    assert parser.default_year == 2022

    # Test parsing with inferred year
    result = parser.parse("March")
    assert result.start_date == date(2022, 3, 1)

