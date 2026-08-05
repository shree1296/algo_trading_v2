"""Market Intelligence Mapper — snake_case runtime models → camelCase API responses.

ARCHITECTURE
------------
This mapper is the ONLY layer that converts between Python/runtime conventions
(snake_case) and frontend API contract conventions (camelCase).

It NEVER:
- Calculates business metrics
- Derives values
- Generates commentary
- Ranks or sorts data

It ONLY maps field names. Values pass through unchanged.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _snake_to_camel(name: str) -> str:
    """Convert snake_case to camelCase (e.g. advance_decline_ratio -> advanceDeclineRatio)."""
    parts = name.split("_")
    return parts[0] + "".join(p.capitalize() for p in parts[1:])


def map_dict(d: dict[str, Any]) -> dict[str, Any]:
    """Recursively map all keys in a dict from snake_case to camelCase."""
    result: dict[str, Any] = {}
    for k, v in d.items():
        camel_key = _snake_to_camel(k)
        if isinstance(v, dict):
            result[camel_key] = map_dict(v)
        elif isinstance(v, list):
            result[camel_key] = [
                map_dict(item) if isinstance(item, dict) else item
                for item in v
            ]
        else:
            result[camel_key] = v
    return result


def _map_array(snapshot: dict[str, Any], key: str) -> list[dict[str, Any]]:
    """Map a wrapper snapshot's inner list to a flat camelCase array."""
    items = snapshot.get(key, []) if isinstance(snapshot, dict) else []
    return map_dict({"items": items}).get("items", [])


def map_summary_response(summary: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/summary response to camelCase API contract."""
    return map_dict(summary)


def map_breadth_response(breadth: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/breadth response to camelCase API contract."""
    return map_dict(breadth)


def map_regime_response(regime: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/regime response to camelCase API contract."""
    return map_dict(regime)


def map_sector_rotation_response(sector_rotation: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/sector-rotation response to camelCase API contract.

    SectorRotationEngine produces a wrapper snapshot with a ``sectors`` list.
    The frontend expects a flat ARRAY of sector items (camelCase).
    """
    return _map_array(sector_rotation, "sectors")


def map_money_flow_response(money_flow: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/money-flow response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(money_flow)


def map_relative_strength_response(relative_strength: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/relative-strength response to camelCase API contract.

    The frontend expects a flat ARRAY of relative-strength items.
    """
    return _map_array(relative_strength, "items")


def map_industry_ranking_response(industry_ranking: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/industry-ranking response to camelCase API contract.

    The frontend expects a flat ARRAY of industry ranking items.
    """
    return _map_array(industry_ranking, "items")


def map_heatmap_response(heatmap: dict[str, Any]) -> list[dict[str, Any]]:
    """Map the /market/heatmap response to camelCase API contract.

    The frontend expects a flat ARRAY of heatmap cells. Each cell carries
    backend-supplied rendering values (color, weight, strength, intensity).
    """
    return _map_array(heatmap, "cells")


def map_leaders_response(leaders: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/leaders response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(leaders)


def map_commentary_response(commentary: dict[str, Any]) -> dict[str, Any]:
    """Map the /market/commentary response to camelCase API contract.

    The frontend expects an OBJECT contract.
    """
    return map_dict(commentary)
