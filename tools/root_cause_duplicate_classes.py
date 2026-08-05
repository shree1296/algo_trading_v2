# tools/root_cause_duplicate_classes.py

from pathlib import Path
import ast
from collections import defaultdict

classes = defaultdict(list)

for file in Path("backend").rglob("*.py"):

    try:

        tree = ast.parse(
            file.read_text(
                encoding="utf-8",
                errors="ignore"
            )
        )

        for node in ast.walk(tree):

            if isinstance(node, ast.ClassDef):

                classes[node.name].append(
                    str(file)
                )

    except:
        pass

for cls, files in classes.items():

    if len(files) > 1:

        print(f"\nDUPLICATE CLASS: {cls}")

        for f in files:
            print(f"    {f}")