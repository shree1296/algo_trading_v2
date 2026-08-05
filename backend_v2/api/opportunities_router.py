"""Opportunities API — the 7 documented Opportunities page endpoints.

Contract (from OPPORTUNITIES_PAGE_REFERENCE.md):

    GET /api/v1/opportunities
    GET /api/v1/opportunities/summary
    GET /api/v1/opportunities/{id}
    GET /api/v1/opportunities/{id}/risk
    GET /api/v1/opportunities/{id}/technical
    GET /api/v1/opportunities/{id}/history
    GET /api/v1/opportunities/{id}/execution

Architecture:
  - The router is a THIN layer. It reads the OpportunitiesService read-model.
  - No calculations, no ranking, no EV, no scoring.
  - Ranking + EV are owned by OpportunityAllocator (Layer 19), invoked by
    OpportunitiesService.
  - All other displayed values are projected from runtime pipeline events.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException

from backend_v2.services.opportunities_service import opportunities_service
from backend_v2.api import opportunity_mapper

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/opportunities")
def list_opportunities() -> list[dict[str, Any]]:
    """Return the backend-ranked opportunity list.

    Ranking is owned by OpportunityAllocator (Layer 19). The frontend renders
    this order exactly — it never re-sorts or re-ranks.

    Contract: returns a BARE JSON array (Opportunity[]) matching the frontend
    ``getOpportunities(): Promise<Opportunity[]>`` type. No wrapper object.
    """
    try:
        rows = opportunities_service.get_opportunities()
        return opportunity_mapper.map_opportunity_list(rows)
    except Exception as exc:
        logger.exception("Error listing opportunities")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/opportunities/summary")
def opportunity_summary() -> dict[str, Any]:
    """Return the KPI bar summary (7 metrics).

    All inputs are backend-owned scalar values. This endpoint aggregates only.
    """
    try:
        summary = opportunities_service.get_summary()
        return opportunity_mapper.map_summary(summary)
    except Exception as exc:
        logger.exception("Error building opportunity summary")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/opportunities/{opportunity_id}")
def opportunity_detail(opportunity_id: str) -> dict[str, Any]:
    """Return the full detail projection for the drawer."""
    try:
        detail = opportunities_service.get_detail(opportunity_id)
    except Exception as exc:
        logger.exception("Error loading opportunity detail")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    return opportunity_mapper.map_detail(detail)


@router.get("/opportunities/{opportunity_id}/risk")
def opportunity_risk(opportunity_id: str) -> dict[str, Any]:
    """Return risk metrics (entry, SL, targets, Kelly, R/R)."""
    try:
        risk = opportunities_service.get_risk(opportunity_id)
    except Exception as exc:
        logger.exception("Error loading opportunity risk")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if risk is None:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    return risk


@router.get("/opportunities/{opportunity_id}/technical")
def opportunity_technical(opportunity_id: str) -> dict[str, Any]:
    """Return the technical snapshot (trend, VWAP, RSI, IV, PCR, MaxPain)."""
    try:
        technical = opportunities_service.get_technical(opportunity_id)
    except Exception as exc:
        logger.exception("Error loading opportunity technical")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if technical is None:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    return technical


@router.get("/opportunities/{opportunity_id}/history")
def opportunity_history(opportunity_id: str) -> dict[str, Any]:
    """Return historical performance (win rate, PF, Sharpe, trades)."""
    try:
        history = opportunities_service.get_history(opportunity_id)
    except Exception as exc:
        logger.exception("Error loading opportunity history")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if history is None:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    return history


@router.get("/opportunities/{opportunity_id}/execution")
def opportunity_execution(opportunity_id: str) -> dict[str, Any]:
    """Return execution readiness (broker, risk, margin, order type)."""
    try:
        execution = opportunities_service.get_execution(opportunity_id)
    except Exception as exc:
        logger.exception("Error loading opportunity execution")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    if execution is None:
        raise HTTPException(status_code=404, detail=f"Opportunity {opportunity_id} not found")
    return execution

