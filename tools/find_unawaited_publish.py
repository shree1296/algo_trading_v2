from pathlib import Path
import re

pattern = re.compile(
    r'(?<!await\s)bus\.publish\('
)

for file in Path(".").rglob("*.py"):

    try:

        lines = file.read_text(
            encoding="utf-8"
        ).splitlines()

        for n, line in enumerate(lines, 1):

            if pattern.search(line):

                print(
                    f"{file}:{n}"
                )

                print(
                    f"    {line.strip()}"
                )

    except:
        pass