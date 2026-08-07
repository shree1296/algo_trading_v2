"""Check syntax of all engine module files and report issues."""
import ast
import pathlib

root = pathlib.Path("backend_v2/engines")
ok = True
for p in sorted(root.rglob("*.py")):
    data = p.read_text(encoding="utf-8")
    try:
        ast.parse(data, filename=str(p))
        print(f"OK   {p}")
    except SyntaxError as exc:
        ok = False
        print(f"FAIL {p}: line {exc.lineno}: {exc.msg}")
        # Show the offending line(s)
        lines = data.splitlines()
        for i in range(max(0, exc.lineno - 2), min(len(lines), exc.lineno + 1)):
            print(f"      {i+1}: {lines[i]!r}")
print("RESULT:", "PASS" if ok else "FAIL")
