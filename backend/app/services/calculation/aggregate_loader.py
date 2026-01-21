import json
import logging
from pathlib import Path
from typing import List
from pydantic import ValidationError

from app.config import settings
from app.models.aggregate import AggregateConfig, AggregateDefinition
from app.services.calculation.dependency_validator import validate_circular_dependencies, CircularDependencyError

logger = logging.getLogger(__name__)


class AggregateLoaderError(Exception):
    """Base exception for aggregate loader errors."""
    pass


class AggregateNotFoundError(AggregateLoaderError):
    """Raised when an aggregate configuration file is not found."""
    pass


class AggregateValidationError(AggregateLoaderError):
    """Raised when an aggregate configuration file fails validation."""
    pass


def load_aggregates(config_name: str = "default") -> List[AggregateDefinition]:
    """
    Load aggregate definitions from a JSON configuration file.

    Args:
        config_name: Name of the configuration file (without .json extension).
                     Defaults to "default".

    Returns:
        List[AggregateDefinition]: The list of loaded and validated aggregates.

    Raises:
        AggregateNotFoundError: If the configuration file does not exist.
        AggregateValidationError: If the configuration file is invalid.
    """
    config_path = settings.get_config_path() / "aggregates" / f"{config_name}.json"

    if not config_path.exists():
        logger.error(f"Aggregate configuration file not found: {config_path}")
        raise AggregateNotFoundError(f"Aggregate configuration '{config_name}' not found at {config_path}")

    try:
        with open(config_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        config = AggregateConfig(**data)
        
        # Validate circular dependencies for CALC expressions
        validate_circular_dependencies(config.aggregates)
        
        return config.aggregates
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in aggregate configuration file {config_path}: {e}")
        raise AggregateValidationError(f"Invalid JSON in aggregate configuration file '{config_name}': {e}")
    except ValidationError as e:
        logger.error(f"Validation error in aggregate configuration file {config_path}: {e}")
        raise AggregateValidationError(f"Aggregate configuration '{config_name}' failed validation: {e}")
    except CircularDependencyError as e:
        logger.error(f"Circular dependency error in aggregate configuration file {config_path}: {e}")
        raise AggregateValidationError(str(e))
    except Exception as e:
        logger.error(f"Unexpected error loading aggregate configuration {config_name}: {e}")
        raise AggregateLoaderError(f"Failed to load aggregate configuration '{config_name}': {e}")

