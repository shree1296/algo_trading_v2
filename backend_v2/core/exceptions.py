"""Custom exceptions for backend_v2."""


class BackendV2Error(Exception):
    """Base exception for backend_v2 errors."""


class ConfigurationError(BackendV2Error):
    """Raised when configuration is missing or invalid."""


class DependencyError(BackendV2Error):
    """Raised when required runtime dependencies are missing."""


class Layer0Error(BackendV2Error):
    """Raised when Layer 0 infrastructure validation fails."""
