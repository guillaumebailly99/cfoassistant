import logging
import re
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.models.api import UploadResponse
from app.repositories.file_repository import FileRepository
from app.repositories.operation_repository import OperationRepository
from app.services.parser.fec_parser import FECParser, FECParserError
from app.services.parser.mapping_loader import MappingLoaderError, load_mapping

router = APIRouter()
logger = logging.getLogger(__name__)


def get_file_repo():
    """Dependency for FileRepository."""
    repo = FileRepository()
    try:
        yield repo
    finally:
        repo.close()


def get_op_repo():
    """Dependency for OperationRepository."""
    repo = OperationRepository()
    try:
        yield repo
    finally:
        repo.close()


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    mapping: str = Form("fec_standard"),
    file_repo: FileRepository = Depends(get_file_repo),
    op_repo: OperationRepository = Depends(get_op_repo),
) -> UploadResponse:
    """
    Upload an FEC file, parse it, and store operations in the database.

    Args:
        file: The FEC file to upload (txt, csv or xlsx).
        mapping: The mapping configuration to use (defaults to 'fec_standard').
        file_repo: Injected file repository.
        op_repo: Injected operation repository.

    Returns:
        UploadResponse: Details of the imported file.

    Raises:
        HTTPException: For validation errors or internal processing failures.
    """
    # 1. Validation: Extension and Size
    allowed_extensions = [".txt", ".csv", ".xlsx"]
    if not any(file.filename.lower().endswith(ext) for ext in allowed_extensions):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_extensions)}",
        )

    # Check file size (max 50MB)
    MAX_SIZE = 50 * 1024 * 1024
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File too large. Maximum size is 50MB.",
        )

    # 2. Load Mapping
    try:
        mapping_config = load_mapping(mapping)
    except MappingLoaderError as e:
        logger.error(f"Mapping error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # 3. Period extraction (Heuristic for MVP)
    # Try to find a 4-digit year in filename, or use current year
    year_match = re.search(r"20\d{2}", file.filename)
    period = year_match.group(0) if year_match else str(datetime.now().year)

    # 4. Duplicate detection (Heuristic: same name and period)
    existing = file_repo.get_file_by_name_and_period(file.filename, period)
    if existing:
        logger.warning(
            f"File {file.filename} for period {period} already exists (ID: {existing['file_id']})"
        )
        # For MVP, we allow duplicate imports but log a warning.
        # Future enhancement: prompt user to overwrite or increment version.

    # 5. Create source_file record
    try:
        file_id = file_repo.create_file_record(
            filename=file.filename, source_type="FEC", period=period
        )
    except Exception as e:
        logger.error(f"Failed to create file record: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error"
        )

    # 6. Parse File
    try:
        parser = FECParser(content, mapping_config)
        operations = parser.parse(file_id)

        if not operations:
            file_repo.update_file_status(file_id, "failed", 0)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid operations found in file",
            )

    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise
    except FECParserError as e:
        file_repo.update_file_status(file_id, "failed", 0)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        file_repo.update_file_status(file_id, "failed", 0)
        logger.error(f"Unexpected error during parsing: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error"
        )

    # 7. Bulk Insert
    try:
        op_repo.bulk_insert_operations(file_id, operations)
        file_repo.update_file_status(file_id, "success", len(operations))
    except Exception as e:
        file_repo.update_file_status(file_id, "failed", 0)
        logger.error(f"Failed to insert operations: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to store operations"
        )

    return UploadResponse(
        file_id=file_id,
        filename=file.filename,
        period=period,
        operations_count=len(operations),
        status="success",
    )

