"""Data cleaning, safe parsing, and quarantine collection for BitePulse ETL."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple


class QuarantineCollector:
    """Collects invalid records that violate schema, relational, or business constraints."""

    def __init__(self):
        self._quarantine: Dict[str, List[Dict[str, Any]]] = {}

    def add(self, table_name: str, record: Dict[str, Any], reason: str) -> None:
        """Quarantine an invalid record with an explicit audit reason."""
        self._quarantine.setdefault(table_name, []).append({
            "record_data": str(record),
            "quarantine_reason": reason,
            "quarantine_timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

    def get_records(self, table_name: str) -> List[Dict[str, Any]]:
        """Retrieve all quarantined records for a given table."""
        return self._quarantine.get(table_name, [])

    def get_all(self) -> Dict[str, List[Dict[str, Any]]]:
        """Retrieve all quarantined records across all tables."""
        return self._quarantine

    def get_counts(self) -> Dict[str, int]:
        """Retrieve quarantine count by table."""
        return {table: len(recs) for table, recs in self._quarantine.items()}


def clean_string(val: Optional[str]) -> str:
    """Trim leading and trailing whitespace safely without modifying internal values."""
    if val is None:
        return ""
    return str(val).strip()


def parse_bool(val: Any) -> bool:
    """Safely parse boolean values from various representations."""
    if isinstance(val, bool):
        return val
    s = str(val).strip().lower()
    if s in ("true", "1", "t", "yes", "y"):
        return True
    if s in ("false", "0", "f", "no", "n", ""):
        return False
    raise ValueError(f"Cannot parse boolean from '{val}'")


def parse_int(val: Any) -> Optional[int]:
    """Parse integer value or return None if empty."""
    if val is None:
        return None
    s = str(val).strip()
    if s == "":
        return None
    return int(s)


def parse_float(val: Any, decimals: int = 2) -> float:
    """Parse float value and round to specified decimal places."""
    return round(float(val), decimals)


def parse_datetime(val: Any) -> Optional[datetime]:
    """Parse timestamp string using the project standard format."""
    if val is None:
        return None
    s = str(val).strip()
    if s == "":
        return None
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S")
