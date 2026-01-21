import logging
from typing import List

from fastapi import APIRouter, Depends, Query

from app.models.api import FileMetadata
from app.repositories.file_repository import FileRepository

router = APIRouter()
logger = logging.getLogger(__name__)


def get_file_repo():
    """Dependency for FileRepository."""
    repo = FileRepository()
    try:
        yield repo
    finally:
        repo.close()


@router.get("", response_model=List[FileMetadata])
async def get_files(
    filenames: List[str] = Query(..., description="List of filenames to look up"),
    file_repo: FileRepository = Depends(get_file_repo),
) -> List[FileMetadata]:
    """
    Get metadata for a list of source files by their names.

    Args:
        filenames: The names of the files to look up.
        file_repo: Injected file repository.

    Returns:
        List[FileMetadata]: Metadata for the requested files.
    """
    try:
        files = file_repo.get_files_by_names(filenames)
        return [FileMetadata(**file) for file in files]
    except Exception as e:
        logger.error(f"Failed to fetch file metadata: {e}")
        raise

