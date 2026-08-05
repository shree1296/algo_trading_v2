"""AI Reasoning router — thin HTTP adapter for Layer 16 ExplainabilityEngine.

This router exposes the current trading decision's reasoning via a
REST endpoint. It follows the enterprise architecture pattern:
  - Router is ONLY an HTTP adapter (no business logic).
  - All reasoning composition lives in ExplainabilityEngine.
  - The engine is resolved via DI from DependencyContainer.
  - CurrentDecisionService is the single source of truth for
    the live decision state.

Endpoint:
  GET /ai/reasoning
    → registered as /api/v1/ai/reasoning in application.py
    → returns ExplainabilityEngine.get_current_reasoning(decision)
    → returns 204 with empty body if no active decision exists
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Response

from backend_v2.core.current_decision_service import current_decision_service
from backend_v2.core.dependencies import get_explainability_engine

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/ai/reasoning")
def ai_reasoning(
    response: Response,
    explainability_engine=Depends(get_explainability_engine),
) -> dict[str, Any] | None:
    """Return the full reasoning for the current trading decision.

    Delegates all reasoning composition to ExplainabilityEngine.
    Returns 204 No Content when there is no active decision state.
    """
    try:
        decision = current_decision_service.get_current()
    except Exception:
        logger.exception("Failed to read current decision state")
        response.status_code = 500
        return {"error": "internal_error", "message": "Failed to read current decision state"}

    # No active decision — return empty response per API conventions
    if not decision or decision.get("state") in (
        "WAITING_FOR_MARKET",
        "MARKET_CLOSED",
    ):
        if decision and decision.get("state") == "WAITING_FOR_MARKET":
            # Market is closed — valid empty state
            response.status_code = 204
            return None
        # Genuinely no data available
        response.status_code = 204
        return None

    try:
        reasoning = explainability_engine.get_current_reasoning(decision)
    except Exception:
        logger.exception("ExplainabilityEngine.get_current_reasoning() failed")
        response.status_code = 500
        return {"error": "internal_error", "message": "Failed to generate reasoning"}

    return reasoning
