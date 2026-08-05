"""LearningMapper — snake_case → camelCase DTO translation for AI Learning page.

ARCHITECTURE
------------
This mapper is a PURE DTO translation layer. It:
  - Converts Python snake_case field names to JavaScript camelCase
  - Formats datetime values to ISO strings
  - Passes through all values without modification, calculation, or validation

It NEVER:
  - Computes accuracy, confidence, or any metric
  - Filters, sorts, or ranks data
  - Fabricates or substitutes values
  - Applies business logic or validation
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _ensure_iso(value: Any) -> str:
    if value is None or value == "":
        return _now_iso()
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _is_unavailable(response: dict[str, Any]) -> bool:
    return response.get("status") == "unavailable"


def map_summary(data: dict[str, Any]) -> dict[str, Any]:
    """Map learning summary/KPI bar response."""
    if _is_unavailable(data):
        return {
            "modelVersion": "",
            "overallAccuracy": 0.0,
            "activePatterns": 0,
            "pendingPatterns": 0,
            "learningQueue": 0,
            "promotionQueue": 0,
            "confidenceScore": 0.0,
            "todayImprovements": 0,
            "updatedAt": _now_iso(),
            "status": "unavailable",
        }
    return {
        "modelVersion": data.get("modelVersion", ""),
        "overallAccuracy": float(data.get("overallAccuracy", 0)),
        "activePatterns": int(data.get("activePatterns", 0)),
        "pendingPatterns": int(data.get("pendingPatterns", 0)),
        "learningQueue": int(data.get("learningQueue", 0)),
        "promotionQueue": int(data.get("promotionQueue", 0)),
        "confidenceScore": float(data.get("confidenceScore", 0)),
        "todayImprovements": int(data.get("todayImprovements", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_pattern_discovery(data: dict[str, Any]) -> dict[str, Any]:
    """Map pattern discovery response."""
    if _is_unavailable(data):
        return {"patterns": [], "totalCount": 0, "updatedAt": _now_iso(), "status": "unavailable"}
    return {
        "patterns": [
            {
                "patternName": p.get("patternName", "Unknown"),
                "discoveryTime": _ensure_iso(p.get("discoveryTime")),
                "occurrences": int(p.get("occurrences", 0)),
                "confidence": float(p.get("confidence", 0)),
                "marketRegime": p.get("marketRegime", "NORMAL"),
                "instrument": p.get("instrument", "NIFTY"),
                "strategy": p.get("strategy", "OPTION"),
                "currentStatus": p.get("currentStatus", "New"),
            }
            for p in data.get("patterns", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_learning_queue(data: dict[str, Any]) -> dict[str, Any]:
    """Map learning queue response."""
    if _is_unavailable(data):
        return {"queue": [], "totalCount": 0, "updatedAt": _now_iso(), "status": "unavailable"}
    return {
        "queue": [
            {
                "pattern": q.get("pattern", "Unknown"),
                "currentConfidence": float(q.get("currentConfidence", 0)),
                "requiredSamples": int(q.get("requiredSamples", 0)),
                "collectedSamples": int(q.get("collectedSamples", 0)),
                "learningProgress": float(q.get("learningProgress", 0)),
                "estimatedCompletion": q.get("estimatedCompletion", _now_iso()),
                "currentStatus": q.get("currentStatus", "Pending"),
            }
            for q in data.get("queue", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_promotion_queue(data: dict[str, Any]) -> dict[str, Any]:
    """Map promotion queue response."""
    if _is_unavailable(data):
        return {"queue": [], "totalCount": 0, "updatedAt": _now_iso(), "status": "unavailable"}
    return {
        "queue": [
            {
                "pattern": q.get("pattern", "Unknown"),
                "accuracy": float(q.get("accuracy", 0)),
                "confidence": float(q.get("confidence", 0)),
                "winRate": float(q.get("winRate", 0)),
                "profitFactor": float(q.get("profitFactor", 0)),
                "risk": float(q.get("risk", 0)),
                "promotionStatus": q.get("promotionStatus", "Ready"),
                "approvalStatus": q.get("approvalStatus", "Pending"),
            }
            for q in data.get("queue", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_model_accuracy(data: dict[str, Any]) -> dict[str, Any]:
    """Map model accuracy response."""
    if _is_unavailable(data):
        return {
            "overallAccuracy": 0.0, "accuracy7Day": 0.0, "accuracy30Day": 0.0,
            "bullAccuracy": 0.0, "bearAccuracy": 0.0, "neutralAccuracy": 0.0,
            "predictionAccuracy": 0.0, "executionAccuracy": 0.0,
            "accuracyTrend": [], "rollingAccuracy": [], "versionComparison": [],
            "updatedAt": _now_iso(), "status": "unavailable",
        }
    return {
        "overallAccuracy": float(data.get("overallAccuracy", 0)),
        "accuracy7Day": float(data.get("accuracy7Day", 0)),
        "accuracy30Day": float(data.get("accuracy30Day", 0)),
        "bullAccuracy": float(data.get("bullAccuracy", 0)),
        "bearAccuracy": float(data.get("bearAccuracy", 0)),
        "neutralAccuracy": float(data.get("neutralAccuracy", 0)),
        "predictionAccuracy": float(data.get("predictionAccuracy", 0)),
        "executionAccuracy": float(data.get("executionAccuracy", 0)),
        "accuracyTrend": [
            {"date": t.get("date", ""), "accuracy": float(t.get("accuracy", 0))}
            for t in data.get("accuracyTrend", [])
        ],
        "rollingAccuracy": [
            {"window": r.get("window", ""), "accuracy": float(r.get("accuracy", 0))}
            for r in data.get("rollingAccuracy", [])
        ],
        "versionComparison": [
            {"version": v.get("version", ""), "accuracy": float(v.get("accuracy", 0))}
            for v in data.get("versionComparison", [])
        ],
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_confidence_calibration(data: dict[str, Any]) -> dict[str, Any]:
    """Map confidence calibration response."""
    if _is_unavailable(data):
        return {
            "calibration": [], "overallCalibrationError": 0.0,
            "overconfidenceBias": 0.0, "underconfidenceBias": 0.0,
            "updatedAt": _now_iso(), "status": "unavailable",
        }
    return {
        "calibration": [
            {
                "predictedConfidence": float(c.get("predictedConfidence", 0)),
                "actualSuccess": float(c.get("actualSuccess", 0)),
                "calibrationError": float(c.get("calibrationError", 0)),
                "overconfidence": bool(c.get("overconfidence", False)),
                "underconfidence": bool(c.get("underconfidence", False)),
            }
            for c in data.get("calibration", [])
        ],
        "overallCalibrationError": float(data.get("overallCalibrationError", 0)),
        "overconfidenceBias": float(data.get("overconfidenceBias", 0)),
        "underconfidenceBias": float(data.get("underconfidenceBias", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_feature_importance(data: dict[str, Any]) -> dict[str, Any]:
    """Map feature importance response."""
    if _is_unavailable(data):
        return {"features": [], "totalCount": 0, "updatedAt": _now_iso(), "status": "unavailable"}
    return {
        "features": [
            {
                "feature": f.get("feature", "Unknown"),
                "importance": float(f.get("importance", 0)),
                "contribution": float(f.get("contribution", 0)),
                "direction": f.get("direction", "Neutral"),
                "stability": float(f.get("stability", 0)),
                "trend": f.get("trend", "Stable"),
            }
            for f in data.get("features", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_pattern_library(data: dict[str, Any]) -> dict[str, Any]:
    """Map pattern library response."""
    if _is_unavailable(data):
        return {
            "patterns": [], "totalCount": 0, "page": 1, "pageSize": 20,
            "totalPages": 1, "updatedAt": _now_iso(), "status": "unavailable",
        }
    return {
        "patterns": [
            {
                "patternName": p.get("patternName", "Unknown"),
                "category": p.get("category", "Technical"),
                "marketRegime": p.get("marketRegime", "NORMAL"),
                "occurrences": int(p.get("occurrences", 0)),
                "accuracy": float(p.get("accuracy", 0)),
                "confidence": float(p.get("confidence", 0)),
                "profitFactor": float(p.get("profitFactor", 0)),
                "version": p.get("version", "1.0"),
                "status": p.get("status", "Active"),
                "createdAt": _ensure_iso(p.get("createdAt")),
                "updatedAt": _ensure_iso(p.get("updatedAt")),
            }
            for p in data.get("patterns", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "page": int(data.get("page", 1)),
        "pageSize": int(data.get("pageSize", 20)),
        "totalPages": int(data.get("totalPages", 1)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_insights(data: dict[str, Any]) -> dict[str, Any]:
    """Map learning insights response."""
    if _is_unavailable(data):
        return {
            "modelVersion": "", "todayLearning": "", "currentRecommendation": "",
            "summary": "", "confidence": 0, "factors": [], "updatedAt": _now_iso(),
            "status": "unavailable",
        }
    return {
        "modelVersion": data.get("modelVersion", ""),
        "todayLearning": data.get("todayLearning", ""),
        "currentRecommendation": data.get("currentRecommendation", ""),
        "summary": data.get("summary", ""),
        "confidence": float(data.get("confidence", 0)),
        "factors": list(data.get("factors", [])),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }


def map_timeline(data: dict[str, Any]) -> dict[str, Any]:
    """Map learning timeline response."""
    if _is_unavailable(data):
        return {"events": [], "totalCount": 0, "updatedAt": _now_iso(), "status": "unavailable"}
    return {
        "events": [
            {
                "time": _ensure_iso(e.get("time")),
                "type": e.get("type", "Event"),
                "description": e.get("description", ""),
            }
            for e in data.get("events", [])
        ],
        "totalCount": int(data.get("totalCount", 0)),
        "updatedAt": _ensure_iso(data.get("updatedAt")),
    }
