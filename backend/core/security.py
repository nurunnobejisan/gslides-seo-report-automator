"""Security helpers: URL validation, SSRF blocking, filename & secret redaction."""

from __future__ import annotations

import ipaddress
import re
from pathlib import Path
from urllib.parse import urlparse

from backend.core.exceptions import SecurityError

_SECRET_PATTERN = re.compile(
    r"(api[_-]?key|token|secret|password|authorization)\s*[:=]\s*['\"]?[^\s'\",}]+",
    re.IGNORECASE,
)


def validate_external_url(url: str) -> str:
    """Validate URL scheme and block obvious SSRF/loopback targets."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https"):
        raise SecurityError(f"Unsupported URL scheme: '{parsed.scheme}'")
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        raise SecurityError(f"Blocked loopback/empty host: '{host}'")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise SecurityError(f"Blocked non-public IP address: '{host}'")
    except ValueError:
        pass  # Hostname, not raw IP
    return url.strip()


def validate_upload_filename(filename: str, allowed_extensions: tuple[str, ...]) -> str:
    """Sanitize filename and enforce allowed extension list."""
    safe_name = Path(filename or "").name
    if not safe_name:
        raise SecurityError("Empty upload filename.")
    ext = Path(safe_name).suffix.lower()
    if ext not in allowed_extensions:
        raise SecurityError(f"Disallowed file extension '{ext}'. Allowed: {allowed_extensions}")
    return safe_name


def redact_secrets(text: str) -> str:
    """Redact common credential patterns from log messages."""
    return _SECRET_PATTERN.sub(r"\1=[REDACTED]", text or "")
