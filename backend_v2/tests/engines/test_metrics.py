"""Unit tests for the Phase 2 metrics collector."""

from backend_v2.engines.metrics import Metrics


def test_technical_summary_defaults():
    m = Metrics()
    s = m.technical_summary()
    assert s["invocations"] == 0
    assert s["errors"] == 0
    assert s["error_rate_pct"] == 0.0
    assert s["latency_ms_avg"] == 0.0


def test_record_invocation_and_error():
    m = Metrics()
    m.record_invocation()
    m.record_invocation()
    m.record_error()
    s = m.technical_summary()
    assert s["invocations"] == 2
    assert s["errors"] == 1
    assert s["error_rate_pct"] == 50.0


def test_record_latency_avg():
    m = Metrics()
    m.record_latency(0.001)  # 1 ms
    m.record_latency(0.003)  # 3 ms
    s = m.technical_summary()
    assert s["latency_ms_avg"] == 2.0


def test_trading_summary_defaults():
    m = Metrics()
    s = m.trading_summary()
    assert s["total_trades"] == 0
    assert s["win_rate_pct"] == 0.0
    assert s["profit_factor"] == 0.0


def test_record_trade_result_wins_losses():
    m = Metrics()
    m.record_trade_result(100.0)
    m.record_trade_result(-50.0)
    s = m.trading_summary()
    assert s["wins"] == 1
    assert s["losses"] == 1
    assert s["total_trades"] == 2
    assert s["win_rate_pct"] == 50.0
    assert s["expectancy"] == 25.0


def test_profit_factor():
    m = Metrics()
    m.record_trade_result(200.0)
    m.record_trade_result(-50.0)
    s = m.trading_summary()
    assert s["profit_factor"] == 4.0


def test_record_prediction_accuracy():
    m = Metrics()
    m.record_prediction(True, 0.8)
    m.record_prediction(False, 0.6)
    s = m.trading_summary()
    assert s["prediction_accuracy_pct"] == 50.0
    assert s["signal_confidence_avg"] == 0.7


def test_record_opportunity_missed():
    m = Metrics()
    m.record_opportunity(False)
    m.record_opportunity(True)
    s = m.trading_summary()
    assert s["missed_opportunity_pct"] == 50.0


def test_summary_shape():
    m = Metrics()
    s = m.summary()
    assert "technical" in s
    assert "trading" in s
