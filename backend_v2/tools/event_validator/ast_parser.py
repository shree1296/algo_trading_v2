from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional


@dataclass(frozen=True)
class PublisherInfo:
    event_name: str
    publisher_file: str
    publisher_class: Optional[str]
    publisher_method: Optional[str]
    publisher_call_site_line: int
    payload_exprs: list[str]


@dataclass(frozen=True)
class SubscriberInfo:
    subscribed_event: str
    subscriber_file: str
    subscriber_class: Optional[str]
    subscriber_method: Optional[str]
    callback_name: str
    callback_line: int


def _get_full_attr_name(node: ast.AST) -> Optional[str]:
    """Return dotted attribute/function name if possible.

    Examples: event_bus.publish -> "event_bus.publish"
              EventBus.publish -> "EventBus.publish"
    """

    if isinstance(node, ast.Attribute):
        base = _get_full_attr_name(node.value)
        if base is None:
            return node.attr
        return f"{base}.{node.attr}"
    if isinstance(node, ast.Name):
        return node.id
    return None


def _literal_or_name(expr: ast.AST) -> Optional[str]:
    if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
        return expr.value
    if isinstance(expr, ast.Name):
        return expr.id
    return None


def _unparse_safe(expr: ast.AST) -> str:
    try:
        return ast.unparse(expr)
    except Exception:
        return "<unparse-failed>"


class EventAstParser:
    """AST-only discovery for publish/subscribe usage."""

    def parse_file(self, file_path: Path) -> tuple[list[PublisherInfo], list[SubscriberInfo]]:
        src = file_path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(file_path))

        publishers: list[PublisherInfo] = []
        subscribers: list[SubscriberInfo] = []

        class Visitor(ast.NodeVisitor):
            def __init__(self) -> None:
                self.current_class: Optional[str] = None
                self.current_func: Optional[str] = None

            def visit_ClassDef(self, node: ast.ClassDef) -> Any:
                prev_class = self.current_class
                self.current_class = node.name
                self.generic_visit(node)
                self.current_class = prev_class

            def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
                prev_func = self.current_func
                self.current_func = node.name
                self.generic_visit(node)
                self.current_func = prev_func

            def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Any:
                # treat similarly
                return self.visit_FunctionDef(node)  # type: ignore[arg-type]

            def visit_Call(self, node: ast.Call) -> Any:
                # Publishers: event_bus.publish(...) / publish_sync(...)
                full_name = _get_full_attr_name(node.func)
                if full_name and full_name.endswith(".publish") or (full_name and full_name.endswith(".publish_sync")):
                    event_name = None
                    payload_exprs: list[str] = []

                    # Expect: publish(event_type, *args)
                    if node.args:
                        event_name = _literal_or_name(node.args[0])
                    if event_name is None:
                        event_name = "<dynamic_event_name>"

                    # Payload exprs: remaining positional args (ignore kwargs keys, keep simple)
                    for a in node.args[1:]:
                        payload_exprs.append(_unparse_safe(a))

                    publishers.append(
                        PublisherInfo(
                            event_name=event_name,
                            publisher_file=str(file_path),
                            publisher_class=self.current_class,
                            publisher_method=self.current_func,
                            publisher_call_site_line=getattr(node, "lineno", -1),
                            payload_exprs=payload_exprs,
                        )
                    )

                # Subscribers: event_bus.subscribe(event_type, callback)
                if full_name and full_name.endswith(".subscribe"):
                    subscribed_event = None
                    callback_expr = None
                    if len(node.args) >= 1:
                        subscribed_event = _literal_or_name(node.args[0])
                    if subscribed_event is None:
                        subscribed_event = "<dynamic_subscribed_event>"

                    if len(node.args) >= 2:
                        callback_expr = node.args[1]

                    callback_name = "<callback>"
                    if isinstance(callback_expr, ast.Name):
                        callback_name = callback_expr.id
                    elif isinstance(callback_expr, ast.Attribute):
                        callback_name = callback_expr.attr
                    else:
                        callback_name = _unparse_safe(callback_expr) if callback_expr is not None else "<callback>"

                    subscribers.append(
                        SubscriberInfo(
                            subscribed_event=subscribed_event,
                            subscriber_file=str(file_path),
                            subscriber_class=self.current_class,
                            subscriber_method=self.current_func,
                            callback_name=callback_name,
                            callback_line=getattr(node, "lineno", -1),
                        )
                    )

                self.generic_visit(node)

        Visitor().visit(tree)

        return publishers, subscribers

