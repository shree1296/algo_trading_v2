"""Application entrypoint for backend_v2."""

from .core.application import create_app

app = create_app()

__all__ = ["app"]
