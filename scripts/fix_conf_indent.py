"""Fix confidence_engine.py indentation after edit tool mangled it."""
import io

PATH = "backend_v2/layer6_probability/confidence_engine.py"

with io.open(PATH, encoding="utf-8") as f:
    s = f.read()

# The edit tool dedented the first line of the body. Repair it.
old = "feature_metadata = payload.get(\n            \"feature_metadata\","
new = "        feature_metadata = payload.get(\n            \"feature_metadata\","

assert old in s, "anchor not found"
s = s.replace(old, new, 1)

with io.open(PATH, "w", encoding="utf-8") as f:
    f.write(s)

print("FIXED confidence_engine.py indentation")
