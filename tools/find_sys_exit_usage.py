from pathlib import Path

for file in Path(".").rglob("*.py"):

    try:

        content = file.read_text(
            encoding="utf-8"
        )

        if "sys.exit(" in content:

            print("\nFOUND:")
            print(file)

    except:
        pass