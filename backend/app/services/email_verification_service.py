import re
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Tuple, Dict, Any
import dns.resolver
import dns.exception
from sqlalchemy.orm import Session
from sqlalchemy import select, desc
from fastapi import HTTPException, status

from backend.app.models.person import Person
from backend.app.models.email_verification import EmailVerification
from backend.app.schemas.email import EmailVerificationResponse
from backend.app.pipeline.normalization import normalize_domain

VERIFICATION_CACHE_DAYS = 30


class EmailVerificationService:
    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def generate_candidate_emails(full_name: str, domain: str) -> List[str]:
        """Synthesize canonical B2B inferred email patterns."""
        clean_domain = normalize_domain(domain)
        parts = re.findall(r"[a-zA-Z]+", full_name.lower())
        if not parts:
            return [f"contact@{clean_domain}"]

        first = parts[0]
        last = parts[-1] if len(parts) > 1 else ""

        candidates = []
        if last:
            candidates.append(f"{first}.{last}@{clean_domain}")
            candidates.append(f"{first[0]}{last}@{clean_domain}")
            candidates.append(f"{first}@{clean_domain}")
        else:
            candidates.append(f"{first}@{clean_domain}")

        return candidates

    @staticmethod
    def lookup_domain_mx(domain: str) -> Tuple[bool, List[str]]:
        """
        Perform real DNS MX record resolution using dnspython.
        Returns (mx_valid, sorted_mx_hosts). Does NOT confirm an individual mailbox.
        """
        clean_domain = normalize_domain(domain)
        if not clean_domain or clean_domain.endswith(".example"):
            return False, []

        try:
            answers = dns.resolver.resolve(clean_domain, "MX", lifetime=3.0)
            mx_hosts = sorted(
                (str(rdata.exchange).rstrip(".") for rdata in answers),
                key=lambda h: h,
            )
            return len(mx_hosts) > 0, mx_hosts
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers, dns.exception.Timeout):
            return False, []
        except Exception:
            return False, []

    @classmethod
    def check_domain_mx(cls, domain: str) -> bool:
        """Boolean convenience wrapper around dnspython MX lookup."""
        valid, _ = cls.lookup_domain_mx(domain)
        return valid

    def verify_person_email(
        self,
        person_id: int,
        explicit_email: Optional[str] = None,
    ) -> EmailVerificationResponse:
        person = self.db.get(Person, person_id)
        if not person:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Person with id {person_id} not found",
            )

        company = person.company
        domain = company.normalized_domain if company else ""
        now = datetime.now(timezone.utc)
        freshness_cutoff = now - timedelta(days=VERIFICATION_CACHE_DAYS)
        explicit_clean = explicit_email.strip().lower() if explicit_email and explicit_email.strip() else None

        # 1. Check 30-day verification cache (normal checks ignore explicit-address audit records)
        if not explicit_clean:
            stmt_cache = (
                select(EmailVerification)
                .where(
                    EmailVerification.person_id == person_id,
                    EmailVerification.verified_at >= freshness_cutoff,
                )
                .order_by(desc(EmailVerification.verified_at))
            )
            for rec in self.db.scalars(stmt_cache).all():
                if (rec.provider_response or {}).get("explicit_address_only"):
                    continue
                return EmailVerificationResponse(
                    person_id=person.id,
                    email=rec.email,
                    email_status=rec.status,
                    mx_valid=rec.mx_valid,
                    provider=rec.provider,
                    is_cached=True,
                    verified_at=rec.verified_at,
                    details=rec.provider_response,
                )

        # 2. Determine target email candidate
        is_pattern_guess = False
        if explicit_clean:
            candidate_email = explicit_clean
        elif person.email:
            candidate_email = person.email.strip().lower()
        else:
            candidates = self.generate_candidate_emails(person.full_name, domain)
            candidate_email = candidates[0]
            is_pattern_guess = True

        # 3. Perform real dnspython MX Lookup
        email_domain = candidate_email.split("@")[-1] if "@" in candidate_email else domain
        mx_valid, mx_hosts = self.lookup_domain_mx(email_domain)

        # 4. Honest Compliance & Status Assignment:
        # MX check only proves the domain accepts mail — NEVER mark a guessed/unconfirmed mailbox as "verified".
        # Also NEVER overwrite person.email when the user supplied an explicit arbitrary email to test.
        provider = "dnspython-MX"
        if mx_valid:
            status_label = "inferred"
            provider_resp: Dict[str, Any] = {
                "status_note": "domain accepts mail, mailbox unconfirmed",
                "mx_records_found": True,
                "mx_hosts": mx_hosts[:5],
                "mailbox_confirmed": False,
                "pattern_guessed": is_pattern_guess,
                "explicit_address_only": bool(explicit_clean),
                "domain": email_domain,
            }
            if not explicit_clean:
                person.email = candidate_email
                person.email_status = "inferred"
        else:
            status_label = "unavailable"
            provider_resp = {
                "status_note": "no MX records found for domain",
                "mx_records_found": False,
                "mx_hosts": [],
                "mailbox_confirmed": False,
                "pattern_guessed": is_pattern_guess,
                "explicit_address_only": bool(explicit_clean),
                "domain": email_domain,
            }
            if not explicit_clean:
                person.email_status = "unavailable"

        # 5. Persist EmailVerification audit record
        verification_rec = EmailVerification(
            person_id=person.id,
            email=candidate_email,
            status=status_label,
            mx_valid=mx_valid,
            provider=provider,
            provider_response=provider_resp,
            verified_at=now,
        )
        self.db.add(verification_rec)
        self.db.commit()
        self.db.refresh(verification_rec)

        return EmailVerificationResponse(
            person_id=person.id,
            email=candidate_email,
            email_status=status_label,
            mx_valid=mx_valid,
            provider=provider,
            is_cached=False,
            verified_at=now,
            details=provider_resp,
        )
