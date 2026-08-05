"""Simple failure injector to monkeypatch methods during tests."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any, Callable


class FailureInjector:
    _backups: dict[tuple[str, str], Any] = {}

    @classmethod
    def inject(cls, service: str, method: str, *, return_value: Any = None, side_effect: Callable | Exception | None = None) -> None:
        """Replace `service.method` with a stub that returns `return_value` or raises `side_effect`.

        `service` is the attribute name present on the registry object (not module path).
        """
        from backend_v2.core.registry import ServiceRegistry

        registry = ServiceRegistry()
        obj = registry.get(service)
        if obj is None:
            raise RuntimeError(f"Service not found: {service}")

        key = (service, method)
        if key in cls._backups:
            # already injected
            return

        original = getattr(obj, method, None)
        cls._backups[key] = (obj, method, original)

        def _stub(*a, **kw):
            if side_effect is not None:
                if isinstance(side_effect, Exception):
                    raise side_effect
                return side_effect(*a, **kw)
            return return_value

        setattr(obj, method, _stub)

    @classmethod
    def restore(cls) -> None:
        for (service, method), (obj, method_name, original) in list(cls._backups.items()):
            if original is None:
                try:
                    delattr(obj, method_name)
                except Exception:
                    pass
            else:
                setattr(obj, method_name, original)
            del cls._backups[(service, method)]
