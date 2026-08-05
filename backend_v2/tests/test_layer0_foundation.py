"""Smoke tests for the migrated backend_v2 foundation."""

import pytest
from unittest.mock import MagicMock, patch

from backend_v2.core.application import create_app
from backend_v2.layer0.infrastructure_validator import InfrastructureValidator


def test_create_app_exposes_health_routes() -> None:
    app = create_app()
    paths = {route.path for route in app.routes}
    assert "/health" in paths
    assert "/" in paths


@pytest.mark.timeout(5)
def test_infrastructure_validator_returns_component_summary() -> None:
    """Test Layer 0 validator with mocked external resources to prevent hangs."""
    with patch("backend_v2.layer0.infrastructure_validator.StartupValidator") as mock_startup, \
         patch("backend_v2.layer0.infrastructure_validator.ConfigurationValidator") as mock_config, \
         patch("backend_v2.layer0.infrastructure_validator.BrokerValidator") as mock_broker, \
         patch("backend_v2.layer0.infrastructure_validator.DatabaseMonitor") as mock_db, \
         patch("backend_v2.layer0.infrastructure_validator.HealthManager") as mock_health:
        
        # Setup mock validators
        mock_startup.return_value.check.return_value = {"status": "READY", "service": "startup"}
        mock_config.return_value.check.return_value = {"status": "READY", "service": "configuration"}
        mock_broker.return_value.check.return_value = {"status": "READY", "service": "broker"}
        mock_db.return_value.check_health.return_value = {"status": "READY", "service": "database"}
        mock_health.return_value.update_component = MagicMock()
        
        validator = InfrastructureValidator()
        result = validator.check()
        
        assert "system_status" in result
        assert "components" in result
        assert {"startup", "configuration", "broker", "database"}.issubset(result["components"].keys())


def test_bootstrap_contracts_and_layer1_market_package_exist() -> None:
    from backend_v2.core import contracts
    from backend_v2 import layer1_market

    assert hasattr(contracts, "Tick")
    assert hasattr(contracts, "MarketState")
    assert hasattr(contracts, "Regime")
    assert hasattr(contracts, "OptionChain")
    assert hasattr(contracts, "FeatureVector")
    assert hasattr(contracts, "ScannerCandidate")
    assert hasattr(contracts, "Prediction")
    assert hasattr(contracts, "Signal")
    assert hasattr(contracts, "Execution")
    assert layer1_market.__name__ == "backend_v2.layer1_market"
