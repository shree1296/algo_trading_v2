from pathlib import Path

all_files = {}

for f in Path("backend/tests").rglob("*.py"):

    all_files[f.stem] = str(f)

for name, path in all_files.items():

    found = False

    for file in Path(".").rglob("*.py"):

        if str(file) == path:
            continue

        try:

            text = file.read_text(
                encoding="utf-8"
            )

            if name in text:
                found = True
                break

        except:
            pass

    if not found:

        print(
            f"UNUSED: {path}"
        )