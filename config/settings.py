"""BitePulse project configuration and environment settings.

Provides paths, scale targets, random seeds, and database connection helpers.
Secrets are read from environment variables or .env; no credentials are hardcoded.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
    # Load .env from project root if it exists
    _ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
    if _ENV_PATH.exists():
        load_dotenv(dotenv_path=_ENV_PATH)
except ImportError:
    pass


class Settings:
    """Project-wide settings and paths for BitePulse."""

    # Project Root & Directory Paths
    PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent
    CONFIG_DIR: Path = PROJECT_ROOT / "config"
    DATA_DIR: Path = PROJECT_ROOT / "data"
    DATA_RAW_DIR: Path = DATA_DIR / "raw"
    DATA_PROCESSED_DIR: Path = DATA_DIR / "processed"
    SRC_DIR: Path = PROJECT_ROOT / "src"
    SQL_DIR: Path = PROJECT_ROOT / "sql"
    SQL_SCHEMA_DIR: Path = SQL_DIR / "schema"
    SQL_ANALYSIS_DIR: Path = SQL_DIR / "analysis"
    TESTS_DIR: Path = PROJECT_ROOT / "tests"
    POWERBI_DIR: Path = PROJECT_ROOT / "powerbi"
    DOCS_DIR: Path = PROJECT_ROOT / "docs"

    # Reproducibility & Date Range
    RANDOM_SEED: int = int(os.getenv("BITEPULSE_RANDOM_SEED", "42"))
    START_DATE: date = date.fromisoformat(os.getenv("BITEPULSE_START_DATE", "2025-01-01"))
    END_DATE: date = date.fromisoformat(os.getenv("BITEPULSE_END_DATE", "2025-12-31"))

    # Approved Synthetic Target Scale
    NUM_USERS: int = int(os.getenv("BITEPULSE_NUM_USERS", "15000"))
    NUM_RESTAURANTS: int = int(os.getenv("BITEPULSE_NUM_RESTAURANTS", "350"))
    NUM_MENU_ITEMS: int = int(os.getenv("BITEPULSE_NUM_MENU_ITEMS", "5000"))
    NUM_SESSIONS: int = int(os.getenv("BITEPULSE_NUM_SESSIONS", "180000"))
    NUM_EVENTS: int = int(os.getenv("BITEPULSE_NUM_EVENTS", "1200000"))
    NUM_ORDERS: int = int(os.getenv("BITEPULSE_NUM_ORDERS", "50000"))
    ESTIMATED_ORDER_ITEMS: int = int(os.getenv("BITEPULSE_ESTIMATED_ORDER_ITEMS", "125000"))

    # Database Configuration (secrets loaded via environment only)
    DB_HOST: str = os.getenv("BITEPULSE_DB_HOST", "localhost")
    DB_PORT: int = int(os.getenv("BITEPULSE_DB_PORT", "5432"))
    DB_NAME: str = os.getenv("BITEPULSE_DB_NAME", "bitepulse_db")
    DB_USER: str = os.getenv("BITEPULSE_DB_USER", "postgres")
    _DB_PASSWORD: Optional[str] = os.getenv("BITEPULSE_DB_PASSWORD")

    # Logging
    LOG_LEVEL: str = os.getenv("BITEPULSE_LOG_LEVEL", "INFO")

    @property
    def db_password(self) -> Optional[str]:
        """Access the database password safely."""
        return self._DB_PASSWORD

    def get_database_uri(self, hide_password: bool = False) -> str:
        """Construct the SQLAlchemy PostgreSQL connection URI.
        
        Args:
            hide_password: If True, replaces actual password with '***' for safe logging.
        """
        pwd = self._DB_PASSWORD or ""
        pwd_display = "***" if (hide_password and pwd) else pwd
        auth = f"{self.DB_USER}:{pwd_display}" if pwd_display else self.DB_USER
        return f"postgresql://{auth}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    def ensure_directories(self) -> None:
        """Ensure all required project directories exist."""
        directories = [
            self.DATA_RAW_DIR,
            self.DATA_PROCESSED_DIR,
            self.SQL_SCHEMA_DIR,
            self.SQL_ANALYSIS_DIR,
            self.TESTS_DIR,
            self.POWERBI_DIR,
            self.DOCS_DIR,
        ]
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)


settings = Settings()
