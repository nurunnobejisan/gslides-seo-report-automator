"""Domain-specific exception hierarchy."""


class AutomatorError(Exception):
    """Base error for all backend operations."""


class ValidationGateError(AutomatorError):
    """Raised when critical validation errors block report generation."""


class SecurityError(AutomatorError):
    """Raised on unsafe file uploads, URLs, or SSRF attempts."""


class AdapterNotFoundError(AutomatorError):
    """Raised when a requested integration adapter is not registered."""
