#!/usr/bin/env python3
"""Fix the indentation of process_chain which was left at column 0."""
from pathlib import Path

path = Path("backend_v2/layer4_features/feature_service.py")
text = path.read_text(encoding="utf-8")

# The broken method starts at column 0 (no indent) right after process_tick's except block.
broken = """def process_chain(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        vectors: list[dict[str, Any]] = []
        for chain in self._iter_chains(payload):
            underlying = chain.get("symbol") or chain.get("underlying") or "unknown"
            self.latest_chain_snapshots[underlying] = chain
            # \u2500\u2500 Seed state_store with the real chain snapshot so Layer 4
            #    reaches READY and the Layer 5 scanner stops skipping events.
            #    Uses only real market data (spot/oi/volume from the chain).
            self._seed_state_from_chain(chain)
            chain_version = self._version_from_chain(chain)
            regime_version = self._regime_version
            last = self._last_processed_pairs.get(underlying)
            if last != (regime_version, chain_version):
                generated = self.build_feature_vectors(chain)
                for vector in generated:
                    self._store_feature_vector(vector)
                    vectors.append(vector)
                self._last_processed_pairs[underlying] = (regime_version, chain_version)
        return vectors
"""

fixed = """    def process_chain(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        vectors: list[dict[str, Any]] = []
        for chain in self._iter_chains(payload):
            underlying = chain.get("symbol") or chain.get("underlying") or "unknown"
            self.latest_chain_snapshots[underlying] = chain
            # \u2500\u2500 Seed state_store with the real chain snapshot so Layer 4
            #    reaches READY and the Layer 5 scanner stops skipping events.
            #    Uses only real market data (spot/oi/volume from the chain).
            self._seed_state_from_chain(chain)
            chain_version = self._version_from_chain(chain)
            regime_version = self._regime_version
            last = self._last_processed_pairs.get(underlying)
            if last != (regime_version, chain_version):
                generated = self.build_feature_vectors(chain)
                for vector in generated:
                    self._store_feature_vector(vector)
                    vectors.append(vector)
                self._last_processed_pairs[underlying] = (regime_version, chain_version)
        return vectors
"""

if broken in text:
    text = text.replace(broken, fixed, 1)
    path.write_text(text, encoding="utf-8")
    print("FIXED: process_chain re-indented to 4 spaces")
else:
    print("NOT FOUND: process_chain broken block not located exactly")
    # Fallback: use line-by-line approach
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("def process_chain(self"):
            lines[i] = "    " + line
            print(f"Re-indented line {i+1}")
            break
    path.write_text("\n".join(lines), encoding="utf-8")
    print("Fallback applied")
