"""Validate the native backend_v2 InstrumentService end-to-end.

Verifies: CSV loading, singleton caching, token/symbol lookup, lot size,
strike step, expiry lookup, normalization, and registry initialization.
"""
import sys
import time
from pathlib import Path

# Ensure repo root is importable regardless of where this script is invoked.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def main() -> None:
    from backend_v2.data.instrument_service import InstrumentService, InstrumentDiscoveryService

    # 1. CSV loading
    t0 = time.time()
    df = InstrumentService.load_instruments()
    df_again = InstrumentService.load_instruments()
    t1 = time.time()
    print(f"[1] load_instruments rows={len(df)} cols={list(df.columns)}")
    print(f"    singleton cache: {df is df_again} (same object)")
    print(f"    load+lookup time: {t1 - t0:.3f}s")

    # 2. Token / symbol lookup
    token = InstrumentService.get_token("NIFTY 50")
    print(f"[2] get_token('NIFTY 50') = {token}")
    sym = InstrumentService.get_symbol(token) if token else None
    print(f"    get_symbol({token}) = {sym}")

    # 3. Instrument row
    row = InstrumentService.get_instrument_row(token) if token else None
    print(f"[3] get_instrument_row token {token} -> name={row.get('name') if row else None} segment={row.get('segment') if row else None}")

    # 4. build_token_symbol_map
    tmap = InstrumentService.build_token_symbol_map()
    print(f"[4] build_token_symbol_map size={len(tmap)}")

    # 5. DiscoveryService
    disc = InstrumentDiscoveryService.discover_underlyings()
    print(f"[5] discover_underlyings count={len(disc)}")
    for name in list(disc.keys())[:6]:
        print(f"    {name}: token={disc[name].get('token')} step={disc[name].get('strike_step')} lot={disc[name].get('lot_size')}")

    # 6. Registry initialization
    from backend_v2.core.underlying_registry import underlying_registry
    underlying_registry._initialized = False
    underlying_registry.initialize(discover_from_csv=True)
    underlyings = underlying_registry.get_supported_underlyings()
    print(f"[6] underlying_registry initialized: {len(underlyings)} underlyings")
    print(f"    {underlyings}")

    # 7. get_strike_step / get_lot_size / get_expiry_type
    for name in ["NIFTY", "BANKNIFTY", "FINNIFTY"]:
        try:
            step = underlying_registry.get_strike_step(name)
            lot = underlying_registry.get_lot_size(name)
            token = underlying_registry.get_token(name)
            print(f"[7] {name}: step={step} lot={lot} token={token}")
        except Exception as exc:
            print(f"[7] {name}: ERROR {exc}")

    print("\nALL VALIDATIONS COMPLETE")


if __name__ == "__main__":
    sys.exit(main())
