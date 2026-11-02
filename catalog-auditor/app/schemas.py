from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class AuditStatus(str, Enum):
    APPROVED = "APPROVED"
    NEEDS_FIX = "NEEDS_FIX"
    BLOCKED = "BLOCKED"


class RoutingTier(str, Enum):
    TIER_1_RULE_ENGINE = "TIER_1_RULE_ENGINE"
    TIER_2_LLM_AUDITOR = "TIER_2_LLM_AUDITOR"


class ProductListingInput(BaseModel):
    sku_id: str = Field(..., example="SKU-98412")
    title: str = Field(..., min_length=5, max_length=200)
    description: str = Field(..., min_length=10, max_length=3000)
    category: str = Field(..., example="Health & Supplements")
    price_inr: float = Field(..., gt=0)
    mrp_inr: float = Field(..., gt=0)
    brand: Optional[str] = None


class ViolationDetail(BaseModel):
    rule_code: str = Field(..., description="Short machine-readable code e.g. MED_CLAIM_01")
    severity: str = Field(..., pattern="^(CRITICAL|HIGH|MEDIUM|LOW)$")
    reason: str = Field(..., description="Clear explanation of why this violates policy")
    offending_text: Optional[str] = Field(None, description="Exact snippet causing violation")


class AuditResult(BaseModel):
    sku_id: str
    status: AuditStatus
    routed_via: RoutingTier
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    violations: List[ViolationDetail] = Field(default_factory=list)
    suggested_title: Optional[str] = Field(
        None, description="Policy-compliant rewritten title if status is NEEDS_FIX"
    )
    suggested_description: Optional[str] = Field(
        None, description="Policy-compliant rewritten description if status is NEEDS_FIX"
    )
    latency_ms: float = 0.0
    estimated_cost_usd: float = 0.0
    cost_saved_usd: float = 0.0