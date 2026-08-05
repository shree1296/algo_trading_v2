from __future__ import annotations

import threading

from backend_v2.api.bot_log_service import BotLogService


def test_bot_log_callback_accepts_worker_thread_without_event_loop() -> None:
    service = BotLogService()
    callback = service._make_callback("TEST_EVENT", "Test Stage", "test-layer")
    errors: list[BaseException] = []

    def _run_callback() -> None:
        try:
            callback({"symbol": "NIFTY", "message": "worker event"})
        except BaseException as exc:
            errors.append(exc)

    thread = threading.Thread(target=_run_callback, name="bot-log-test-worker")
    thread.start()
    thread.join(timeout=5)

    assert not thread.is_alive()
    assert errors == []

    [event] = service.get_recent_events()
    assert event["event"] == "TEST_EVENT"
    assert event["symbol"] == "NIFTY"
    assert event["stage"] == "Test Stage"
    assert event["layer"] == "test-layer"
