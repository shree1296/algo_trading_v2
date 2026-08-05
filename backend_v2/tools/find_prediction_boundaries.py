from __future__ import annotations

import os
import sys
from dataclasses import dataclass


ROOT = os.path.join(os.path.dirname(os.path.dirname(__file__)))
# ROOT => backend_v2


@dataclass
class Hit:
    path: str
    line_no: int
    line: str


def iter_py_files(root: str):
    for dp, _, fs in os.walk(root):
        for f in fs:
            if f.endswith('.py'):
                yield os.path.join(dp, f)


def print_context(lines: list[str], i: int, radius: int = 15):
    start = max(0, i - 1 - radius)
    end = min(len(lines), i - 1 + radius + 1)
    for j in range(start, end):
        print(f"{j+1}: {lines[j].rstrip()}" )


def main() -> int:
    create_hits: list[Hit] = []
    repo_hits: list[Hit] = []
    ranked_lines: list[tuple[str,int]] = []
    ranked_blocks: list[str] = []

    root = ROOT

    for p in iter_py_files(root):
        try:
            with open(p, 'r', encoding='utf-8') as fh:
                lines = fh.read().splitlines()
        except Exception:
            continue

        for i, line in enumerate(lines, 1):
            if 'create_prediction(' in line:
                create_hits.append(Hit(p, i, line.strip()))
            if 'PredictionRepository' in line:
                repo_hits.append(Hit(p, i, line.strip()))
            if 'ranked' in line:
                ranked_lines.append((p, i))

    print('=== CREATE_PREDICTION CALL SITES ===')
    if not create_hits:
        print('NONE')
    for h in create_hits:
        print(f"{h.path}:{h.line_no}: {h.line}")

    print('\n=== PREDICTIONREPOSITORY USAGE ===')
    if not repo_hits:
        print('NONE')
    for h in repo_hits:
        print(f"{h.path}:{h.line_no}: {h.line}")

    print('\n=== RANKED CONTEXT (±15 lines) ===')
    if not ranked_lines:
        print('NONE')
    for p, i in ranked_lines:
        print(f"\n--- FILE {p} line {i} ---")
        try:
            lines = open(p, 'r', encoding='utf-8').read().splitlines()
        except Exception:
            continue
        print_context(lines, i, radius=15)

    return 0


if __name__ == '__main__':
    raise SystemExit(main())

