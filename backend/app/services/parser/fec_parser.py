import csv
import io
import logging
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Any, Optional, Iterator

import openpyxl
from app.models.mapping import MappingConfig
from app.models.operation import OperationCreate

logger = logging.getLogger(__name__)


class FECParserError(Exception):
    """Base exception for FEC parser errors."""
    pass


class FECParser:
    """Parser for French FEC (Fichier des Écritures Comptables) files."""

    def __init__(self, content: bytes, config: MappingConfig):
        self.content = content
        self.config = config
        self.is_excel = self.content.startswith(b"PK\x03\x04")
        if not self.is_excel:
            self.encoding = self._detect_encoding()
            self.delimiter = self._detect_delimiter()
        else:
            self.encoding = "utf-8" # Not really used for Excel but for consistency
            self.delimiter = None

    def _detect_encoding(self) -> str:
        """
        Detect file encoding.
        For MVP, we try UTF-8 then ISO-8859-1.
        """
        encodings = [self.config.encoding, "utf-8", "iso-8859-1", "cp1252"]
        for encoding in encodings:
            try:
                self.content.decode(encoding)
                logger.debug(f"Detected encoding: {encoding}")
                return encoding
            except UnicodeDecodeError:
                continue
        
        logger.warning("Could not detect encoding, falling back to utf-8")
        return "utf-8"

    def _detect_delimiter(self) -> str:
        """
        Detect the CSV delimiter.
        Tries to use the configured delimiter first, then common ones.
        """
        try:
            decoded_start = self.content[:4096].decode(self.encoding)
            
            # Use csv.Sniffer to detect delimiter
            sniffer = csv.Sniffer()
            dialect = sniffer.sniff(decoded_start, delimiters="\t;,|")
            logger.info(f"Detected delimiter: '{dialect.delimiter}'")
            return dialect.delimiter
        except Exception as e:
            logger.warning(f"Could not detect delimiter automatically: {e}. Using default: '{self.config.delimiter}'")
            return self.config.delimiter

    def _parse_date(self, date_str: str) -> datetime.date:
        """Parse date string using the configured format with fallbacks."""
        if not date_str:
            raise FECParserError("Empty date value")

        # Try configured format first
        formats_to_try = [self.config.date_format]
        
        # Add common fallbacks if not already there
        fallbacks = ["%Y%m%d", "%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"]
        for fmt in fallbacks:
            if fmt not in formats_to_try:
                formats_to_try.append(fmt)

        for fmt in formats_to_try:
            try:
                return datetime.strptime(date_str, fmt).date()
            except ValueError:
                continue
        
        logger.error(f"Error parsing date '{date_str}'. Tried formats: {formats_to_try}")
        raise FECParserError(f"Invalid date format: {date_str}")

    def _parse_decimal(self, decimal_str: str) -> Decimal:
        """Parse decimal string handling comma/period and thousand separators."""
        if not decimal_str:
            return Decimal("0.00")
        
        # 1. Strip whitespace
        val = decimal_str.strip()
        
        # 2. Handle thousands separators: common in French (space or non-breaking space)
        # We remove spaces only if they are not the decimal separator
        if self.config.decimal_separator != " ":
            val = val.replace(" ", "").replace("\u00a0", "")
            
        # 3. Replace configured decimal separator with "."
        val = val.replace(self.config.decimal_separator, ".")
        
        # 4. Remove any remaining characters that aren't digits, dot, or minus sign
        # This handles cases like "1.234,56" where "." was a thousands separator
        if "." in val:
            parts = val.split(".")
            # Keep only the last dot as decimal separator if there are multiple
            if len(parts) > 2:
                val = "".join(parts[:-1]) + "." + parts[-1]

        try:
            return Decimal(val)
        except Exception as e:
            logger.error(f"Error parsing decimal '{decimal_str}': {e}")
            return Decimal("0.00")

    def _get_excel_rows(self) -> Iterator[Dict[str, Any]]:
        """Read Excel file and yield rows as dictionaries."""
        wb = openpyxl.load_workbook(io.BytesIO(self.content), data_only=True)
        # Use the first sheet
        ws = wb.active
        
        # Get headers
        headers = []
        for cell in ws[1]:
            headers.append(str(cell.value).strip() if cell.value is not None else "")
        
        # Yield rows
        for row in ws.iter_rows(min_row=2):
            row_dict = {}
            for idx, cell in enumerate(row):
                if idx < len(headers):
                    header = headers[idx]
                    if header:
                        row_dict[header] = cell.value
            yield row_dict

    def parse(self, source_file_id: Any) -> List[OperationCreate]:
        """
        Parse the FEC content and return a list of OperationCreate objects.
        
        Args:
            source_file_id: UUID of the source file these operations belong to.
        """
        if self.is_excel:
            rows = self._get_excel_rows()
            logger.info("Parsing Excel file")
        else:
            decoded_content = self.content.decode(self.encoding)
            f = io.StringIO(decoded_content)
            reader = csv.DictReader(f, delimiter=self.delimiter)
            
            # Standardize field names: strip whitespace and handle case-insensitivity
            if reader.fieldnames:
                reader.fieldnames = [name.strip() for name in reader.fieldnames]
                logger.info(f"File headers found: {reader.fieldnames}")
            rows = reader

        operations: List[OperationCreate] = []
        
        # Inverse mapping: from file column names to internal fields
        # Create a case-insensitive mapping lookup
        file_to_internal = {k.strip().lower(): v for k, v in self.config.columns.items()}
        
        for row_idx, row in enumerate(rows, start=2):  # start=2 because header is row 1
            # Standardize row keys to lowercase and strip whitespace
            clean_row = {k.lower().strip() if k else k: v for k, v in row.items()}
            
            try:
                # Extract fields using mapping
                op_data: Dict[str, Any] = {"source_file_id": source_file_id}
                
                # Check if the row is empty
                if not any(v is not None and v != "" for v in clean_row.values()):
                    continue

                for file_col_lower, internal_field in file_to_internal.items():
                    if file_col_lower in clean_row:
                        val = clean_row[file_col_lower]
                        
                        if val is None or val == "":
                            if internal_field in ["debit", "credit"]:
                                op_data[internal_field] = Decimal("0.00")
                            continue

                        if internal_field in ["operation_date", "document_date"]:
                            if isinstance(val, (datetime, date)):
                                op_data[internal_field] = val if isinstance(val, date) else val.date()
                            else:
                                op_data[internal_field] = self._parse_date(str(val).strip())
                        elif internal_field in ["debit", "credit", "amount_currency"]:
                            if isinstance(val, (int, float, Decimal)):
                                op_data[internal_field] = Decimal(str(val))
                            else:
                                op_data[internal_field] = self._parse_decimal(str(val).strip())
                        else:
                            op_data[internal_field] = str(val).strip()
                
                # Basic validation: ensure required fields are present after mapping
                required_fields = ["journal_code", "operation_date", "account_number"]
                missing_fields = [f for f in required_fields if f not in op_data or op_data[f] is None]
                
                if missing_fields:
                    if row_idx < 10: # Only log first few rows to avoid log flooding
                        logger.warning(f"Row {row_idx}: Missing required fields {missing_fields}. Found keys: {list(clean_row.keys())}")
                    continue
                
                operations.append(OperationCreate(**op_data))
                
            except Exception as e:
                logger.error(f"Error parsing row {row_idx}: {e}")
                # For MVP, we continue parsing other rows but log the error
                continue
        
        logger.info(f"Successfully parsed {len(operations)} operations")
        return operations

