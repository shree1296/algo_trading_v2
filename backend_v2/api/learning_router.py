"""AI Learning Router — thin REST delegate for the AI Learning page.

ARCHITECTURE
------------
  UI Component
    -> Frontend Hook
      -> REST/WebSocket API
        -> Router (thin delegate — THIS FILE)
          -> LearningService (projection read-model)
            -> EventBus events published by authoritative layer runtimes
              -> Original learning layers (10, 11, 12, 13, 14, 16, 22)

Every endpoint:
  - Resolves the LearningService singleton via the dependency container
  - Delegates projection to the service
  - Maps DTOs via learning_mapper
  - Performs NO calculations, NO aggregation, NO filtering, NO sorting
  - Contains NO fallback data, NO sample responses, NO fabricated metrics

ZERO FALLBACK POLICY
--------------------
If an authoritative runtime has not yet produced data, the service returns
an unavailable marker. The router propagates it transparently — it never
substitutes placeholder or sample values.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter

from backend_v2.api import learning_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_learning_service() -> Any | None:
    """Resolve the LearningService singleton via DI (never per-request)."""
    try:
        from backend_v2.core.dependencies import get_dependency_container
        container = get_dependency_container()
        if container is None:
            return None
        service = container.get("learning_service")
        if service is None:
            return None
        return service
    except Exception:
        return None


# ─── GET /learning/summary ──────────────────────────────────────


@router.get("/learning/summary")
async def get_learning_summary() -> dict[str, Any]:
    """Learning KPI strip — instant AI health overview."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_summary({"status": "unavailable"})
    data = svc.get_summary()
    return learning_mapper.map_summary(data)


# ─── GET /learning/pattern-discovery ────────────────────────────


@router.get("/learning/pattern-discovery")
async def get_pattern_discovery() -> dict[str, Any]:
    """Newly discovered trading patterns."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_pattern_discovery({"status": "unavailable"})
    data = svc.get_pattern_discovery()
    return learning_mapper.map_pattern_discovery(data)


# ─── GET /learning/learning-queue ────────────────────────────────


@router.get("/learning/learning-queue")
async def get_learning_queue() -> dict[str, Any]:
    """Patterns waiting for additional validation."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_learning_queue({"status": "unavailable"})
    data = svc.get_learning_queue()
    return learning_mapper.map_learning_queue(data)


# ─── GET /learning/promotion-queue ──────────────────────────────


@router.get("/learning/promotion-queue")
async def get_promotion_queue() -> dict[str, Any]:
    """Patterns ready for production."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_promotion_queue({"status": "unavailable"})
    data = svc.get_promotion_queue()
    return learning_mapper.map_promotion_queue(data)


# ─── GET /learning/model-accuracy ───────────────────────────────


@router.get("/learning/model-accuracy")
async def get_model_accuracy() -> dict[str, Any]:
    """Track AI quality metrics."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_model_accuracy({"status": "unavailable"})
    data = svc.get_model_accuracy()
    return learning_mapper.map_model_accuracy(data)


# ─── GET /learning/confidence-calibration ────────────────────────


@router.get("/learning/confidence-calibration")
async def get_confidence_calibration() -> dict[str, Any]:
    """Confidence calibration — determine whether confidence matches reality."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_confidence_calibration({"status": "unavailable"})
    data = svc.get_confidence_calibration()
    return learning_mapper.map_confidence_calibration(data)


# ─── GET /learning/feature-importance ────────────────────────────


@router.get("/learning/feature-importance")
async def get_feature_importance() -> dict[str, Any]:
    """Feature importance — what the AI values most."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_feature_importance({"status": "unavailable"})
    data = svc.get_feature_importance()
    return learning_mapper.map_feature_importance(data)


# ─── GET /learning/pattern-library ──────────────────────────────


@router.get("/learning/pattern-library")
async def get_pattern_library(
    page: int = 1,
    pageSize: int = 20,
) -> dict[str, Any]:
    """Browse all learned patterns with pagination."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_pattern_library({"status": "unavailable"})
    data = svc.get_pattern_library(page=page, page_size=pageSize)
    return learning_mapper.map_pattern_library(data)


# ─── GET /learning/insights ─────────────────────────────────────


@router.get("/learning/insights")
async def get_learning_insights() -> dict[str, Any]:
    """Human-readable AI summary assembled from authoritative runtime state."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_insights({"status": "unavailable"})
    data = svc.get_insights()
    return learning_mapper.map_insights(data)


# ─── GET /learning/timeline ─────────────────────────────────────


@router.get("/learning/timeline")
async def get_learning_timeline() -> dict[str, Any]:
    """AI evolution timeline — model releases, pattern promotions."""
    svc = _get_learning_service()
    if svc is None:
        return learning_mapper.map_timeline({"status": "unavailable"})
    data = svc.get_timeline()
    return learning_mapper.map_timeline(data)
