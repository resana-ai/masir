"""
Iranian accessibility metadata auditor and domestic alternative resolver.

Complies with Constitution Principle III:
- 100% of catalog resources maintain verified accessibility labels:
  - 'direct': Freely and directly accessible from Iranian IP addresses.
  - 'limited': Filtered, geo-blocked, or requires special network configurations.
  - 'fx_payment': Requires international foreign exchange payment (Visa, Mastercard, PayPal).
- Provides domestic and direct alternatives whenever a resource is restricted.
"""

from dataclasses import dataclass
from typing import Any, ClassVar
from urllib.parse import urlparse
from uuid import UUID


@dataclass
class AccessibilityProfile:
    """Accessibility classification result for a learning resource."""

    access_label: str  # "direct", "limited", "fx_payment"
    is_domestic: bool
    domain: str
    rationale: str
    needs_alternative: bool


class IranianAccessibilityAuditor:
    """
    Audits resource accessibility from Iranian networks and resolves accessible alternatives.
    """

    # Domains known to be blocked, filtered, or sanctions-restricted from Iranian IPs
    RESTRICTED_DOMAINS: ClassVar[set[str]] = {
        "youtube.com",
        "youtu.be",
        "coursera.org",
        "udacity.com",
        "edx.org",
        "pluralsight.com",
        "linkedin.com",
        "medium.com",
        "docker.com",
        "hub.docker.com",
        "cloud.google.com",
    }

    # High-quality Iranian domestic platforms & direct documentation
    DIRECT_DOMAINS: ClassVar[set[str]] = {
        "maktabkhooneh.org",
        "faradars.org",
        "quera.org",
        "quera.ir",
        "roocket.ir",
        "sokanacademy.com",
        "git.ir",
        "developer.mozilla.org",
        "docs.python.org",
        "github.com",
        "w3schools.com",
        "freecodecamp.org",
        "tutorialspoint.com",
    }

    def extract_domain(self, url: str) -> str:
        """Extract clean lowercased domain from URL."""
        if not url:
            return ""
        try:
            parsed = urlparse(url if "://" in url else f"https://{url}")
            domain = parsed.netloc.lower()
            if domain.startswith("www."):
                domain = domain[4:]
        except ValueError:
            return ""
        return domain

    def audit_url(
        self,
        url: str,
        is_free: bool = True,
        price_usd: float | None = None,
    ) -> AccessibilityProfile:
        """
        Audit a URL and classify its Iran accessibility metadata.
        """
        domain = self.extract_domain(url)

        # 1. Check for foreign currency barrier
        if (price_usd is not None and price_usd > 0) or (not is_free and domain in {"udemy.com", "pluralsight.com"}):
            return AccessibilityProfile(
                access_label="fx_payment",
                is_domestic=False,
                domain=domain,
                rationale="Requires foreign exchange payment method (Visa/Mastercard/PayPal)",
                needs_alternative=True,
            )

        # 2. Check for Iranian domestic domains (.ir or verified Iranian portals)
        is_domestic = domain.endswith(".ir") or domain in {
            "maktabkhooneh.org",
            "faradars.org",
            "roocket.ir",
            "sokanacademy.com",
            "git.ir",
            "quera.org",
        }

        # 3. Check for restricted/filtered domains
        for restricted in self.RESTRICTED_DOMAINS:
            if domain == restricted or domain.endswith(f".{restricted}"):
                return AccessibilityProfile(
                    access_label="limited",
                    is_domestic=False,
                    domain=domain,
                    rationale="Filtered or restricted from Iranian IPs without proxy/tunneling",
                    needs_alternative=True,
                )

        # 4. Direct access (domestic platforms or open global docs)
        return AccessibilityProfile(
            access_label="direct",
            is_domestic=is_domestic,
            domain=domain,
            rationale="Directly accessible from Iranian IP addresses",
            needs_alternative=False,
        )

    def resolve_accessible_alternatives(
        self,
        target_resource_id: UUID,
        skill_id: UUID,
        catalog_resources: list[dict[str, Any]],
        max_alternatives: int = 3,
    ) -> list[dict[str, Any]]:
        """
        Find direct, accessible alternative resources for the same skill.
        Prioritizes Persian domestic resources first, then open direct resources.
        """
        candidates = []

        for res in catalog_resources:
            # Skip the target resource itself
            if res.get("id") == target_resource_id:
                continue

            # Check if covers the same skill
            res_skills = res.get("skill_ids", [])
            if skill_id not in res_skills:
                continue

            # Must be active and directly accessible
            if res.get("status") != "active":
                continue
            if res.get("access_label") != "direct":
                continue

            candidates.append(res)

        # Sort: Persian first, then by quality_score descending
        def sort_key(r: dict[str, Any]) -> tuple[int, float]:
            lang_priority = 0 if r.get("language") == "fa" else 1
            quality = r.get("quality_score", 3.0)
            return (lang_priority, -quality)

        candidates.sort(key=sort_key)
        return candidates[:max_alternatives]
