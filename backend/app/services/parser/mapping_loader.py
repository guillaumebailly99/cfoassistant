import json
import logging
from pathlib import Path
from pydantic import ValidationError

from app.config import settings
from app.models.mapping import MappingConfig

logger = logging.getLogger(__name__)


class MappingLoaderError(Exception):
    """Base exception for mapping loader errors."""
    pass


class MappingNotFoundError(MappingLoaderError):
    """Raised when a mapping file is not found."""
    pass


class MappingValidationError(MappingLoaderError):
    """Raised when a mapping file fails validation."""
    pass


def load_mapping(mapping_name: str) -> MappingConfig:
    """
    Load a mapping configuration from a JSON file.

    Args:
        mapping_name: Name of the mapping (without .json extension).

    Returns:
        MappingConfig: The loaded and validated mapping configuration.

    Raises:
        MappingNotFoundError: If the mapping file does not exist.
        MappingValidationError: If the mapping file is invalid.
    """
    mapping_path = settings.get_config_path() / "mappings" / f"{mapping_name}.json"

    if not mapping_path.exists():
        logger.error(f"Mapping file not found: {mapping_path}")
        raise MappingNotFoundError(f"Mapping '{mapping_name}' not found at {mapping_path}")

    try:
        with open(mapping_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        return MappingConfig(**data)
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in mapping file {mapping_path}: {e}")
        raise MappingValidationError(f"Invalid JSON in mapping file '{mapping_name}': {e}")
    except ValidationError as e:
        logger.error(f"Validation error in mapping file {mapping_path}: {e}")
        raise MappingValidationError(f"Mapping '{mapping_name}' failed validation: {e}")
    except Exception as e:
        logger.error(f"Unexpected error loading mapping {mapping_name}: {e}")
        raise MappingLoaderError(f"Failed to load mapping '{mapping_name}': {e}")

