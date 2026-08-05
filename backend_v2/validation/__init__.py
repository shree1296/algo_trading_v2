"""Production Validation Harness for backend_v2.

This package provides read-only validation of the production runtime without
modifying any business logic, services, EventBus, or layer managers.

All validators observe the existing runtime state via:
  - EventBus subscriber introspection
  - ServiceRegistry / DependencyContainer inspection
  - API endpoint response validation
  - Ownership chain traceability

Usage:
    from backend_v2.validation.production_validator import ProductionValidator
    validator = ProductionValidator()
    reports = validator.run_all()
    validator.generate_reports("reports/")

Requirements:
    - No production logic is modified.
    - No services are modified.
    - No EventBus changes are made.
    - Observe only.
"""

from __future__ import annotations

from .runtime_validator import RuntimeValidator
from .event_validator import EventBusValidator
from .api_validator import ApiValidator
from .ownership_validator import OwnershipValidator
from .trace_validator import TraceValidator
from .production_validator import ProductionValidator

__all__ = [
    "RuntimeValidator",
    "EventBusValidator",
    "ApiValidator",
    "OwnershipValidator",
    "TraceValidator",
    "ProductionValidator",
]
