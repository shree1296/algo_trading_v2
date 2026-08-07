"""Remove leaked '</content>' literal lines from engine module files."""
import pathlib

targets = list(pathlib.Path("backend_v2/engines").rglob("*.py"))
fixed = []
for p in targets:
    data = p.read_text(encoding="utf-8")
    lines = data.splitlines()
    # Remove trailing lines that are exactly '</content>'
    while lines and lines[-1].strip() == "</content>":
        lines.pop()
    new_data = "\n".join(lines)
    if new_data != data:
        # Ensure file ends with newline
        p.write_text(new_data.rstrip("\n") + "\n", encoding="utf-8")
        fixed.append(str(p))
print("FIXED:", fixed if fixed else "none")
