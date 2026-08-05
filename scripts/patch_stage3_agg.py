"""Patch feature_service.py to expose chain_aggregate in the emitted vector."""
import io

PATH = "backend_v2/layer4_features/feature_service.py"

with io.open(PATH, encoding="utf-8") as f:
    s = f.read()

old = (
    '            "features": feature_vector,\n'
    '            "normalized_features": normalized,'
)
new = (
    '            "features": feature_vector,\n'
    '            "chain_aggregate": (chain_aggregate or {}).get("chain_aggregate", chain_aggregate) '
    'if isinstance(chain_aggregate, dict) else {},\n'
    '            "normalized_features": normalized,'
)

assert old in s, "anchor not found"
s = s.replace(old, new, 1)

with io.open(PATH, "w", encoding="utf-8") as f:
    f.write(s)

print("PATCHED chain_aggregate exposure")
