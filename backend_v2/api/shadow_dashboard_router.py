from __future__ import annotations

from fastapi import APIRouter

from backend_v2.services.shadow_dashboard_service import shadow_dashboard_service

router = APIRouter()


@router.get("/shadow/dashboard")
def shadow_dashboard() -> dict:
    """Shadow prediction dashboard — aggregated by ShadowDashboardService.

    The router does NOT calculate accuracy, leaderboards, or state counts.
    All aggregation logic lives in ShadowDashboardService.get_dashboard().
    """
    return shadow_dashboard_service.get_dashboard()
