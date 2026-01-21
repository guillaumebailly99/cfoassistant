import os
import uuid
from decimal import Decimal
from datetime import date
import pytest
from app.models.mapping import MappingConfig
from app.services.parser.mapping_loader import load_mapping, MappingNotFoundError
from app.services.parser.fec_parser import FECParser, FECParserError


@pytest.fixture
def standard_config():
    """Load the standard FEC mapping configuration."""
    return load_mapping("fec_standard")


@pytest.fixture
def comma_config():
    """Create a mapping configuration with comma decimal separator."""
    config = load_mapping("fec_standard")
    return config


def test_load_mapping_success():
    """Test loading an existing mapping file."""
    config = load_mapping("fec_standard")
    assert config.name == "FEC Standard"
    assert config.decimal_separator == ","
    assert "JournalCode" in config.columns


def test_load_mapping_not_found():
    """Test loading a non-existent mapping file."""
    with pytest.raises(MappingNotFoundError):
        load_mapping("non_existent_mapping")


def test_parse_standard_fec(standard_config):
    """Test parsing a standard FEC file with UTF-8 encoding and point decimals."""
    # We override the decimal separator for this specific test case
    standard_config.decimal_separator = "."
    
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_standard.txt")
    with open(file_path, "rb") as f:
        content = f.read()
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 3
    assert operations[0].journal_code == "VEN"
    assert operations[0].debit == Decimal("0.00")
    assert operations[0].credit == Decimal("1000.00")
    assert operations[0].operation_date == date(2026, 1, 1)
    assert operations[0].source_file_id == source_file_id
    assert operations[1].account_number == "411000"
    assert operations[1].debit == Decimal("1200.00")


def test_parse_comma_fec(comma_config):
    """Test parsing an FEC file with comma decimals and special characters."""
    file_path = os.path.join(os.path.dirname(__file__), "data", "sample_fec_comma.txt")
    with open(file_path, "rb") as f:
        content = f.read()
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, comma_config)
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 3
    # ACH	Achats	2	20260115	601000	Achats matières premières	... 500,50
    assert operations[0].journal_code == "ACH"
    assert operations[0].debit == Decimal("500.50")
    assert operations[0].operation_date == date(2026, 1, 15)
    assert operations[0].account_label == "Achats matières premières"


def test_parse_encoding_detection(standard_config):
    """Test that the parser handles different encodings."""
    content = "JournalCode\tEcritureDate\tCompteNum\tDebit\tCredit\nVEN\t20260101\t701000\t100,50\t0,00".encode("iso-8859-1")
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    # The parser should detect or try iso-8859-1
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 1
    assert operations[0].journal_code == "VEN"
    assert operations[0].debit == Decimal("100.50")


def test_invalid_date_format(standard_config):
    """Test error handling for truly invalid date formats."""
    # Use a date that is clearly invalid even with fallbacks
    content = "JournalCode\tEcritureDate\tCompteNum\tDebit\tCredit\nVEN\tinvalid-date\t701000\t100.50\t0.00".encode("utf-8")
    standard_config.decimal_separator = "."
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    # The parser logs error and skips the row, returning empty list if no valid rows
    operations = parser.parse(source_file_id)
    assert len(operations) == 0


def test_date_format_fallback(standard_config):
    """Test that the parser falls back to other common date formats."""
    # Mapping says %Y%m%d but file uses %d/%m/%Y
    content = "JournalCode\tEcritureDate\tCompteNum\tDebit\tCredit\nVEN\t31/12/2021\t701000\t100.50\t0.00".encode("utf-8")
    standard_config.decimal_separator = "."
    standard_config.date_format = "%Y%m%d"
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 1
    assert operations[0].operation_date == date(2021, 12, 31)


def test_decimal_parsing_with_spaces(standard_config):
    """Test parsing decimals with spaces as thousands separators."""
    content = "JournalCode\tEcritureDate\tCompteNum\tDebit\tCredit\nVEN\t20260101\t701000\t1 234,56\t0.00".encode("utf-8")
    standard_config.decimal_separator = ","
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 1
    assert operations[0].debit == Decimal("1234.56")


def test_missing_required_field_in_fec(standard_config):
    """Test behavior when a required field is missing in the FEC file content."""
    # Mapping says JournalCode is required, but we omit it in the content
    content = "EcritureDate\tCompteNum\tDebit\tCredit\n20260101\t701000\t100.50\t0.00".encode("utf-8")
    standard_config.decimal_separator = "."
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    # Pydantic validation will fail for OperationCreate, so the row will be skipped
    operations = parser.parse(source_file_id)
    assert len(operations) == 0

