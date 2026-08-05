# tools/root_cause_unawaited_publish.py

from pathlib import Path
import re

print("\n=== UNAWAITED PUBLISH ===\n")

for file in Path("backend").rglob("*.py"):

    text = file.read_text(
        encoding="utf-8",
        errors="ignore"
    )

    lines = text.splitlines()

    for i, line in enumerate(lines):

        if re.search(r"\.publish\(", line):

            if "await" not in line:

                print(
                    f"{file}:{i+1}"
                )

                print(
                    f"    {line.strip()}"
                )

                print()