import json
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend_v2.api.debug_router import router
from backend_v2.core.performance_timer import run_pipeline_benchmark


def test_pipeline_trace_debug_route_returns_layer_benchmark() -> None:
    app = FastAPI()
    app.include_router(router)

    with TestClient(app) as client:
        response = client.get("/debug/pipeline-trace")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["symbol"] == "NIFTY"
    assert isinstance(payload["layers"], list) and payload["layers"]
    assert any(layer["name"] == "Layer5" for layer in payload["layers"])
    assert payload["candidate_count"] >= 1
    assert payload["pipeline_total_ms"] >= 0.0


def test_pipeline_benchmark_enforces_latency_budgets_and_writes_artifact() -> None:
    with TemporaryDirectory() as tmp_dir:
        report = run_pipeline_benchmark(iterations=3, artifact_dir=Path(tmp_dir))

        assert report["status"] == "ok"
        assert report["summary"]["layer5_avg"] <= 20.0
        assert report["summary"]["layer6_avg"] <= 10.0
        assert report["summary"]["layer7_avg"] <= 5.0
        assert report["summary"]["layer8_avg"] <= 5.0
        assert report["summary"]["layer9_avg"] <= 10.0
        assert report["summary"]["pipeline_avg"] <= 50.0

        artifact_path = Path(report["artifact_path"])
        assert artifact_path.exists()
        with artifact_path.open("r", encoding="utf-8") as handle:
            artifact = json.load(handle)
        assert artifact["status"] == "ok"
        assert artifact["summary"]["pipeline_p95"] >= 0.0
