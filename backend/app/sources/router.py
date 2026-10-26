from typing import Dict, List
from backend.app.sources.base import BaseSourceAdapter
from backend.app.sources.india_adapter import IndiaSourceAdapter
from backend.app.sources.global_adapter import GlobalSourceAdapter


class CountryRouter:
    """
    Registry and router mapping target country to appropriate public source adapters.
    Version 1 supports 'India' and 'Global'.
    """

    def __init__(self):
        self._registry: Dict[str, List[BaseSourceAdapter]] = {}
        self._register_default_adapters()

    def _register_default_adapters(self) -> None:
        india_adapter = IndiaSourceAdapter()
        global_adapter = GlobalSourceAdapter()

        self._registry["India"] = [india_adapter]
        self._registry["Global"] = [global_adapter, india_adapter]

    def register_adapter(self, country: str, adapter: BaseSourceAdapter) -> None:
        if country not in self._registry:
            self._registry[country] = []
        self._registry[country].append(adapter)

    def get_adapters(self, country: str) -> List[BaseSourceAdapter]:
        normalized_country = country.strip().title() if country else "Global"
        adapters = self._registry.get(normalized_country)
        if not adapters:
            # Fallback to Global if country has no dedicated regional adapter
            adapters = self._registry.get("Global", [])
        return adapters
