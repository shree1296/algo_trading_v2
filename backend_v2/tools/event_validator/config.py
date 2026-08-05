from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


DEFAULT_EXCLUDE_DIRS = {
    "venv",
    "__pycache__",
    ".pytest_cache",
    "build",
    "dist",
    ".idea",
    ".git",
    ".mypy_cache",
}


@dataclass(frozen=True)
class ValidatorConfig:
    repo_root: Path
    scan_root: Path
    exclude_dirs: set[str] = None  # type: ignore[assignment]
    fail_on_error: bool = False

    def __post_init__(self) -> None:
        if self.exclude_dirs is None:
            object.__setattr__(self, "exclude_dirs", set(DEFAULT_EXCLUDE_DIRS))

