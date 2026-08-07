"""Fix indentation in test_execution_metadata_integrity.py tail block."""
from pathlib import Path

path = Path("backend_v2/tests/test_execution_metadata_integrity.py")
lines = path.read_text(encoding="utf-8").splitlines(keepends=True)

# Find the test function and re-indent the tail block correctly.
out = []
in_test = False
proper_block_started = False
for line in lines:
    stripped = line.strip()
    if stripped.startswith("def test_execution_metadata_survives_runtime_and_rest_api"):
        in_test = True
        out.append(line)
        continue
    if in_test:
        # If we hit the next top-level def, stop.
        if stripped.startswith("def ") and not stripped.startswith("def test_execution_metadata"):
            in_test = False
            out.append(line)
            continue
        # Re-indent all body lines to 4 spaces.
        out.append("    " + line.lstrip())
        continue
    out.append(line)

path.write_text("".join(out), encoding="utf-8")
print("Fixed indentation:", path)
