from unittest.mock import patch

from fastapi.testclient import TestClient

from archive.backend_legacy.main import app


def test_swagger_docs_are_available_even_when_startup_initialization_fails():
    with patch("backend.layer0_guard.run_layer0_checks", side_effect=RuntimeError("startup failed")):
        with TestClient(app) as client:
            response = client.get("/docs")

    assert response.status_code == 200
    assert "swagger-ui" in response.text
