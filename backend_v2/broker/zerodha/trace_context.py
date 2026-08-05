"""ContextVar-based trace ID propagation across async boundaries.

Usage::

    from backend_v2.broker.zerodha.trace_context import TraceContext

    # Set a trace ID (auto-generated if not provided)
    trace_id = TraceContext.set()

    # Get the current trace ID
    current_id = TraceContext.get()

    # Run a child task that inherits the context
    await TraceContext.propagate(child_coroutine())

    # Clear after request completes
    TraceContext.clear()
"""

from __future__ import annotations

import uuid
from contextvars import ContextVar
from typing import Awaitable, TypeVar

T = TypeVar("T")

_trace_id: ContextVar[str] = ContextVar("trace_id", default="")
_request_id: ContextVar[str] = ContextVar("request_id", default="")


class TraceContext:
    """Manage trace and request IDs via ``ContextVar`` for async-safe propagation."""

    # ------------------------------------------------------------------
    # Trace ID
    # ------------------------------------------------------------------

    @classmethod
    def set(cls, trace_id: str | None = None) -> str:
        """Set the current trace ID.

        Args:
            trace_id: Explicit trace ID, or ``None`` to auto-generate.

        Returns:
            The assigned trace ID.
        """
        tid = trace_id or cls.generate()
        _trace_id.set(tid)
        return tid

    @classmethod
    def get(cls) -> str:
        """Return the current trace ID, or ``""`` if unset."""
        return _trace_id.get()

    @classmethod
    def clear(cls) -> None:
        """Clear both trace and request IDs."""
        _trace_id.set("")
        _request_id.set("")

    # ------------------------------------------------------------------
    # Request ID
    # ------------------------------------------------------------------

    @classmethod
    def set_request_id(cls, request_id: str | None = None) -> str:
        """Set a request ID scoped to a single HTTP/event handling cycle.

        Args:
            request_id: Explicit request ID, or ``None`` to auto-generate.

        Returns:
            The assigned request ID.
        """
        rid = request_id or cls.generate()
        _request_id.set(rid)
        return rid

    @classmethod
    def get_request_id(cls) -> str:
        """Return the current request ID, or ``""`` if unset."""
        return _request_id.get()

    # ------------------------------------------------------------------
    # Propagation
    # ------------------------------------------------------------------

    @classmethod
    async def propagate(cls, awaitable: Awaitable[T]) -> T:
        """Run an awaitable within the current trace context.

        Child tasks created inside *awaitable* will inherit the same
        trace ID automatically via ``ContextVar`` copy semantics.
        """
        return await awaitable

    @classmethod
    def generate(cls) -> str:
        """Generate a unique trace/request ID."""
        return uuid.uuid4().hex[:16]
