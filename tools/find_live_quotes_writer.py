from pathlib import Path

ROOT = Path("backend")

patterns = [
    "LIVE_QUOTES[",
    "LIVE_QUOTES [",
    "update_live_quote(",
    ".LIVE_QUOTES",
    "market_state.LIVE_QUOTES",
]

for pyfile in ROOT.rglob("*.py"):
    try:
        lines = pyfile.read_text(encoding="utf-8", errors="ignore").splitlines()

        for lineno, line in enumerate(lines, start=1):
            for p in patterns:
                if p in line:
                    print("=" * 80)
                    print(pyfile)
                    print(f"Line {lineno}")
                    print(line.strip())
    except Exception:
        pass