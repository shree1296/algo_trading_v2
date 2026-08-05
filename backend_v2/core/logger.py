"""Logging helpers for backend_v2."""

import logging


def get_logger(name: str | None = None) -> logging.Logger:
    """Create or retrieve a logger configured for backend_v2."""
    logger = logging.getLogger(name or "backend_v2")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s [%(name)s] %(message)s"))
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False
    return logger
