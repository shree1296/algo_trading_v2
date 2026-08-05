import os

ROOT = "backend_v2"

for dp, _, files in os.walk(ROOT):
    for f in files:
        if f.endswith(".py"):
            path = os.path.join(dp, f)
            try:
                with open(path, encoding="utf-8") as fp:
                    for i, line in enumerate(fp, 1):
                        if "create_prediction(" in line:
                            print(f"{path}:{i}: {line.strip()}")
            except Exception:
                pass