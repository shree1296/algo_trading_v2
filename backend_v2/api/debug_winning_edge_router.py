"""
Debug Winning Edge

Temporary endpoint.

Removes guesswork by showing every stage used by the
Winning Edge widget.
"""

from fastapi import APIRouter

from backend_v2.core.current_decision_service import current_decision_service

router = APIRouter()


@router.get("/debug/winning-edge")
def debug_winning_edge():

    decision = current_decision_service.get_current()

    return {

        "current_decision": decision,

        "summary": {

            "status": decision.get("status"),

            "state": decision.get("state"),

            "action": decision.get("action"),

            "probability": decision.get("probability"),

            "confidence": decision.get("confidence"),

            "institutionalReasons":
                len(decision.get("institutionalReasons", [])),

            "marketStatus":
                decision.get("marketStatus"),

            "signalTimestamp":
                decision.get("signalTimestamp"),

            "decisionAgeMs":
                decision.get("decisionAgeMs"),

            "lastUpdated":
                decision.get("lastUpdated")

        }

    }