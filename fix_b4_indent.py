"""Fix the corrupted indentation in test_phase2c_b4_learning_dataset_runtime.py.

The edit_file tool strips leading whitespace on replacement lines; this script
rewrites the specific corrupted token back to proper indentation.
"""
from pathlib import Path

path = Path("backend_v2/tests/test_phase2c_b4_learning_dataset_runtime.py")
text = path.read_text(encoding="utf-8")

# The corrupted line is literally at column 0.
bad = '"order_id": "order-1",\n'
good = '        "order_id": "order-1",\n'
assert bad in text, "corrupted line not found"
text = text.replace(bad, good)

path.write_text(text, encoding="utf-8")
print("fixed order_id indentation")
