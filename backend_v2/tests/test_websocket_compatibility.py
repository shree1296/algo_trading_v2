import pytest
from fastapi.testclient import TestClient

from backend_v2.core.application import create_app
from backend_v2.core.event_bus import event_bus


@pytest.mark.parametrize(
    ("path", "event_type", "payload"),
    [
        ("/market-stream", "TICK_UPDATE_EVENT", {"symbol": "AAPL", "ltp": 101.0}),
        ("/sim-stream", "SIGNAL_GENERATED_EVENT", {"symbol": "MSFT", "signal": "BUY"}),
        ("/api/v1/ws/market", "TICK_UPDATE_EVENT", {"symbol": "TSLA", "ltp": 205.0}),
        ("/api/v1/ws/signals", "SIGNAL_GENERATED_EVENT", {"symbol": "NVDA", "signal": "SELL"}),
    ],
)
def test_legacy_websocket_endpoints_relay_backend_events(path, event_type, payload):
    app = create_app()

    with TestClient(app) as client:
        with client.websocket_connect(path) as websocket:
            first = websocket.receive_json()
            assert first["event_type"] == "connection_established"

            event_bus.publish_threadsafe(event_type, payload)

            message = websocket.receive_json()
            assert message["event_type"] == event_type
            assert message["payload"] == payload
            assert message["version"] == 1
            assert message["layer"] == "api"
