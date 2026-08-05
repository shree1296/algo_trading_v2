"""
Enterprise Index Support Debugger
=================================

Scans the entire project and reports every location that is still
hard-coded for index support.

Checks:

✓ hardcoded index names
✓ hardcoded tokens
✓ option chain assumptions
✓ dashboard assumptions
✓ REST fallback
✓ snapshot support
✓ validators
✓ React frontend
✓ API routes
✓ subscription manager
✓ websocket code

"""

from pathlib import Path
import re

ROOT = Path.cwd()

REPORT = ROOT / "reports" / "index_support_debug_report.txt"
REPORT.parent.mkdir(parents=True, exist_ok=True)

INDEX_NAMES = [
    "NIFTY",
    "BANKNIFTY",
    "NIFTY BANK",
    "NIFTY 50",
    "FINNIFTY",
    "NIFTY FIN SERVICE",
    "MIDCPNIFTY",
    "NIFTY MID SELECT",
    "SENSEX",
    "BANKEX",
]

TOKENS = [
    "256265",
    "260105",
    "257545",
    "288009",
    "265",
    "274441",
]

PATTERNS = {

    "Hardcoded Index Name":
        INDEX_NAMES,

    "Hardcoded Token":
        TOKENS,

    "Hardcoded if symbol ==":
        [
            'symbol=="',
            "symbol ==",
            "if symbol",
        ],

    "LIVE_QUOTES":
        [
            "LIVE_QUOTES",
        ],

    "LAST_KNOWN_QUOTES":
        [
            "LAST_KNOWN_QUOTES",
        ],

    "INDEX_TOKENS":
        [
            "INDEX_TOKENS",
        ],

    "SYMBOL_TO_TOKEN":
        [
            "SYMBOL_TO_TOKEN",
        ],

    "update_live_quote":
        [
            "update_live_quote",
        ],

    "get_market_status":
        [
            "get_market_status",
        ],

    "get_available_expiries":
        [
            "get_available_expiries",
        ],

    "Snapshot":
        [
            "snapshot",
            "MarketSnapshot",
        ],

    "REST LTP":
        [
            'ltp(',
            '_call("ltp"',
            "_call('ltp'",
        ],

    "Dashboard":
        [
            "market_status_service",
            "market status",
            "marketStatus",
        ],

    "Subscription":
        [
            "subscribe(",
            "unsubscribe(",
            "set_mode(",
        ],

    "ATM":
        [
            "ATM",
            "atm",
            "spot",
        ],

    "Expiry":
        [
            "expiry",
            "expiries",
        ],

    "Validator":
        [
            "validator",
            "tests",
        ],

}

EXTENSIONS = {
    ".py",
    ".tsx",
    ".ts",
    ".jsx",
    ".js",
    ".json",
    ".yaml",
    ".yml",
}

SKIP = {
    "__pycache__",
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
}


def should_skip(path):

    return any(part in SKIP for part in path.parts)


matches = []

for file in ROOT.rglob("*"):

    if not file.is_file():
        continue

    if file.suffix.lower() not in EXTENSIONS:
        continue

    if should_skip(file):
        continue

    try:
        text = file.read_text(
            encoding="utf-8",
            errors="ignore",
        )

    except Exception:
        continue

    lines = text.splitlines()

    for lineno, line in enumerate(lines, start=1):

        for category, words in PATTERNS.items():

            for word in words:

                if word in line:

                    matches.append(
                        (
                            category,
                            file.relative_to(ROOT),
                            lineno,
                            line.strip(),
                        )
                    )

matches.sort(key=lambda x: (str(x[1]), x[2]))

with REPORT.open(
    "w",
    encoding="utf-8",
) as f:

    f.write("=" * 120 + "\n")
    f.write("INDEX SUPPORT DEBUG REPORT\n")
    f.write("=" * 120 + "\n\n")

    current = None

    for category, file, line, code in matches:

        if category != current:
            current = category
            f.write("\n")
            f.write("=" * 120 + "\n")
            f.write(category + "\n")
            f.write("=" * 120 + "\n\n")

        f.write(
            f"{file}:{line}\n"
        )

        f.write(
            code + "\n\n"
        )

print("=" * 80)
print("SCAN COMPLETE")
print("=" * 80)
print(f"Project : {ROOT}")
print(f"Report  : {REPORT}")
print(f"Matches : {len(matches)}")
print("=" * 80)

summary = {}

for category, *_ in matches:
    summary[category] = summary.get(category, 0) + 1

print()

print("SUMMARY")

print("-" * 80)

for k in sorted(summary):
    print(f"{k:30} {summary[k]:5}")

print("-" * 80)