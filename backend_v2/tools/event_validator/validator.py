from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, List

from .graph import SimpleDiGraph

from .ast_parser import EventAstParser

from .config import ValidatorConfig
from .graph_builder import build_event_graph
from .pipeline_validator import validate_pipelines
from .registry_builder import build_registry
from .scanner import scan_python_files


@dataclass
class ValidationResult:
    ok: bool
    graph: SimpleDiGraph

    issues: list[Any]


def validate_event_architecture(
    repo_root: Path,
    fail_on_error: bool = False,
    scan_root: Path | None = None,
) -> ValidationResult:
    scan_root = scan_root or repo_root / "backend_v2"
    config = ValidatorConfig(repo_root=repo_root, scan_root=scan_root, fail_on_error=fail_on_error)

    files = scan_python_files(config)

    parser = EventAstParser()
    all_publishers = []
    all_subscribers = []
    for f in files:
        try:
            p, s = parser.parse_file(f)
            all_publishers.extend(p)
            all_subscribers.extend(s)
        except SyntaxError:
            # ignore unparsable files
            continue

    reg = build_registry(all_publishers, all_subscribers)
    g = build_event_graph(reg)

    issues = []
    issues.extend(validate_pipelines(g))

    ok = len(issues) == 0
    if fail_on_error:
        # caller will interpret ok flag / exit code
        pass

    return ValidationResult(ok=ok, graph=g, issues=issues)

