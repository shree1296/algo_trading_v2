"""Fix the _chain_aggregate_metadata method indentation in feature_service.py.

The method was accidentally placed at module level instead of inside the
FeatureEngineeringService class. This script re-indents it to be a proper
class method (4-space indent) before _version_from_chain.
"""
import re
from pathlib import Path

path = Path("backend_v2/layer4_features/feature_service.py")
src = path.read_text(encoding="utf-8")

# Find the module-level (unindented) _chain_aggregate_metadata def
marker = "\ndef _chain_aggregate_metadata(\n"
if marker not in src:
    print("Marker for module-level _chain_aggregate_metadata not found")
    raise SystemExit(1)

start = src.index(marker)
# The method body extends until "    def _version_from_chain" (the next method)
end_marker = "\n    def _version_from_chain("
end = src.index(end_marker, start)

module_block = src[start:end]  # includes leading newline
# Unindented block: remove leading newline, then indent every line by 4 spaces
block_lines = module_block.split("\n")
# block_lines[0] is "" (the leading newline before def)
# block_lines[1] is "def _chain_aggregate_metadata("
reindented = ""
for line in block_lines:
    if line == "":
        reindented += "\n"
    else:
        reindented += "    " + line + "\n"

# Remove possible trailing extra newline so we don't double up
reindented = reindented.rstrip("\n") + "\n"

new_src = src[:start] + reindented + src[end:]
path.write_text(new_src, encoding="utf-8")
print("Fixed indentation of _chain_aggregate_metadata")
