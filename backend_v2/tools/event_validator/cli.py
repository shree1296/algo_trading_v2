from __future__ import annotations

import argparse
from pathlib import Path

from .validator import validate_event_architecture


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="EAVF - Event Architecture Validator Framework")
    p.add_argument("--output", type=str, default=None, help="Output directory for reports (unused for now).")
    p.add_argument("--fail-on-error", action="store_true")
    p.add_argument("--graph", action="store_true", help="Print basic graph stats.")

    args = p.parse_args(argv)

    repo_root = Path(__file__).resolve().parents[3]
    res = validate_event_architecture(repo_root=repo_root, fail_on_error=args.fail_on_error)

    if args.graph:
        print(f"OK={res.ok} issues={len(res.issues)} nodes={res.graph.number_of_nodes()} edges={res.graph.number_of_edges()}")

    return 0 if res.ok else 1



if __name__ == "__main__":
    raise SystemExit(main())

