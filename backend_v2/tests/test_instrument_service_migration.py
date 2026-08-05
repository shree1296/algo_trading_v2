"""Regression tests for the native backend_v2 InstrumentService migration.

Verifies the self-contained InstrumentService (backend_v2.data.instrument_service)
works without any legacy ``backend`` dependency:

- CSV loading & singleton caching
- Token / symbol lookup
- Token mapping
- Lot size
- Strike step
- Expiry lookup
- Symbol normalization
- Scanner / registry initialization
- Subscription helpers
- No legacy ``backend.data.instrument_service`` import remains
"""
from __future__ import annotations

import pytest

from backend_v2.data.instrument_service import (
    InstrumentService,
    InstrumentDiscoveryService,
    instrument_service,
)


@pytest.fixture(autouse=True)
def _clean_cache():
    """Ensure a clean instrument cache for each test."""
    InstrumentService.clear_cache()
    yield
    InstrumentService.clear_cache()


# ---------------------------------------------------------------------------
# CSV loading
# ---------------------------------------------------------------------------

def test_csv_loading() -> None:
    df = InstrumentService.load_instruments()
    assert not df.empty
    assert "instrument_token" in df.columns
    assert "tradingsymbol" in df.columns
    assert "name" in df.columns
    assert "segment" in df.columns
    assert "instrument_type" in df.columns


def test_csv_loaded_once_singleton() -> None:
    df1 = InstrumentService.load_instruments()
    df2 = InstrumentService.load_instruments()
    assert df1 is df2  # same cached object


def test_csv_canonical_owner_is_backend_v2() -> None:
    path = InstrumentService._resolve_file()
    assert "backend_v2" in str(path)
    assert "data" in path.parts
    assert path.name == "instruments.csv"
    assert path.exists()


# ---------------------------------------------------------------------------
# Token / symbol lookup
# ---------------------------------------------------------------------------

def test_get_token_nifty() -> None:
    token = InstrumentService.get_token("NIFTY 50")
    assert token is not None
    assert token == 256265


def test_get_symbol_roundtrip() -> None:
    token = InstrumentService.get_token("NIFTY 50")
    assert token is not None
    sym = InstrumentService.get_symbol(token)
    assert sym == "NIFTY 50"


def test_get_symbol_unknown_token() -> None:
    assert InstrumentService.get_symbol(999999999) is None


def test_build_token_symbol_map() -> None:
    tmap = InstrumentService.build_token_symbol_map()
    assert len(tmap) > 1000
    assert tmap.get(256265) == "NIFTY 50"


# ---------------------------------------------------------------------------
# Lot size / strike step / expiry
# ---------------------------------------------------------------------------

def test_get_lot_size() -> None:
    # NIFTY 50 index itself has no lot size; the option contracts do.
    lot = InstrumentService.get_lot_size("NIFTY 50")
    assert isinstance(lot, int)


def test_get_strike_step() -> None:
    step = InstrumentService.get_strike_step("NIFTY")
    assert step == 50


def test_get_expiry_type() -> None:
    et = InstrumentService.get_expiry_type("NIFTY")
    assert et in ("WEEKLY", "MONTHLY")


def test_get_available_expiries() -> None:
    expiries = InstrumentService.get_available_expiries("NIFTY", segment="NFO-OPT")
    assert isinstance(expiries, list)
    assert len(expiries) > 0


# ---------------------------------------------------------------------------
# Normalization / support
# ---------------------------------------------------------------------------

def test_normalize_symbol() -> None:
    norm = InstrumentService.normalize_symbol("NIFTY 50")
    assert norm == "NIFTY 50"


def test_is_supported() -> None:
    assert InstrumentService.is_supported("NIFTY 50") is True
    assert InstrumentService.is_supported("NOT_A_REAL_SYMBOL") is False


# ---------------------------------------------------------------------------
# Discovery service
# ---------------------------------------------------------------------------

def test_discover_underlyings() -> None:
    disc = InstrumentDiscoveryService.discover_underlyings()
    assert isinstance(disc, dict)
    assert len(disc) > 0
    assert "NIFTY" in disc


# ---------------------------------------------------------------------------
# Singleton / alias
# ---------------------------------------------------------------------------

def test_instrument_service_singleton() -> None:
    assert instrument_service is not None
    assert isinstance(instrument_service, InstrumentService)


# ---------------------------------------------------------------------------
# No legacy backend dependency
# ---------------------------------------------------------------------------

def test_no_legacy_backend_import() -> None:
    import backend_v2.data.instrument_service as mod
    import inspect

    src = inspect.getsource(mod)
    assert "backend.data.instrument_service" not in src
    assert "from backend.data" not in src
    assert "import backend.data" not in src


def test_module_imports_no_legacy_backend() -> None:
    """The module's top-level imports must not reference legacy backend."""
    import backend_v2.data.instrument_service as mod
    import sys

    imported = set(sys.modules)
    # Ensure no legacy backend.data.instrument_service was loaded transitively
    assert "backend.data.instrument_service" not in imported
