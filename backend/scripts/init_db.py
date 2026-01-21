#!/usr/bin/env python3
"""Database initialization CLI script.

This script initializes or resets the DuckDB schema and seeds reference data.

Usage:
    python -m scripts.init_db          # Initialize schema
    python -m scripts.init_db --reset  # Reset schema (drops all data!)
    python -m scripts.init_db --seed   # Initialize and seed PCG data
"""

import argparse
import logging
import sys
from pathlib import Path

# Add parent directory to path for imports when running as script
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.connection import get_connection
from app.db.schema import init_schema, reset_schema
from app.db.seed_data import seed_accounts

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> int:
    """Main entry point for database initialization."""
    parser = argparse.ArgumentParser(
        description="Initialize or reset the CFO Assistant database schema."
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset the database schema (WARNING: deletes all data!)",
    )
    parser.add_argument(
        "--seed",
        action="store_true",
        help="Seed the database with French PCG reference data",
    )
    args = parser.parse_args()

    try:
        conn = get_connection()

        if args.reset:
            logger.warning("Resetting database schema...")
            reset_schema(conn)
            logger.info("Schema reset complete.")
        else:
            logger.info("Initializing database schema...")
            init_schema(conn)
            logger.info("Schema initialization complete.")

        if args.seed:
            logger.info("Seeding French PCG reference data...")
            seed_accounts(conn)
            logger.info("Seed data loaded successfully.")

        conn.close()
        return 0

    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

