"""Registry for provider-independent integration adapters."""

from __future__ import annotations

from typing import Dict, List

from backend.core.exceptions import AdapterNotFoundError
from backend.integrations.base_adapter import BaseProviderAdapter


class AdapterRegistry:
    def __init__(self) -> None:
        self._adapters: Dict[str, BaseProviderAdapter] = {}

    def register(self, name: str, adapter: BaseProviderAdapter) -> None:
        self._adapters[name.strip().lower()] = adapter

    def get(self, name: str) -> BaseProviderAdapter:
        key = name.strip().lower()
        if key not in self._adapters:
            raise AdapterNotFoundError(f"Adapter '{name}' is not registered.")
        return self._adapters[key]

    def list_adapters(self) -> List[str]:
        return sorted(self._adapters.keys())
