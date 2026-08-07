"""Unit tests for the Phase 2 engine context."""

from backend_v2.engines.engine_context import EngineContext


def test_cache_set_get():
    ctx = EngineContext()
    ctx.cache_set("k", "v")
    assert ctx.cache_get("k") == "v"


def test_cache_missing_returns_default():
    ctx = EngineContext()
    assert ctx.cache_get("missing") is None
    assert ctx.cache_get("missing", "fallback") == "fallback"


def test_cache_type_preserved():
    ctx = EngineContext()
    ctx.cache_set("num", 42)
    assert ctx.cache_get("num") == 42


def test_session_open_when_explicit_open_true():
    ctx = EngineContext(session={"open": True})
    assert ctx.is_session_open()


def test_session_closed_when_open_false():
    ctx = EngineContext(session={"open": False})
    assert not ctx.is_session_open()


def test_session_open_defaults_true():
    # The framework defaults to an open session when no override is given.
    ctx = EngineContext()
    assert ctx.is_session_open()


def test_config_passthrough():
    cfg = {"a": 1, "b": 2}
    ctx = EngineContext(config=cfg)
    assert ctx.config["a"] == 1
    assert ctx.config["b"] == 2


def test_market_state_set_get():
    ctx = EngineContext()
    ctx.set_market_state("regime", "TREND")
    assert ctx.get_market_state("regime") == "TREND"
    assert ctx.get_market_state("missing", "none") == "none"


def test_snapshot_keys():
    ctx = EngineContext()
    ctx.cache_set("k", "v")
    ctx.set_market_state("m", 1)
    snap = ctx.snapshot()
    assert "k" in snap["cache_keys"]
    assert "m" in snap["market_state_keys"]
    assert "timestamp" in snap
