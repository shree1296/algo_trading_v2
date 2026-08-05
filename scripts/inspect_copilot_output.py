import argparse
import re
from pathlib import Path

parser = argparse.ArgumentParser(description="Inspect saved pytest output logs for errors and warnings.")
parser.add_argument("path", type=Path, help="Path to the saved output file")
parser.add_argument("--max-lines", type=int, default=200, help="Maximum matching lines to print")
args = parser.parse_args()

if not args.path.exists():
    raise SystemExit(f"Error: file does not exist: {args.path}")

pattern = re.compile(r"(Traceback|ERROR|Exception|RuntimeWarning|connection was closed uncleanly|WebSocket closing handshake timeout|Failed to send websocket payload|WebSocket error|Connection error)", re.IGNORECASE)

with args.path.open("r", encoding="utf-8", errors="ignore") as f:
    matches = []
    for line in f:
        if pattern.search(line):
            matches.append(line.rstrip("\n"))
            if len(matches) >= args.max_lines:
                break

for line in matches:
    print(line)

print(f"\nTotal matches: {len(matches)}")
