from typing import Dict, Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


class ColumnMapping(BaseModel):
    """Mapping of FEC columns to internal operation fields."""
    model_config = ConfigDict(populate_by_name=True)

    journal_code: str = Field(..., alias="JournalCode")
    journal_label: Optional[str] = Field(None, alias="JournalLib")
    operation_date: str = Field(..., alias="EcritureDate")
    account_number: str = Field(..., alias="CompteNum")
    account_label: Optional[str] = Field(None, alias="CompteLib")
    document_ref: Optional[str] = Field(None, alias="PieceRef")
    document_date: Optional[str] = Field(None, alias="PieceDate")
    operation_label: Optional[str] = Field(None, alias="EcritureLib")
    debit: str = Field(..., alias="Debit")
    credit: str = Field(..., alias="Credit")
    currency: Optional[str] = Field("EUR", alias="Devise")
    amount_currency: Optional[str] = Field(None, alias="Montantdevise")
    aux_account_number: Optional[str] = Field(None, alias="CompAuxNum")
    aux_account_label: Optional[str] = Field(None, alias="CompAuxLib")


class MappingConfig(BaseModel):
    """Configuration for a specific FEC format mapping."""

    name: str
    description: Optional[str] = None
    version: str = "1.0"
    columns: Dict[str, str]
    date_format: str = "%Y%m%d"
    decimal_separator: str = ","
    encoding: str = "utf-8"
    delimiter: str = "\t"

    @field_validator("columns")
    @classmethod
    def validate_required_columns(cls, v: Dict[str, str]) -> Dict[str, str]:
        """Ensure all required internal fields are mapped."""
        required_fields = {
            "journal_code",
            "operation_date",
            "account_number",
            "debit",
            "credit",
        }
        mapped_internal_fields = set(v.values())
        missing = required_fields - mapped_internal_fields
        if missing:
            raise ValueError(f"Missing required internal field mappings: {missing}")
        return v

