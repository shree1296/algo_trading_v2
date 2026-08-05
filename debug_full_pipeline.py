"""End-to-end test: real chain -> feature_service -> scanner_manager -> candidates."""
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend_v2.layer4_features.feature_service import FeatureEngineeringService
from backend_v2.layer4_features.market_state_store import state_store
from backend_v2.layer5_scanners.scanner_manager import ScannerManager


def seed_history():
    n = 60
    closes = [25000.0 + i for i in range(n)]
    highs = [v + 10 for v in closes]
    lows = [v - 10 for v in closes]
    volumes = [1000.0 + i for i in range(n)]
    ois = [500000.0 + i for i in range(n)]
    max_pain = [25000.0 + i for i in range(n)]
    state_store.seed_history(
        close=closes, high=highs, low=lows,
        volume=volumes, oi=ois, max_pain=max_pain,
    )


class FakeBus:
    def __init__(self):
        self.published = []

    def subscribe(self, *args, **kwargs):
        pass

    def publish_threadsafe(self, event, payload):
        self.published.append((event, payload))

    def publish_sync(self, event, payload):
        self.published.append((event, payload))


def main():
    files = sorted(glob.glob("data/option_chain_snapshot*.tmp"), key=lambda p: Path(p).stat().st_mtime, reverse=True)
    path = files[0]
    print(f"Loading: {path}")
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    symbols = data.get("symbols", {})
    seed_history()
    svc = FeatureEngineeringService()
    print("Feature state:", state_store.get_feature_state().value)

    bus = FakeBus()
    sm = ScannerManager(bus=bus)
    sm.initialize()
    sm.start()

    total_fv_published = 0
    total_candidates = 0
    for sym, sym_data in symbols.items():
        if not isinstance(sym_data, dict):
            continue
        vectors = svc.process_chain(sym_data)
        total_fv_published += len(vectors)
        for v in vectors:
            sm.handle_feature_vector(v)

    # Count candidate events
    candidate_events = [p for p in bus.published if p[0] == "SCANNER_CANDIDATE_EVENT"]
    non_shadow = [p for p in candidate_events if not p[1].get("shadow")]
    total_candidates = len(non_shadow)

    print(f"\n=== Feature vectors generated: {total_fv_published} ===")
    print(f"=== SCANNER_CANDIDATE_EVENT published: {len(candidate_events)} ===")
    print(f"=== Non-shadow candidates: {total_candidates} ===")
    # Show scanner runtime
    print("Scanner runtime:", sm.get_runtime())
    # Show a sample candidate
    if non_shadow:
        print("Sample candidate keys:", list(non_shadow[0][1].keys()))
        print("Sample candidate symbol:", non_shadow[0][1].get("symbol"))
        print("Sample candidate score:", non_shadow[0][1].get("score"))
        print("Sample candidate rank:", non_shadow[0][1].get("rank"))
    else:
        print("NO non-shadow candidates produced!")
        print("Scanner candidates dict:", len(sm.get_candidates()))
        # Show rejection info
        diag = sm.get_debug_diagnostics()
        print("Diagnostic rejections:", diag.get("scanner_rejections", [])[:5])


if __name__ == "__main__":
    main()
