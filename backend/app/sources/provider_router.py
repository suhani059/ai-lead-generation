import logging
from typing import List, Tuple, Dict, Any
from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.sources.hunter_adapter import HunterSourceAdapter
from backend.app.sources.apollo_adapter import ApolloSourceAdapter
from backend.app.sources.india_adapter import IndiaSourceAdapter
from backend.app.sources.global_adapter import GlobalSourceAdapter

logger = logging.getLogger(__name__)


class ProviderFallbackRouter:
    """
    Orchestrates B2B lead discovery across API providers in strict priority order:
      1. Hunter.io (Primary)
      2. Apollo.io (Secondary failover)
      3. Permitted Public Directories (Tertiary graceful fallback)
    Guarantees: Never calls exhausted providers.
    """

    def __init__(
        self,
        hunter_adapter: HunterSourceAdapter = None,
        apollo_adapter: ApolloSourceAdapter = None,
    ):
        self.hunter = hunter_adapter or HunterSourceAdapter()
        self.apollo = apollo_adapter or ApolloSourceAdapter()
        self.india_adapter = IndiaSourceAdapter()
        self.global_adapter = GlobalSourceAdapter()

    def get_provider_quotas(self) -> Dict[str, ProviderQuota]:
        """Return real-time quota status of all configured commercial providers."""
        return {
            "hunter": self.hunter.quota,
            "apollo": self.apollo.quota,
        }

    def discover(self, query: ParsedQuery) -> Tuple[List[DiscoveredLead], str]:
        """
        Executes discovery following the fallback chain:
          Hunter -> Apollo -> Public Corporate Directories.
        Returns tuple of (discovered_leads, active_provider_name).
        """
        # 1. Attempt Primary Provider: Hunter.io
        if self.hunter.quota.can_call:
            logger.info("Dispatching lead discovery to Primary Provider: Hunter.io")
            leads = self.hunter.discover(query)
            if leads:
                return leads, self.hunter.name
            # If Hunter is now exhausted or returned 0, log and fall through
            if self.hunter.quota.is_exhausted:
                logger.warning("Hunter.io quota exhausted. Falling back to Apollo.io...")

        # 2. Attempt Secondary Provider: Apollo.io
        if self.apollo.quota.can_call:
            logger.info("Dispatching lead discovery to Secondary Provider: Apollo.io")
            leads = self.apollo.discover(query)
            if leads:
                return leads, self.apollo.name
            if self.apollo.quota.is_exhausted:
                logger.warning("Apollo.io quota exhausted. Falling back to public directories...")

        # 3. Tertiary Fallback: Permitted Public Corporate Directories
        logger.info("Using permitted public corporate directories as fallback.")
        if query.country == "India":
            batch = self.india_adapter.discover(query)
        else:
            batch = self.global_adapter.discover(query)

        active_provider = "Public Open Corporate Directories (Fallback)"
        return batch, active_provider
