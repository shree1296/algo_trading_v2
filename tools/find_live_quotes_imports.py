from pathlib import Path

ROOT = Path("backend")

for pyfile in ROOT.rglob("*.py"):
    try:
        text = pyfile.read_text(encoding="utf-8", errors="ignore")

        if "LIVE_QUOTES" not in text:
            continue

        print("=" * 80)
        print(pyfile)

        for line in text.splitlines():
            if "LIVE_QUOTES" in line:
                print(line)
    except Exception:
        pass