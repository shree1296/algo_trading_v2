import pytest
from fastapi.testclient import TestClient

from backend_v2.core.application import create_app


app = create_app()
client = TestClient(app)


ENDPOINTS = {
    "/api/v2/learning/summary": {"required_keys": ["modelVersion", "overallAccuracy", "activePatterns", "pendingPatterns", "learningQueue", "promotionQueue", "confidenceScore", "todayImprovements", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/pattern-discovery": {"required_keys": ["patterns", "totalCount", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/learning-queue": {"required_keys": ["queue", "totalCount", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/promotion-queue": {"required_keys": ["queue", "totalCount", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/model-accuracy": {"required_keys": ["overallAccuracy", "accuracy7Day", "accuracy30Day", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/confidence-calibration": {"required_keys": ["calibration", "overallCalibrationError", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/feature-importance": {"required_keys": ["features", "totalCount", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/pattern-library": {"required_keys": ["patterns", "totalCount", "page", "pageSize", "totalPages", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/insights": {"required_keys": ["modelVersion", "confidence", "factors", "updatedAt"], "allow_unavailable": True},
    "/api/v2/learning/timeline": {"required_keys": ["events", "totalCount", "updatedAt"], "allow_unavailable": True},
}


def _is_unavailable(resp_json: dict) -> bool:
    return isinstance(resp_json, dict) and resp_json.get("status") == "unavailable"


def _check_contract(resp_json: dict, required_keys: list[str], allow_unavailable: bool = True) -> None:
    if allow_unavailable and _is_unavailable(resp_json):
        # Accept canonical zero-fallback response
        return
    assert isinstance(resp_json, dict), "response must be a JSON object"
    missing = [k for k in required_keys if k not in resp_json]
    assert not missing, f"Missing keys: {missing}"


@pytest.mark.parametrize("path,meta", list(ENDPOINTS.items()))
def test_learning_endpoint_contract(path, meta):
    r = client.get(path, timeout=20)
    assert r.status_code == 200, f"{path} returned {r.status_code}"
    j = r.json()
    _check_contract(j, meta["required_keys"], meta.get("allow_unavailable", True))
