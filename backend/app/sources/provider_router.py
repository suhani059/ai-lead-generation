import logging
from typing import List, Tuple, Dict, Optional
from sqlalchemy.orm import Session

from backend.app.schemas.query import ParsedQuery
from backend.app.schemas.provider import ProviderQuota
from backend.app.sources.base import BaseSourceAdapter, DiscoveredLead
from backend.app.sources.hunter_adapter import HunterSourceAdapter
from backend.app.sources.apollo_adapter import ApolloSourceAdapter
from backend.app.sources.india_adapter import IndiaSourceAdapter
from backend.app.sources.global_adapter import GlobalSourceAdapter
from backend.app.services.provider_quota_service import ProviderQuotaService

logger = logging.getLogger(__name__)


class ProviderFallbackRouter:
    """
    Orchestrates B2B lead discovery across API providers in strict priority order:
      1. Hunter.io (Primary)
      2. Apollo.io (Secondary failover)
      3. Fictional Demo Directory (Offline fallback only when live providers are unconfigured/exhausted)

    Syncs quota state with ProviderQuotaService so exhausted providers stay locked across requests.
    """

    def __init__(
        self,
        db: Optional[Session] = None,
        hunter_adapter: Optional[HunterSourceAdapter] = None,
        apollo_adapter: Optional[ApolloSourceAdapter] = None,
    ):
        self.db = db
        self.quota_service = ProviderQuotaService(db) if db is not None else None
        self.hunter = hunter_adapter or HunterSourceAdapter()
        self.apollo = apollo_adapter or ApolloSourceAdapter()
        self.india_adapter = IndiaSourceAdapter()
        self.global_adapter = GlobalSourceAdapter()

    def _sync_quota(self, adapter: BaseSourceAdapter) -> None:
        if self.quota_service is not None and hasattr(adapter, "quota"):
            self.quota_service.get_or_sync(adapter.quota)

    def _save_quota(self, adapter: BaseSourceAdapter) -> None:
        if self.quota_service is not None and hasattr(adapter, "quota"):
            self.quota_service.save(adapter.quota)

    def get_provider_quotas(self) -> Dict[str, ProviderQuota]:
        """Return persisted quota status of all configured commercial providers."""
        self._sync_quota(self.hunter)
        self._sync_quota(self.apollo)
        return {
            "hunter": self.hunter.quota,
            "apollo": self.apollo.quota,
        }

    def discover(self, query: ParsedQuery) -> Tuple[List[DiscoveredLead], str]:
        """
        Executes discovery following the fallback chain:
          Hunter -> Apollo -> Fictional Demo Directories.
        Syncs and persists provider exhaustion across requests.
        """
        commercial_providers: List[BaseSourceAdapter] = [self.hunter, self.apollo]

        for adapter in commercial_providers:
            self._sync_quota(adapter)
            if not adapter.quota.can_call:
                logger.info("Skipping %s: quota exhausted or inactive", adapter.name)
                continue

            logger.info("Dispatching lead discovery to %s", adapter.name)
            leads = adapter.discover(query)
            self._save_quota(adapter)

            if leads:
                return leads, adapter.name

            if adapter.quota.is_exhausted:
                logger.warning("%s quota exhausted; moving to next eligible provider.", adapter.name)

        # Offline demo fallback (clearly labelled fictional data, never marked verified)
        logger.info("Using clearly labelled fictional demo fallback directories.")
        if query.country == "India":
            batch = self.india_adapter.discover(query)
        else:
            batch = self.global_adapter.discover(query)

        return batch, "Fictional Demo Fallback (No Live API Leads)"
