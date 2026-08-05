from pathlib import Path

for file in Path(".").rglob("*.py"):

    try:

        text = file.read_text(
            encoding="utf-8"
        )

        if "LIVE_QUOTES" in text:

            print("\n")
            print(file)

    except:
        pass