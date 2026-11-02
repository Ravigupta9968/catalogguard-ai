import re
from typing import Tuple, Optional
from app.schemas import (
    ProductListingInput,
    AuditResult,
    AuditStatus,
    RoutingTier,
    ViolationDetail,
)

# Estimated average cost of 1 Tier-2 LLM call (for VP-level ROI metrics)
AVG_LLM_CALL_COST_USD = 0.0018

PROHIBITED_PATTERNS = [
    (
        r"\b(cures?\s+(cancer|diabetes|covid|asthma|arthritis)|100%\s+guaranteed\s+cure)\b",
        "PROHIBITED_MEDICAL_CLAIM",
        "CRITICAL",
        "Unsubstantiated medical cure claims are strictly prohibited.",
    ),
    (
        r"\b(\+91[\-\s]?\d{10}|whatsapp\s+me|call\s+directly|dm\s+for\s+order)\b",
        "OFF_PLATFORM_SOLICITATION",
        "CRITICAL",
        "Sharing phone numbers or redirecting buyers off-platform is banned.",
    ),
    (
        r"\b(first\s+copy|master\s+copy|replica|1:1\s+clone)\b",
        "COUNTERFEIT_KEYWORD",
        "CRITICAL",
        "Counterfeit or replica merchandise is strictly prohibited.",
    ),
]


def run_tier1_rule_engine(listing: ProductListingInput) -> Tuple[bool, Optional[AuditResult]]:
    """
    Returns (is_resolved, AuditResult).
    If is_resolved is True, pipeline stops here and saves LLM cost.
    If False, listing escalates to Tier 2 LLM Auditor.
    """
    violations = []
    combined_text = f"{listing.title} {listing.description}".lower()

    # 1. Pricing sanity check (Price > MRP or unrealistic >92% discount)
    if listing.price_inr > listing.mrp_inr:
        violations.append(
            ViolationDetail(
                rule_code="INVALID_PRICING_01",
                severity="HIGH",
                reason="Selling price cannot exceed Maximum Retail Price (MRP).",
                offending_text=f"Price: {listing.price_inr}, MRP: {listing.mrp_inr}",
            )
        )
    elif (listing.mrp_inr - listing.price_inr) / listing.mrp_inr > 0.92:
        violations.append(
            ViolationDetail(
                rule_code="PREDATORY_DISCOUNT_02",
                severity="MEDIUM",
                reason="Discount exceeds 92% threshold; requires manual price verification.",
                offending_text=f"MRP {listing.mrp_inr} vs Price {listing.price_inr}",
            )
        )

    # 2. Regex policy checks
    for pattern, code, severity, reason in PROHIBITED_PATTERNS:
        match = re.search(pattern, combined_text, flags=re.IGNORECASE)
        if match:
            violations.append(
                ViolationDetail(
                    rule_code=code,
                    severity=severity,
                    reason=reason,
                    offending_text=match.group(0),
                )
            )

    # Decide if Tier 1 can deterministically resolve this listing
    if violations:
        has_critical = any(v.severity == "CRITICAL" for v in violations)
        status = AuditStatus.BLOCKED if has_critical else AuditStatus.NEEDS_FIX

        return True, AuditResult(
            sku_id=listing.sku_id,
            status=status,
            routed_via=RoutingTier.TIER_1_RULE_ENGINE,
            confidence_score=1.0,
            violations=violations,
            estimated_cost_usd=0.0,
            cost_saved_usd=AVG_LLM_CALL_COST_USD,
        )

    # No obvious rule violated -> Escalate to Tier 2 LLM for nuanced semantic audit
    return False, None