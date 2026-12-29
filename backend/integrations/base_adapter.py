"""Abstract integration adapter contract for future external API providers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class AdapterConfig:
    provider_name: str
    timeout_sec: int = 30
    max_retries: int = 3
    rate_limit_per_min: int = 60


class BaseProviderAdapter(ABC):
    """Interface implemented by any external SEO/AI/Google API adapter."""

    def __init__(self, config: AdapterConfig) -> None:
        self.config = config

    @abstractmethod
    def fetch_metrics(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Fetch raw metrics from the provider without altering source values."""


class MockSEOAdapter(BaseProviderAdapter):
    """Deterministic mock adapter for local testing and integration contracts."""

    def fetch_metrics(self, params: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "provider": self.config.provider_name,
            "mode": "mock",
            "params": dict(params),
            "metrics": {},
        }
