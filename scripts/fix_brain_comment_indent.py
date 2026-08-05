"""Fix a dedented comment line in brain_score_engine.py.

The edit tool strips leading whitespace on the replacement first line, which
caused the comment '# ── 6. OI Intelligence...' to be written at column 0.
This script re-indents it to sit inside the compute() method body.
"""
import io

PATH = "backend_v2/layer6_probability/brain_score_engine.py"

with io.open(PATH, "r", encoding="utf-8") as fh:
    lines = fh.readlines()

out = []
for line in lines:
    if line.startswith("# ── 6. OI Intelligence (Layer 4 authoritative sub-score) ────"):
        out.append("        " + line)
    else:
        out.append(line)

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.writelines(out)

print("Fixed dedented comment line in brain_score_engine.py")
