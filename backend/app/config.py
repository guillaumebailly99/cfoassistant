"""Application configuration using Pydantic Settings."""

import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Base directory of the project (financebro/)
    BASE_DIR: Path = Path(__file__).parent.parent.parent

    DATABASE_PATH: str = str(Path("./data/cfo_assistant.duckdb"))
    CONFIG_PATH: str = str(Path("./config"))
    UPLOAD_PATH: str = str(Path("./data/uploads"))
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]
    
    # LLM Settings
    OPENAI_API_KEY: str  # Required: Set via environment variable or .env file
    LLM_MODEL: str = "gpt-4o"
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 2000

    def get_config_path(self) -> Path:
        """Get absolute path to config directory."""
        path = Path(self.CONFIG_PATH)
        if not path.is_absolute():
            # Try relative to current working directory first, then relative to project base
            if not path.exists():
                path = self.BASE_DIR / self.CONFIG_PATH
        return path

    model_config = {
        "env_file": str(Path(__file__).parent.parent / ".env"),
        "env_file_encoding": "utf-8"
    }


settings = Settings()

