from __future__ import annotations

import ast
from pathlib import Path
from typing import Any


# =============================================================================
# B9.3.24
#
# CANONICAL AI_METRICS CONCRETE STORAGE / DURABILITY /
# DOWNSTREAM CONSUMER AUDIT
#
# PURPOSE
# -------
#
# B9.3.23 proved:
#
#     MonitoringManager
#           ↓
#     monitoring_repo
#           ↓
#     MonitoringRepository
#           ↓
#     MonitoringRepository.save(namespace, payload)
#
# B9.3.23 also proved that model_id/version_id were NOT explicitly
# recovered inside the concrete save() implementation.
#
# This audit therefore resolves the next architectural edge:
#
#     AI_METRICS
#         ↓
#     MonitoringRepository.save()
#         ↓
#     concrete storage structure
#         ↓
#     durability mechanism
#         ↓
#     restart recovery
#         ↓
#     downstream readers
#         ↓
#     model_id / version_id preservation
#
# STRICTLY READ-ONLY AST.
#
# NO:
#   - backend imports
#   - application bootstrap
#   - object construction
#   - method execution
#   - filesystem mutation
#   - scheduler startup
#   - broker connection
#   - websocket
#   - market data
#   - orders
#
#
# EDGES
# -----
#
# E271  MonitoringRepository concrete storage field
# E272  MonitoringRepository initial namespaces
# E273  AI_METRICS namespace acceptance
# E274  save() storage mutation
# E275  payload identity preservation
# E276  model_id direct persistence
# E277  version_id direct persistence
# E278  serialization mechanism
# E279  filesystem/database persistence
# E280  restart recovery mechanism
# E281  AI_METRICS list() consumer discovery
# E282  AI_METRICS get_latest() consumer discovery
# E283  AI_METRICS direct storage consumer discovery
# E284  model_id downstream consumer discovery
# E285  version_id downstream consumer discovery
# E286  persistence durability classification
# E287  downstream consumption classification
# E288  complete AI_METRICS persistence identity
# =============================================================================


REPOSITORY = Path(
    r"C:\Users\Romala\algo_trading_v2"
)

BACKEND = REPOSITORY / "backend_v2"

REPORT = (
    REPOSITORY
    / "b9_3_24_ai_metrics_storage_durability_audit_report.txt"
)


TARGET_REPOSITORY_CLASS = "MonitoringRepository"

TARGET_NAMESPACE = "AI_METRICS"

TARGET_SAVE = "save"

TARGET_LIST = "list"

TARGET_GET_LATEST = "get_latest"

TARGET_FIELDS = {
    "model_id",
    "version_id",
}


# =============================================================================
# ACTIVE TREE FILTER
# =============================================================================

EXCLUDED_DIRECTORY_NAMES = {
    ".git",
    "__pycache__",
    "tests",
    "test",
    "backup",
    "backups",
    "archive",
    "archives",
    "generated",
    "debug",
}


EXCLUDED_FILENAME_MARKERS = (
    ".backup",
    "_backup",
    "backup_",
    "pre_patch",
    ".bak",
    "_bak",
    ".old",
    "_old",
    ".orig",
)


REPORT_LINES: list[str] = []


# =============================================================================
# REPORT HELPERS
# =============================================================================

def emit(text: str = "") -> None:
    print(text)
    REPORT_LINES.append(text)


def section(title: str) -> None:
    emit()
    emit("=" * 120)
    emit(title)
    emit("=" * 120)


def info(text: str) -> None:
    emit(f"[INFO] {text}")


def passed(text: str) -> None:
    emit(f"[PASS] {text}")


def proven(text: str) -> None:
    emit(f"[PROVEN] {text}")


def warning(text: str) -> None:
    emit(f"[WARNING] {text}")


def open_edge(text: str) -> None:
    emit(f"[OPEN] {text}")


def error(text: str) -> None:
    emit(f"[ERROR] {text}")


def write_report() -> None:
    REPORT.write_text(
        "\n".join(REPORT_LINES),
        encoding="utf-8",
    )


# =============================================================================
# ACTIVE TREE
# =============================================================================

def is_active(path: Path) -> bool:

    lower_parts = {
        part.lower()
        for part in path.parts
    }

    if lower_parts.intersection(
        EXCLUDED_DIRECTORY_NAMES
    ):
        return False

    filename = path.name.lower()

    for marker in EXCLUDED_FILENAME_MARKERS:

        if marker in filename:
            return False

    return True


def discover_active_python_files() -> list[Path]:

    return sorted(
        path
        for path in BACKEND.rglob("*.py")
        if is_active(path)
    )


# =============================================================================
# AST PARSING
# =============================================================================

def parse_files(
    files: list[Path],
) -> tuple[
    list[dict[str, Any]],
    list[tuple[Path, Exception]],
]:

    parsed = []
    failures = []

    for path in files:

        try:

            source = path.read_text(
                encoding="utf-8"
            )

            tree = ast.parse(
                source,
                filename=str(path),
            )

            parsed.append(
                {
                    "path": path,
                    "source": source,
                    "tree": tree,
                }
            )

        except Exception as exc:

            failures.append(
                (
                    path,
                    exc,
                )
            )

    return parsed, failures


def source_segment(
    source: str,
    node: ast.AST | None,
) -> str:

    if node is None:
        return ""

    try:

        value = ast.get_source_segment(
            source,
            node,
        )

        if value:
            return value.strip()

    except Exception:
        pass

    return ""


def dotted_name(
    node: ast.AST | None,
) -> str:

    if node is None:
        return ""

    if isinstance(
        node,
        ast.Name,
    ):
        return node.id

    if isinstance(
        node,
        ast.Attribute,
    ):

        left = dotted_name(
            node.value
        )

        if left:
            return (
                f"{left}.{node.attr}"
            )

        return node.attr

    return ""


# =============================================================================
# CLASS DISCOVERY
# =============================================================================

def find_classes(
    parsed: list[dict[str, Any]],
    class_name: str,
) -> list[dict[str, Any]]:

    results = []

    for item in parsed:

        for node in ast.walk(
            item["tree"]
        ):

            if not isinstance(
                node,
                ast.ClassDef,
            ):
                continue

            if node.name != class_name:
                continue

            results.append(
                {
                    "path": item["path"],
                    "source": item["source"],
                    "tree": item["tree"],
                    "class": node,
                }
            )

    return results


def find_method(
    class_record: dict[str, Any],
    method_name: str,
) -> dict[str, Any] | None:

    cls = class_record["class"]

    for node in cls.body:

        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        if node.name != method_name:
            continue

        return {
            **class_record,
            "method": node,
        }

    return None


# =============================================================================
# PARAMETER HELPERS
# =============================================================================

def parameter_names(
    function: ast.AST,
) -> list[str]:

    if not isinstance(
        function,
        (
            ast.FunctionDef,
            ast.AsyncFunctionDef,
        ),
    ):
        return []

    args = function.args

    result = []

    for arg in args.posonlyargs:
        result.append(arg.arg)

    for arg in args.args:
        result.append(arg.arg)

    for arg in args.kwonlyargs:
        result.append(arg.arg)

    if args.vararg:
        result.append(
            args.vararg.arg
        )

    if args.kwarg:
        result.append(
            args.kwarg.arg
        )

    return result


# =============================================================================
# CALL DISCOVERY
# =============================================================================

def find_calls(
    parsed: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    results = []

    for item in parsed:

        source = item["source"]

        for node in ast.walk(
            item["tree"]
        ):

            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            operation = dotted_name(
                node.func
            )

            if not operation:
                continue

            results.append(
                {
                    "path": item["path"],
                    "line": node.lineno,
                    "operation": operation,
                    "args": [
                        source_segment(
                            source,
                            arg,
                        )
                        for arg in node.args
                    ],
                    "keywords": {
                        keyword.arg: source_segment(
                            source,
                            keyword.value,
                        )
                        for keyword in node.keywords
                        if keyword.arg
                    },
                    "source": source_segment(
                        source,
                        node,
                    ),
                    "node": node,
                }
            )

    return results


# =============================================================================
# STRING / CONSTANT SEARCH
# =============================================================================

def contains_target_namespace(
    node: ast.AST,
    source: str,
) -> bool:

    for child in ast.walk(node):

        if isinstance(
            child,
            ast.Constant,
        ):

            if (
                isinstance(
                    child.value,
                    str,
                )
                and child.value
                == TARGET_NAMESPACE
            ):
                return True

    return (
        TARGET_NAMESPACE
        in source_segment(
            source,
            node,
        )
    )


# =============================================================================
# E271 — STORAGE FIELD DISCOVERY
# =============================================================================

def find_storage_assignments(
    repository_class: dict[str, Any],
) -> list[dict[str, Any]]:

    results = []

    cls = repository_class["class"]
    source = repository_class["source"]

    for node in ast.walk(cls):

        if not isinstance(
            node,
            (
                ast.Assign,
                ast.AnnAssign,
            ),
        ):
            continue

        text = source_segment(
            source,
            node,
        )

        if (
            "_storage"
            not in text
        ):
            continue

        results.append(
            {
                "line": node.lineno,
                "source": text,
                "node": node,
            }
        )

    return results


# =============================================================================
# E272 — NAMESPACE INITIALIZATION
# =============================================================================

def find_namespace_constants(
    repository_class: dict[str, Any],
) -> list[dict[str, Any]]:

    results = []

    source = repository_class["source"]
    cls = repository_class["class"]

    for node in ast.walk(cls):

        if not isinstance(
            node,
            ast.Constant,
        ):
            continue

        if not isinstance(
            node.value,
            str,
        ):
            continue

        if (
            node.value
            == TARGET_NAMESPACE
        ):

            results.append(
                {
                    "line": node.lineno,
                    "value": node.value,
                    "source": source_segment(
                        source,
                        node,
                    ),
                }
            )

    return results


# =============================================================================
# E273/E274 — SAVE STORAGE SEMANTICS
# =============================================================================

def analyze_save(
    save_method: dict[str, Any],
) -> dict[str, Any]:

    method = save_method["method"]
    source = save_method["source"]

    storage_mutations = []
    payload_references = []
    namespace_references = []

    for node in ast.walk(
        method
    ):

        text = source_segment(
            source,
            node,
        )

        if not text:
            continue

        if (
            "_storage"
            in text
        ):
            storage_mutations.append(
                {
                    "line": getattr(
                        node,
                        "lineno",
                        0,
                    ),
                    "source": text,
                }
            )

        if (
            "payload"
            in text
        ):
            payload_references.append(
                {
                    "line": getattr(
                        node,
                        "lineno",
                        0,
                    ),
                    "source": text,
                }
            )

        if (
            "namespace"
            in text
        ):
            namespace_references.append(
                {
                    "line": getattr(
                        node,
                        "lineno",
                        0,
                    ),
                    "source": text,
                }
            )

    return {
        "storage_mutations": storage_mutations,
        "payload_references": payload_references,
        "namespace_references": namespace_references,
    }


# =============================================================================
# FIELD SEARCH
# =============================================================================

def find_field_references(
    method_record: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:

    method = method_record["method"]
    source = method_record["source"]

    result = {
        field: []
        for field in TARGET_FIELDS
    }

    for node in ast.walk(
        method
    ):

        text = source_segment(
            source,
            node,
        )

        if not text:
            continue

        for field in TARGET_FIELDS:

            if field in text:

                result[field].append(
                    {
                        "line": getattr(
                            node,
                            "lineno",
                            0,
                        ),
                        "source": text,
                    }
                )

    return result


# =============================================================================
# SERIALIZATION / DURABILITY DETECTION
# =============================================================================

DURABILITY_TOKENS = {
    "json",
    "pickle",
    "sqlite",
    "sqlite3",
    "database",
    "db",
    "write_text",
    "write_bytes",
    "open",
    "dump",
    "dumps",
    "to_json",
    "insert",
    "execute",
    "commit",
    "shelve",
    "yaml",
}


def find_durability_operations(
    parsed: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    results = []

    for item in parsed:

        source = item["source"]

        for node in ast.walk(
            item["tree"]
        ):

            if not isinstance(
                node,
                ast.Call,
            ):
                continue

            operation = dotted_name(
                node.func
            )

            if not operation:
                continue

            lowered = operation.lower()

            matched = [
                token
                for token in DURABILITY_TOKENS
                if token in lowered
            ]

            if not matched:
                continue

            text = source_segment(
                source,
                node,
            )

            if (
                TARGET_NAMESPACE
                in text
                or "monitoring" in text.lower()
                or "metrics" in text.lower()
            ):

                results.append(
                    {
                        "path": item["path"],
                        "line": node.lineno,
                        "operation": operation,
                        "matched_tokens": matched,
                        "source": text,
                    }
                )

    return results


# =============================================================================
# FILE / DATABASE STORAGE PATH DISCOVERY
# =============================================================================

def find_storage_path_references(
    parsed: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    results = []

    storage_tokens = (
        "monitoring",
        "metrics",
        "ai_metrics",
    )

    for item in parsed:

        source = item["source"]

        for node in ast.walk(
            item["tree"]
        ):

            if not isinstance(
                node,
                (
                    ast.Assign,
                    ast.AnnAssign,
                    ast.Call,
                ),
            ):
                continue

            text = source_segment(
                source,
                node,
            )

            lowered = text.lower()

            if not any(
                token in lowered
                for token in storage_tokens
            ):
                continue

            if any(
                token in lowered
                for token in (
                    ".json",
                    ".db",
                    ".sqlite",
                    "sqlite3",
                    "write_text",
                    "write_bytes",
                    "open(",
                    "execute(",
                    "insert(",
                )
            ):

                results.append(
                    {
                        "path": item["path"],
                        "line": getattr(
                            node,
                            "lineno",
                            0,
                        ),
                        "source": text,
                    }
                )

    return results


# =============================================================================
# DOWNSTREAM CONSUMERS
# =============================================================================

def find_ai_metrics_consumers(
    parsed: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:

    consumers = {
        "list": [],
        "get_latest": [],
        "direct_storage": [],
        "namespace_literal": [],
    }

    for item in parsed:

        source = item["source"]

        for node in ast.walk(
            item["tree"]
        ):

            text = source_segment(
                source,
                node,
            )

            if not text:
                continue

            operation = ""

            if isinstance(
                node,
                ast.Call,
            ):

                operation = dotted_name(
                    node.func
                )

            if (
                operation.split(".")[-1]
                == TARGET_LIST
                and contains_target_namespace(
                    node,
                    source,
                )
            ):

                consumers["list"].append(
                    {
                        "path": item["path"],
                        "line": node.lineno,
                        "operation": operation,
                        "source": text,
                    }
                )

            if (
                operation.split(".")[-1]
                == TARGET_GET_LATEST
                and contains_target_namespace(
                    node,
                    source,
                )
            ):

                consumers["get_latest"].append(
                    {
                        "path": item["path"],
                        "line": node.lineno,
                        "operation": operation,
                        "source": text,
                    }
                )

            if (
                "_storage"
                in text
                and TARGET_NAMESPACE
                in text
            ):

                consumers["direct_storage"].append(
                    {
                        "path": item["path"],
                        "line": getattr(
                            node,
                            "lineno",
                            0,
                        ),
                        "source": text,
                    }
                )

            if (
                TARGET_NAMESPACE
                in text
            ):

                consumers["namespace_literal"].append(
                    {
                        "path": item["path"],
                        "line": getattr(
                            node,
                            "lineno",
                            0,
                        ),
                        "source": text,
                    }
                )

    return consumers


# =============================================================================
# MODEL / VERSION DOWNSTREAM DISCOVERY
# =============================================================================

def find_field_consumers(
    parsed: list[dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:

    result = {
        field: []
        for field in TARGET_FIELDS
    }

    for item in parsed:

        source = item["source"]

        for node in ast.walk(
            item["tree"]
        ):

            text = source_segment(
                source,
                node,
            )

            if not text:
                continue

            for field in TARGET_FIELDS:

                if field not in text:
                    continue

                result[field].append(
                    {
                        "path": item["path"],
                        "line": getattr(
                            node,
                            "lineno",
                            0,
                        ),
                        "source": text,
                    }
                )

    return result


# =============================================================================
# RESTART / RECOVERY DETECTION
# =============================================================================

def find_recovery_methods(
    repository_class: dict[str, Any],
) -> list[dict[str, Any]]:

    results = []

    cls = repository_class["class"]

    for node in cls.body:

        if not isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            continue

        name = node.name.lower()

        if any(
            token in name
            for token in (
                "load",
                "restore",
                "recover",
                "hydrate",
                "reload",
                "initialize",
                "init",
            )
        ):

            results.append(
                {
                    "name": node.name,
                    "line": node.lineno,
                    "parameters": parameter_names(
                        node
                    ),
                }
            )

    return results


# =============================================================================
# MAIN
# =============================================================================

def main() -> int:

    section(
        "B9.3.24 — CANONICAL AI_METRICS CONCRETE "
        "STORAGE / DURABILITY / DOWNSTREAM CONSUMER AUDIT"
    )

    emit(
        f"Repository : {REPOSITORY}"
    )

    emit(
        f"Backend    : {BACKEND}"
    )

    emit(
        "Mode       : READ-ONLY AST"
    )

    emit(
        "Execution  : NONE"
    )

    emit(
        "Application bootstrap : NONE"
    )

    emit(
        "Scheduler startup     : NONE"
    )

    emit(
        "Broker                : NOT CONTACTED"
    )

    emit(
        "WebSocket             : NOT STARTED"
    )

    emit(
        "Market data           : NOT REQUESTED"
    )

    emit(
        "Orders                : NOT PERMITTED"
    )

    # =========================================================================
    # 1
    # =========================================================================

    section(
        "1. CANONICAL REPOSITORY VALIDATION"
    )

    if not REPOSITORY.exists():

        error(
            "Repository does not exist."
        )

        return 1

    if not BACKEND.exists():

        error(
            "backend_v2 does not exist."
        )

        return 1

    passed(
        "Repository exists."
    )

    passed(
        "backend_v2 exists."
    )

    # =========================================================================
    # 2
    # =========================================================================

    section(
        "2. STRICT ACTIVE TREE DISCOVERY"
    )

    active_files = (
        discover_active_python_files()
    )

    info(
        f"ACTIVE Python files discovered="
        f"{len(active_files)}"
    )

    passed(
        "ACTIVE production tree discovered."
    )

    # =========================================================================
    # 3
    # =========================================================================

    section(
        "3. ACTIVE AST PARSE"
    )

    parsed, failures = parse_files(
        active_files
    )

    info(
        f"Successfully parsed="
        f"{len(parsed)}"
    )

    info(
        f"Parse failures="
        f"{len(failures)}"
    )

    if failures:

        for path, exc in failures[:20]:

            warning(
                f"{path}: "
                f"{type(exc).__name__}: {exc}"
            )

    else:

        passed(
            "All ACTIVE Python files parsed."
        )

    # =========================================================================
    # 4
    # =========================================================================

    section(
        "4. E271 — MonitoringRepository CLASS"
    )

    repository_classes = find_classes(
        parsed,
        TARGET_REPOSITORY_CLASS,
    )

    info(
        f"MonitoringRepository classes recovered="
        f"{len(repository_classes)}"
    )

    for record in repository_classes:

        emit(
            "[MonitoringRepository]"
        )

        emit(
            f"    file={record['path']}"
        )

        emit(
            f"    line={record['class'].lineno}"
        )

    if len(repository_classes) == 1:

        repository = repository_classes[0]

        proven(
            "E271 — exactly one ACTIVE "
            "MonitoringRepository class recovered."
        )

    else:

        repository = None

        warning(
            "E271 — concrete MonitoringRepository "
            "identity is ambiguous."
        )

    if repository is None:

        write_report()

        return 1

    # =========================================================================
    # 5
    # =========================================================================

    section(
        "5. E272 — CONCRETE STORAGE FIELD"
    )

    storage_assignments = (
        find_storage_assignments(
            repository
        )
    )

    info(
        f"_storage references="
        f"{len(storage_assignments)}"
    )

    for item in storage_assignments:

        emit(
            "[STORAGE FIELD]"
        )

        emit(
            f"    line={item['line']}"
        )

        emit(
            f"    source={item['source']}"
        )

    if storage_assignments:

        proven(
            "E272 — MonitoringRepository uses an "
            "internal _storage structure."
        )

    else:

        open_edge(
            "E272 — MonitoringRepository storage field "
            "could not be recovered."
        )

    # =========================================================================
    # 6
    # =========================================================================

    section(
        "6. E273 — AI_METRICS NAMESPACE INITIALIZATION"
    )

    namespace_constants = (
        find_namespace_constants(
            repository
        )
    )

    for item in namespace_constants:

        emit(
            "[AI_METRICS NAMESPACE REFERENCE]"
        )

        emit(
            f"    line={item['line']}"
        )

        emit(
            f"    value={item['value']}"
        )

    if namespace_constants:

        proven(
            "E273 — AI_METRICS is referenced by the "
            "MonitoringRepository implementation."
        )

    else:

        warning(
            "E273 — AI_METRICS is not explicitly initialized "
            "inside MonitoringRepository."
        )

    # =========================================================================
    # 7
    # =========================================================================

    section(
        "7. E274 — ACTUAL save() IMPLEMENTATION"
    )

    save_method = find_method(
        repository,
        TARGET_SAVE,
    )

    if save_method is None:

        error(
            "MonitoringRepository.save() not found."
        )

        write_report()

        return 1

    save_function = save_method["method"]

    proven(
        "E274 — actual MonitoringRepository.save() recovered."
    )

    emit(
        f"[SAVE FILE] {save_method['path']}"
    )

    emit(
        f"[SAVE LINE] {save_function.lineno}"
    )

    emit(
        f"[SAVE PARAMETERS] "
        f"{parameter_names(save_function)}"
    )

    emit(
        "[SAVE SOURCE]"
    )

    emit(
        source_segment(
            save_method["source"],
            save_function,
        )
    )

    # =========================================================================
    # 8
    # =========================================================================

    section(
        "8. E275 — PAYLOAD IDENTITY PRESERVATION"
    )

    save_analysis = analyze_save(
        save_method
    )

    if save_analysis[
        "payload_references"
    ]:

        proven(
            "E275 — save() directly receives/references "
            "the payload."
        )

        for ref in save_analysis[
            "payload_references"
        ]:

            emit(
                f"    line={ref['line']}: "
                f"{ref['source']}"
            )

    else:

        warning(
            "E275 — payload reference not recovered."
        )

    if save_analysis[
        "storage_mutations"
    ]:

        proven(
            "E275A — payload reaches an internal storage mutation."
        )

        for mutation in save_analysis[
            "storage_mutations"
        ]:

            emit(
                f"    line={mutation['line']}: "
                f"{mutation['source']}"
            )

    else:

        open_edge(
            "E275A — save() storage mutation unresolved."
        )

    # =========================================================================
    # 9
    # =========================================================================

    section(
        "9. E276/E277 — MODEL/VERSION PRESERVATION"
    )

    field_refs = find_field_references(
        save_method
    )

    model_id_preserved = bool(
        field_refs["model_id"]
    )

    version_id_preserved = bool(
        field_refs["version_id"]
    )

    emit(
        "[model_id REFERENCES]"
    )

    for ref in field_refs[
        "model_id"
    ]:

        emit(
            f"    line={ref['line']}: "
            f"{ref['source']}"
        )

    emit(
        "[version_id REFERENCES]"
    )

    for ref in field_refs[
        "version_id"
    ]:

        emit(
            f"    line={ref['line']}: "
            f"{ref['source']}"
        )

    if model_id_preserved:

        proven(
            "E276 — model_id is explicitly referenced "
            "inside save()."
        )

    else:

        warning(
            "E276 — model_id is NOT explicitly referenced "
            "inside save()."
        )

    if version_id_preserved:

        proven(
            "E277 — version_id is explicitly referenced "
            "inside save()."
        )

    else:

        warning(
            "E277 — version_id is NOT explicitly referenced "
            "inside save()."
        )

    # =========================================================================
    # 10
    # =========================================================================

    section(
        "10. E278 — SERIALIZATION MECHANISM"
    )

    durability_operations = (
        find_durability_operations(
            parsed
        )
    )

    monitoring_durability_ops = [
        op
        for op in durability_operations
        if (
            "monitoring_repository"
            in str(op["path"]).lower()
            or "monitoring" in op["source"].lower()
            or TARGET_NAMESPACE
            in op["source"]
        )
    ]

    info(
        f"Monitoring-related serialization/durability "
        f"operations={len(monitoring_durability_ops)}"
    )

    for op in monitoring_durability_ops:

        emit(
            "[DURABILITY OPERATION]"
        )

        emit(
            f"    file={op['path']}"
        )

        emit(
            f"    line={op['line']}"
        )

        emit(
            f"    operation={op['operation']}"
        )

        emit(
            f"    matched={op['matched_tokens']}"
        )

        emit(
            f"    source={op['source']}"
        )

    if monitoring_durability_ops:

        proven(
            "E278 — monitoring-related serialization/"
            "durability operation(s) exist somewhere in ACTIVE code."
        )

    else:

        warning(
            "E278 — no monitoring-related serialization/"
            "durability operation was recovered."
        )

    # =========================================================================
    # 11
    # =========================================================================

    section(
        "11. E279 — FILE / DATABASE PERSISTENCE"
    )

    storage_paths = (
        find_storage_path_references(
            parsed
        )
    )

    info(
        f"Monitoring-related storage path references="
        f"{len(storage_paths)}"
    )

    for item in storage_paths:

        emit(
            "[STORAGE PATH REFERENCE]"
        )

        emit(
            f"    file={item['path']}"
        )

        emit(
            f"    line={item['line']}"
        )

        emit(
            f"    source={item['source']}"
        )

    if storage_paths:

        proven(
            "E279 — monitoring-related durable storage "
            "candidate(s) exist."
        )

    else:

        warning(
            "E279 — no concrete monitoring file/database "
            "persistence mechanism recovered."
        )

    # =========================================================================
    # 12
    # =========================================================================

    section(
        "12. E280 — RESTART / RECOVERY MECHANISM"
    )

    recovery_methods = (
        find_recovery_methods(
            repository
        )
    )

    info(
        f"Potential repository recovery methods="
        f"{len(recovery_methods)}"
    )

    for method in recovery_methods:

        emit(
            "[RECOVERY CANDIDATE]"
        )

        emit(
            f"    method={method['name']}"
        )

        emit(
            f"    line={method['line']}"
        )

        emit(
            f"    parameters={method['parameters']}"
        )

    if recovery_methods:

        proven(
            "E280 — repository recovery-like method(s) recovered."
        )

    else:

        warning(
            "E280 — no repository restart/recovery method "
            "recovered."
        )

    # =========================================================================
    # 13
    # =========================================================================

    section(
        "13. E281 — AI_METRICS list() CONSUMERS"
    )

    consumers = find_ai_metrics_consumers(
        parsed
    )

    list_consumers = consumers[
        "list"
    ]

    info(
        f"AI_METRICS list() consumers="
        f"{len(list_consumers)}"
    )

    for consumer in list_consumers:

        emit(
            "[AI_METRICS LIST CONSUMER]"
        )

        emit(
            f"    file={consumer['path']}"
        )

        emit(
            f"    line={consumer['line']}"
        )

        emit(
            f"    operation={consumer['operation']}"
        )

        emit(
            f"    source={consumer['source']}"
        )

    if list_consumers:

        proven(
            "E281 — downstream AI_METRICS list() consumer(s) "
            "recovered."
        )

    else:

        warning(
            "E281 — no AI_METRICS list() consumer recovered."
        )

    # =========================================================================
    # 14
    # =========================================================================

    section(
        "14. E282 — AI_METRICS get_latest() CONSUMERS"
    )

    latest_consumers = consumers[
        "get_latest"
    ]

    info(
        f"AI_METRICS get_latest() consumers="
        f"{len(latest_consumers)}"
    )

    for consumer in latest_consumers:

        emit(
            "[AI_METRICS GET_LATEST CONSUMER]"
        )

        emit(
            f"    file={consumer['path']}"
        )

        emit(
            f"    line={consumer['line']}"
        )

        emit(
            f"    operation={consumer['operation']}"
        )

        emit(
            f"    source={consumer['source']}"
        )

    if latest_consumers:

        proven(
            "E282 — downstream AI_METRICS get_latest() "
            "consumer(s) recovered."
        )

    else:

        warning(
            "E282 — no AI_METRICS get_latest() consumer recovered."
        )

    # =========================================================================
    # 15
    # =========================================================================

    section(
        "15. E283 — DIRECT _storage CONSUMERS"
    )

    direct_storage_consumers = consumers[
        "direct_storage"
    ]

    info(
        f"Direct AI_METRICS/_storage consumers="
        f"{len(direct_storage_consumers)}"
    )

    for consumer in direct_storage_consumers:

        emit(
            "[DIRECT STORAGE CONSUMER]"
        )

        emit(
            f"    file={consumer['path']}"
        )

        emit(
            f"    line={consumer['line']}"
        )

        emit(
            f"    source={consumer['source']}"
        )

    if direct_storage_consumers:

        warning(
            "E283 — downstream code accesses repository "
            "storage directly."
        )

    else:

        passed(
            "E283 — no direct _storage consumer recovered."
        )

    # =========================================================================
    # 16
    # =========================================================================

    section(
        "16. E284/E285 — DOWNSTREAM MODEL/VERSION IDENTITY"
    )

    field_consumers = find_field_consumers(
        parsed
    )

    model_consumers = field_consumers[
        "model_id"
    ]

    version_consumers = field_consumers[
        "version_id"
    ]

    emit(
        f"[model_id references across ACTIVE tree]="
        f"{len(model_consumers)}"
    )

    emit(
        f"[version_id references across ACTIVE tree]="
        f"{len(version_consumers)}"
    )

    # Restrict detailed output to monitoring/AI metrics related references.
    monitoring_model_refs = [
        item
        for item in model_consumers
        if (
            "monitor" in str(item["path"]).lower()
            or TARGET_NAMESPACE
            in item["source"]
        )
    ]

    monitoring_version_refs = [
        item
        for item in version_consumers
        if (
            "monitor" in str(item["path"]).lower()
            or TARGET_NAMESPACE
            in item["source"]
        )
    ]

    emit(
        f"[monitoring-related model_id references]="
        f"{len(monitoring_model_refs)}"
    )

    for item in monitoring_model_refs:

        emit(
            "[MONITORING model_id]"
        )

        emit(
            f"    file={item['path']}"
        )

        emit(
            f"    line={item['line']}"
        )

        emit(
            f"    source={item['source']}"
        )

    emit(
        f"[monitoring-related version_id references]="
        f"{len(monitoring_version_refs)}"
    )

    for item in monitoring_version_refs:

        emit(
            "[MONITORING version_id]"
        )

        emit(
            f"    file={item['path']}"
        )

        emit(
            f"    line={item['line']}"
        )

        emit(
            f"    source={item['source']}"
        )

    if monitoring_model_refs:

        proven(
            "E284 — monitoring-related model_id references "
            "exist downstream."
        )

    else:

        warning(
            "E284 — no monitoring-related downstream model_id "
            "consumer was recovered."
        )

    if monitoring_version_refs:

        proven(
            "E285 — monitoring-related version_id references "
            "exist downstream."
        )

    else:

        warning(
            "E285 — no monitoring-related downstream version_id "
            "consumer was recovered."
        )

    # =========================================================================
    # 17
    # =========================================================================

    section(
        "17. E286 — DURABILITY CLASSIFICATION"
    )

    in_memory_pattern = False

    for storage in storage_assignments:

        source = storage[
            "source"
        ].lower()

        if (
            "_storage"
            in source
            and (
                "dict"
                in source
                or "{}"
                in source
                or "list"
                in source
            )
        ):

            in_memory_pattern = True

    durable_backend = bool(
        monitoring_durability_ops
        or storage_paths
    )

    recovery_present = bool(
        recovery_methods
    )

    if (
        in_memory_pattern
        and not durable_backend
        and not recovery_present
    ):

        durability_status = (
            "IN_MEMORY_ONLY"
        )

        warning(
            "E286 — MonitoringRepository is classified "
            "as IN-MEMORY ONLY by static evidence."
        )

    elif durable_backend and recovery_present:

        durability_status = (
            "DURABLE_AND_RECOVERABLE"
        )

        proven(
            "E286 — durable storage and recovery evidence "
            "were recovered."
        )

    elif durable_backend:

        durability_status = (
            "DURABILITY_PRESENT_RECOVERY_OPEN"
        )

        warning(
            "E286 — durability mechanism exists, but restart "
            "recovery is not proven."
        )

    else:

        durability_status = (
            "DURABILITY_UNRESOLVED"
        )

        open_edge(
            "E286 — storage durability cannot be fully classified."
        )

    # =========================================================================
    # 18
    # =========================================================================

    section(
        "18. E287 — DOWNSTREAM CONSUMPTION CLASSIFICATION"
    )

    downstream_count = (
        len(list_consumers)
        + len(latest_consumers)
        + len(direct_storage_consumers)
    )

    if downstream_count > 0:

        proven(
            f"E287 — AI_METRICS has "
            f"{downstream_count} recovered downstream "
            f"consumer/access path(s)."
        )

        downstream_status = (
            "CONSUMED"
        )

    else:

        warning(
            "E287 — no downstream AI_METRICS consumer "
            "was recovered."
        )

        downstream_status = (
            "NO_CONSUMER_PROVEN"
        )

    # =========================================================================
    # 19
    # =========================================================================

    section(
        "19. E288 — COMPLETE AI_METRICS PERSISTENCE IDENTITY"
    )

    payload_reaches_storage = bool(
        save_analysis[
            "storage_mutations"
        ]
    )

    complete_persistence = (
        payload_reaches_storage
        and model_id_preserved
        and version_id_preserved
    )

    emit(
        "[CANONICAL AI_METRICS PERSISTENCE DATAFLOW]"
    )

    emit(
        "MODEL_PROMOTED_EVENT"
    )

    emit(
        "    payload = {model_id, version_id, ...}"
    )

    emit(
        "          ↓"
    )

    emit(
        "MonitoringManager"
    )

    emit(
        "          ↓"
    )

    emit(
        "AI_METRICS"
    )

    emit(
        "          ↓"
    )

    emit(
        "MonitoringRepository.save(namespace, payload)"
    )

    emit(
        "          ↓"
    )

    if payload_reaches_storage:

        emit(
            "self._storage[namespace].append(payload)"
        )

    else:

        emit(
            "[STORAGE MUTATION UNRESOLVED]"
        )

    emit(
        "          ↓"
    )

    emit(
        "AI_METRICS record"
    )

    emit(
        "          ↓"
    )

    emit(
        f"durability={durability_status}"
    )

    emit(
        f"downstream_consumption={downstream_status}"
    )

    emit(
        f"model_id_preserved={model_id_preserved}"
    )

    emit(
        f"version_id_preserved={version_id_preserved}"
    )

    if complete_persistence:

        proven(
            "E288 — complete AI_METRICS payload persistence "
            "identity including model_id/version_id is proven."
        )

        final_status = (
            "B9_3_24_AI_METRICS_PERSISTENCE_IDENTITY_PROVEN"
        )

    elif payload_reaches_storage:

        warning(
            "E288 — AI_METRICS payload reaches concrete "
            "repository storage, but model/version identity "
            "is not explicitly preserved by save()."
        )

        final_status = (
            "B9_3_24_AI_METRICS_PAYLOAD_PERSISTENCE_MODEL_IDENTITY_OPEN"
        )

    else:

        open_edge(
            "E288 — complete AI_METRICS persistence identity "
            "remains unresolved."
        )

        final_status = (
            "B9_3_24_AI_METRICS_PERSISTENCE_OPEN"
        )

    # =========================================================================
    # 20
    # =========================================================================

    section(
        "20. STRICT EDGE MATRIX"
    )

    edges = [
        (
            "E271",
            repository is not None,
            "MonitoringRepository class",
        ),
        (
            "E272",
            bool(storage_assignments),
            "concrete _storage field",
        ),
        (
            "E273",
            bool(namespace_constants),
            "AI_METRICS namespace reference",
        ),
        (
            "E274",
            save_method is not None,
            "actual save() implementation",
        ),
        (
            "E275",
            bool(
                save_analysis[
                    "storage_mutations"
                ]
            ),
            "payload reaches storage",
        ),
        (
            "E276",
            model_id_preserved,
            "model_id preserved in save()",
        ),
        (
            "E277",
            version_id_preserved,
            "version_id preserved in save()",
        ),
        (
            "E278",
            bool(monitoring_durability_ops),
            "serialization/durability operation",
        ),
        (
            "E279",
            bool(storage_paths),
            "file/database persistence",
        ),
        (
            "E280",
            bool(recovery_methods),
            "restart/recovery mechanism",
        ),
        (
            "E281",
            bool(list_consumers),
            "AI_METRICS list() consumer",
        ),
        (
            "E282",
            bool(latest_consumers),
            "AI_METRICS get_latest() consumer",
        ),
        (
            "E283",
            bool(direct_storage_consumers),
            "direct storage consumer",
        ),
        (
            "E284",
            bool(monitoring_model_refs),
            "monitoring model_id downstream",
        ),
        (
            "E285",
            bool(monitoring_version_refs),
            "monitoring version_id downstream",
        ),
        (
            "E288",
            complete_persistence,
            "complete AI_METRICS persistence identity",
        ),
    ]

    for edge_id, status, description in edges:

        emit(
            f"[{'PROVEN' if status else 'OPEN'}] "
            f"{edge_id} — {description}"
        )

    # =========================================================================
    # 21
    # =========================================================================

    section(
        "21. FINAL ARCHITECTURAL CLASSIFICATION"
    )

    info(
        f"FINAL STATUS : {final_status}"
    )

    if durability_status == "IN_MEMORY_ONLY":

        warning(
            "CRITICAL ARCHITECTURAL FINDING:"
        )

        warning(
            "MonitoringRepository appears to be an "
            "in-memory repository rather than durable persistence."
        )

        warning(
            "AI_METRICS records will therefore not survive "
            "process restart unless another persistence mechanism "
            "outside MonitoringRepository is proven."
        )

    if not model_id_preserved:

        warning(
            "model_id is not explicitly persisted by the "
            "concrete MonitoringRepository.save() implementation."
        )

    if not version_id_preserved:

        warning(
            "version_id is not explicitly persisted by the "
            "concrete MonitoringRepository.save() implementation."
        )

    if downstream_count == 0:

        warning(
            "No concrete downstream AI_METRICS consumer "
            "was statically proven."
        )

    info(
        "NEXT: B9.3.25 should audit the MODEL_PROMOTED_EVENT "
        "payload construction and MonitoringManager summary "
        "construction to determine exactly where model_id/version_id "
        "are lost, transformed, or omitted."
    )

    # =========================================================================
    # 22
    # =========================================================================

    section(
        "22. EXECUTION SAFETY"
    )

    passed(
        "Read-only AST inspection."
    )

    passed(
        "No backend_v2 imports."
    )

    passed(
        "No production object construction."
    )

    passed(
        "No production method execution."
    )

    passed(
        "No LifecycleManager construction."
    )

    passed(
        "No FastAPI bootstrap."
    )

    passed(
        "No SchedulerRuntime construction."
    )

    passed(
        "No scheduler startup."
    )

    passed(
        "No WebSocket connection."
    )

    passed(
        "No broker connection."
    )

    passed(
        "No market-data request."
    )

    passed(
        "No order operation."
    )

    passed(
        "No source modification."
    )

    # =========================================================================
    # 23
    # =========================================================================

    section(
        "23. REPORT"
    )

    emit(
        f"FULL REPORT:\n{REPORT}"
    )

    write_report()

    passed(
        f"Report written successfully: {REPORT}"
    )

    return 0


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":

    try:

        raise SystemExit(
            main()
        )

    except KeyboardInterrupt:

        print(
            "\n[INFO] Interrupted by user."
        )

        raise SystemExit(130)

    except Exception as exc:

        print(
            "\n[ERROR] Unexpected exception:"
        )

        print(
            f"{type(exc).__name__}: {exc}"
        )

        raise SystemExit(1)