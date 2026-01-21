import uuid
from decimal import Decimal
from datetime import date, datetime
import io
import openpyxl
import pytest
from app.services.parser.mapping_loader import load_mapping
from app.services.parser.fec_parser import FECParser


@pytest.fixture
def standard_config():
    """Load the standard FEC mapping configuration."""
    return load_mapping("fec_standard")


def create_excel_content(data):
    """Create a dummy Excel file in memory."""
    wb = openpyxl.Workbook()
    ws = wb.active
    
    # Write headers
    headers = list(data[0].keys())
    ws.append(headers)
    
    # Write rows
    for row in data:
        ws.append([row[h] for h in headers])
    
    img = io.BytesIO()
    wb.save(img)
    return img.getvalue()


def test_parse_excel_fec(standard_config):
    """Test parsing an Excel FEC file."""
    # Data matching fec_standard headers
    data = [
        {
            "JournalCode": "VEN",
            "JournalLib": "Ventes",
            "EcritureNum": "1",
            "EcritureDate": datetime(2026, 1, 1),
            "CompteNum": "701000",
            "CompteLib": "Ventes de produits",
            "PieceRef": "INV-001",
            "PieceDate": datetime(2026, 1, 1),
            "EcritureLib": "Vente client A",
            "Debit": 0,
            "Credit": 1000.50,
            "Devise": "EUR"
        },
        {
            "JournalCode": "VEN",
            "JournalLib": "Ventes",
            "EcritureNum": "1",
            "EcritureDate": date(2026, 1, 1),
            "CompteNum": "411000",
            "CompteLib": "Clients",
            "PieceRef": "INV-001",
            "PieceDate": date(2026, 1, 1),
            "EcritureLib": "Vente client A",
            "Debit": 1000.50,
            "Credit": 0,
            "Devise": "EUR"
        }
    ]
    
    content = create_excel_content(data)
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    
    assert parser.is_excel is True
    
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 2
    assert operations[0].journal_code == "VEN"
    assert operations[0].credit == Decimal("1000.50")
    assert operations[0].operation_date == date(2026, 1, 1)
    assert operations[1].account_number == "411000"
    assert operations[1].debit == Decimal("1000.50")


def test_parse_excel_with_string_dates_and_decimals(standard_config):
    """Test parsing Excel where dates and decimals are strings."""
    data = [
        {
            "JournalCode": "ACH",
            "EcritureDate": "20260215",
            "CompteNum": "601000",
            "Debit": "500,75",
            "Credit": "0"
        }
    ]
    
    content = create_excel_content(data)
    
    source_file_id = uuid.uuid4()
    parser = FECParser(content, standard_config)
    operations = parser.parse(source_file_id)
    
    assert len(operations) == 1
    assert operations[0].journal_code == "ACH"
    assert operations[0].operation_date == date(2026, 2, 15)
    assert operations[0].debit == Decimal("500.75")

