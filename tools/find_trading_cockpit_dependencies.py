from pathlib import Path

PROJECT_ROOT = Path(".").resolve()

OUTPUT_FILE = PROJECT_ROOT / "TRADING_COCKPIT_DEPENDENCY_REPORT.txt"

KEYWORDS = [
    "TradingCockpit",
    "trading_cockpit",
    "trading-cockpit",
    "Cockpit",
    "cockpit",
    "current-decision",
    "current_decision",
    "CurrentDecision",
    "scanner/current-decision",
    "/current-decision",
    "dashboard/header",
    "dashboard/market",
    "dashboard/analytics",
    "BotLog",
    "bot-log",
    "ai/reasoning",
    "Explainability",
    "ExplainabilityEngine",
    "CurrentDecisionService",
    "current_decision_service",
]

IGNORE_DIRS = {
    ".git",
    ".idea",
    "__pycache__",
    ".pytest_cache",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    ".next",
    "coverage",
}

results = []


def should_skip(path: Path):
    return any(part in IGNORE_DIRS for part in path.parts)


for file in PROJECT_ROOT.rglob("*"):

    if should_skip(file):
        continue

    if not file.is_file():
        continue

    if file.suffix.lower() not in {
        ".py",
        ".tsx",
        ".ts",
        ".jsx",
        ".js",
        ".json",
        ".css",
        ".scss",
        ".html",
    }:
        continue

    try:
        text = file.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        continue

    lines = text.splitlines()

    for lineno, line in enumerate(lines, start=1):

        for kw in KEYWORDS:

            if kw.lower() in line.lower():

                results.append(
                    (
                        str(file.relative_to(PROJECT_ROOT)),
                        lineno,
                        kw,
                        line.strip(),
                    )
                )

#########################################################
# WRITE REPORT
#########################################################

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:

    f.write("=" * 120 + "\n")
    f.write("TRADING COCKPIT DEPENDENCY REPORT\n")
    f.write("=" * 120 + "\n\n")

    current = None

    for filename, lineno, kw, line in sorted(results):

        if filename != current:
            current = filename
            f.write("\n")
            f.write(filename + "\n")
            f.write("-" * len(filename) + "\n")

        f.write(f"[Line {lineno}] Keyword : {kw}\n")
        f.write(f"    {line}\n\n")

    f.write("\n")
    f.write("=" * 120 + "\n")
    f.write(f"TOTAL MATCHES : {len(results)}\n")
    f.write("=" * 120 + "\n")

print(f"\nReport saved to:\n{OUTPUT_FILE}")
print(f"Total Matches : {len(results)}")