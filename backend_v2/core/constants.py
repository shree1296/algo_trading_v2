"""Shared constants for backend_v2."""

from enum import Enum
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
BACKEND_ROOT = PROJECT_ROOT / "archive" / "backend_legacy"
BACKEND_V2_ROOT = PROJECT_ROOT / "backend_v2"


class LayerStatus(str, Enum):
    """Normalized status values for infrastructure checks."""

    READY = "READY"
    DEGRADED = "DEGRADED"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"


SYSTEM_STATUS_HEALTHY = "HEALTHY"
SYSTEM_STATUS_DEGRADED = "DEGRADED"
SYSTEM_STATUS_FAIL = "FAIL"
STARTUP_ALLOWED_SYSTEM_STATUSES = {SYSTEM_STATUS_HEALTHY, SYSTEM_STATUS_DEGRADED}
