from __future__ import annotations

from pathlib import Path
from typing import List

from .config import ValidatorConfig


def scan_python_files(config: ValidatorConfig) -> List[Path]:
    """Walk every Python file under scan_root.

    Ignores common build/venv caches and VCS folders.
    """

    result: list[Path] = []
    scan_root = config.scan_root

    for p in scan_root.rglob("*.py"):
        # Skip excluded directories anywhere in the path.
        parts = set(p.parts)
        if parts.intersection(config.exclude_dirs):
            continue
        # Skip hidden files/folders quickly.
        if any(part.startswith(".") for part in p.parts):
            # allow .py inside non-hidden dirs; conservative skip for hidden segments
            if any(part.startswith(".") for part in p.parts[:-1]):
                continue
        result.append(p)

    # Deterministic output
    result.sort(key=lambda x: str(x))
    return result

