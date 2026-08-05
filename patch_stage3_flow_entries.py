"""Stage 3b fix: include *_entry flow keys in the chain_aggregate flow subdict."""
import io

path = "backend_v2/layer4_features/feature_engine.py"
with io.open(path, "r", encoding="utf-8") as f:
    src = f.read()

old = (
    '            flow = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "oi_buildup", "long_buildup", "short_buildup",\n'
    '                "long_unwinding", "short_covering", "flow_oi_total",\n'
    "            ))\n"
)
new = (
    '            flow = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "oi_buildup", "long_buildup", "short_buildup",\n'
    '                "long_unwinding", "short_covering", "flow_oi_total",\n'
    '                "oi_buildup_entry", "long_buildup_entry", "short_buildup_entry",\n'
    '                "long_unwinding_entry", "short_covering_entry",\n'
    "            ))\n"
)
assert src.count(old) == 1, "flow subdict anchor not found"
src = src.replace(old, new)

with io.open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(src)

compile(src, path, "exec")
print("[OK] feature_engine.py flow subdict now includes *_entry keys; syntax valid")
