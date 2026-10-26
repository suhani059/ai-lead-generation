import hashlib
import re
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import urlparse

from backend.app.schemas.scoring import ConfidenceBreakdown
from backend.app.pipeline.normalization import normalize_domain, classify_title


class ConfidenceScorer:
    """
    Explainable confidence heuristic for lead generation.
    Components:
    - Source Reliability (35%)
    - Title Match to Query Intent (25%)
    - Independent Source Corroboration (20%) [Immune to syndication copies]
    - Recency / Freshness (10%)
    - Conflict Penalty (-10% to -25%)
    """

    @staticmethod
    def _snippet_hash(snippet: str) -> str:
        """Hash normalized text to detect syndicated copies and duplicate releases."""
        norm_text = re.sub(r"\s+", " ", snippet.lower().strip())
        return hashlib.sha256(norm_text.encode("utf-8")).hexdigest()

    @staticmethod
    def _calculate_title_match(queried_role: str, lead_title: str) -> float:
        """Calculates semantic and keyword overlap between queried role and extracted title."""
        if not queried_role or not lead_title:
            return 0.5

        q_norm = queried_role.lower().strip()
        t_norm = lead_title.lower().strip()

        # Exact match
        if q_norm == t_norm or q_norm in t_norm:
            return 1.0

        # Role family & Seniority alignment
        _, q_family, q_seniority = classify_title(q_norm)
        _, t_family, t_seniority = classify_title(t_norm)

        family_aligned = q_family and t_family and q_family == t_family
        seniority_aligned = q_seniority and t_seniority and q_seniority == t_seniority

        if family_aligned and seniority_aligned:
            return 0.95
        if family_aligned:
            return 0.85

        # Keyword overlap
        q_words = set(re.findall(r"\w+", q_norm))
        t_words = set(re.findall(r"\w+", t_norm))
        common = q_words.intersection(t_words)

        if len(common) >= 2:
            return 0.80
        if len(common) == 1:
            return 0.60
        return 0.40

    @classmethod
    def calculate_score(
        cls,
        queried_role: str,
        lead_title: str,
        sources: List[dict],  # list of {"url": str, "reliability": float, "snippet": str, "observed_at": datetime}
        has_conflict: bool = False,
    ) -> ConfidenceBreakdown:
        if not sources:
            return ConfidenceBreakdown(
                overall_score=0.30,
                source_reliability=0.50,
                title_match_score=0.50,
                independent_sources_count=0,
                corroboration_score=0.20,
                recency_score=0.50,
                conflict_penalty=0.0,
                explanation="No source evidence attached; unverified lead.",
            )

        # 1. Independent Source Corroboration & De-duplication of copies
        # Distinct domain check AND distinct snippet check
        seen_domains = set()
        seen_snippet_hashes = set()
        independent_count = 0
        reliability_scores = []

        for s in sources:
            url = s.get("url", "")
            snippet = s.get("snippet", "")
            domain = normalize_domain(url)
            s_hash = cls._snippet_hash(snippet)

            # Rule: do not count copies of the same information as independent sources
            is_new_domain = domain and domain not in seen_domains
            is_new_snippet = s_hash not in seen_snippet_hashes

            if is_new_domain and is_new_snippet:
                seen_domains.add(domain)
                seen_snippet_hashes.add(s_hash)
                independent_count += 1
                reliability_scores.append(s.get("reliability", 0.8))
            elif is_new_domain and not is_new_snippet:
                # Same press release on different site: slight reliability credit, but NOT independent
                reliability_scores.append(s.get("reliability", 0.8) * 0.5)

        avg_reliability = (
            sum(reliability_scores) / len(reliability_scores) if reliability_scores else 0.70
        )

        # Corroboration score curve based on independent sources
        if independent_count >= 3:
            corroboration_score = 1.0
        elif independent_count == 2:
            corroboration_score = 0.85
        elif independent_count == 1:
            corroboration_score = 0.65
        else:
            corroboration_score = 0.30

        # 2. Title Match Score
        title_match_score = cls._calculate_title_match(queried_role, lead_title)

        # 3. Recency Score
        # Default to fresh if observed recently
        now = datetime.now(timezone.utc)
        most_recent_date = max(
            (s.get("observed_at", now) for s in sources),
            default=now,
        )
        if hasattr(most_recent_date, "tzinfo") and most_recent_date.tzinfo is None:
            most_recent_date = most_recent_date.replace(tzinfo=timezone.utc)

        days_old = (now - most_recent_date).days
        if days_old <= 30:
            recency_score = 1.0
        elif days_old <= 90:
            recency_score = 0.85
        elif days_old <= 365:
            recency_score = 0.70
        else:
            recency_score = 0.50

        # 4. Conflict Penalty
        conflict_penalty = 0.20 if has_conflict else 0.0

        # 5. Composite Heuristic Calculation
        raw_score = (
            (0.35 * avg_reliability)
            + (0.25 * title_match_score)
            + (0.20 * corroboration_score)
            + (0.10 * recency_score)
            - conflict_penalty
        )
        overall_score = max(0.10, min(1.0, round(raw_score, 2)))

        # Explanation formulation
        explanation = (
            f"Confidence heuristic: Source reliability {round(avg_reliability * 100)}%, "
            f"title alignment {round(title_match_score * 100)}%, "
            f"{independent_count} independent domain corroboration(s), "
            f"recency rating {round(recency_score * 100)}%"
        )
        if has_conflict:
            explanation += f", with a -{round(conflict_penalty * 100)}% penalty applied for title or employer ambiguity."

        return ConfidenceBreakdown(
            overall_score=overall_score,
            source_reliability=round(avg_reliability, 2),
            title_match_score=round(title_match_score, 2),
            independent_sources_count=independent_count,
            corroboration_score=round(corroboration_score, 2),
            recency_score=round(recency_score, 2),
            conflict_penalty=round(conflict_penalty, 2),
            explanation=explanation,
        )
