"""PostgreSQL connection management and health checks for BitePulse."""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional, Tuple

import psycopg2
from psycopg2.extensions import connection as PgConnection

from config.settings import settings

logger = logging.getLogger("bitepulse.database")


def get_connection_params(db_name: Optional[str] = None) -> Dict[str, Any]:
    """Retrieve connection parameters from settings without leaking credentials."""
    return {
        "host": settings.DB_HOST,
        "port": settings.DB_PORT,
        "dbname": db_name or settings.DB_NAME,
        "user": settings.DB_USER,
        "password": settings.db_password,
        "connect_timeout": 3,
    }


def get_connection(db_name: Optional[str] = None) -> PgConnection:
    """Establish and return a new psycopg2 connection.
    
    Raises:
        ConnectionError: If connection fails, with sanitized, actionable error message.
    """
    params = get_connection_params(db_name=db_name)
    try:
        conn = psycopg2.connect(**params)
        return conn
    except psycopg2.OperationalError as e:
        safe_uri = settings.get_database_uri(hide_password=True)
        err_msg = str(e).strip()
        # Sanitize error to avoid any credential leakage
        if params.get("password") and params["password"] in err_msg:
            err_msg = err_msg.replace(params["password"], "***")

        logger.error("Failed to connect to PostgreSQL at %s: %s", safe_uri, err_msg)
        raise ConnectionError(
            f"Could not connect to PostgreSQL ({safe_uri}). Details: {err_msg}"
        ) from e


def test_connection(db_name: Optional[str] = None) -> Tuple[bool, Optional[str]]:
    """Test PostgreSQL connectivity.
    
    Returns:
        (True, None) if connection succeeded.
        (False, error_message) if connection failed.
    """
    try:
        conn = get_connection(db_name=db_name)
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            ver = cur.fetchone()[0]
        conn.close()
        return True, ver
    except Exception as e:
        return False, str(e)
