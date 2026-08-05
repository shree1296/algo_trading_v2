import ast
from pathlib import Path
from collections import defaultdict

duplicates = defaultdict(list)

for file in Path("backend").rglob("*.py"):

    try:
        tree = ast.parse(file.read_text(encoding="utf-8"))

        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                duplicates[node.name].append(str(file))

    except Exception:
        pass

print("\nDUPLICATE CLASSES\n")

for cls, files in duplicates.items():
    if len(files) > 1:
        print(f"\n{cls}")
        for f in files:
            print(f"   {f}")