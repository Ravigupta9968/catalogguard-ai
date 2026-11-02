import os
from typing import List, Optional
from pydantic import BaseModel, Field
from groq import AsyncGroq, NotFoundError
from app.schemas import (
    ProductListingInput,
    AuditResult,
    AuditStatus,
    RoutingTier,
    ViolationDetail,
)

client = AsyncGroq(api_key=os.getenv("GROQ_API_KEY"))

# Primary + Fallback active Groq models (prevents 404 model deprecation crashes)
PRIMARY_MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
FALLBACK_MODELS = [
    PRIMARY_MODEL,
    "llama-3.1-8b-instant",
    "meta-llama/llama-4-scout-17b-16e-instruct"
]


class LLMAuditPayload(BaseModel):
    status: AuditStatus
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    violations: List[ViolationDetail] = Field(default_factory=list)
    suggested_title: Optional[str] = None
    suggested_description: Optional[str] = None


SYSTEM_PROMPT = """
You are a Senior E-Commerce Trust & Safety Compliance Auditor.
Audit the given product listing against marketplace policies:
1. Category Mismatch: Title/description must genuinely belong to the declared category (flag accessory-stuffing or wrong category).
2. Exaggerated/Unverified Claims: Flag superlatives like "World's #1", "Doctor certified", or misleading warranty promises unless backed by brand context.
3. Keyword Stuffing: Flag titles stuffed with unrelated brand names or spam tags.

Rules:
- If completely compliant -> status = "APPROVED", violations = [].
- If fixable (exaggerated claims, keyword stuffing, minor category mismatch) -> status = "NEEDS_FIX" and provide clean, high-converting, policy-compliant `suggested_title` and `suggested_description`.
- If severe deception or hazardous item -> status = "BLOCKED".

Respond strictly in valid JSON matching this schema:
{
  "status": "APPROVED" | "NEEDS_FIX" | "BLOCKED",
  "confidence_score": float (0.0 to 1.0),
  "violations": [{"rule_code": str, "severity": "CRITICAL"|"HIGH"|"MEDIUM"|"LOW", "reason": str, "offending_text": str|null}],
  "suggested_title": str | null,
  "suggested_description": str | null
}
"""


async def run_tier2_llm_auditor(listing: ProductListingInput) -> AuditResult:
    user_payload = listing.model_dump_json(indent=2)
    completion = None
    last_error = None

    # Deduplicate while preserving priority order
    models_to_try = list(dict.fromkeys(FALLBACK_MODELS))

    for model_name in models_to_try:
        try:
            completion = await client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Audit this listing:\n{user_payload}"},
                ],
                temperature=0.1,
                response_format={"type": "json_object"},
            )
            break
        except NotFoundError as e:
            last_error = e
            continue

    if completion is None:
        raise RuntimeError(f"All configured Groq models failed with 404: {last_error}")

    raw_json = completion.choices[0].message.content
    parsed = LLMAuditPayload.model_validate_json(raw_json)

    usage = completion.usage
    input_cost = (usage.prompt_tokens / 1_000_000) * 0.05
    output_cost = (usage.completion_tokens / 1_000_000) * 0.08
    total_cost = round(input_cost + output_cost, 6)

    return AuditResult(
        sku_id=listing.sku_id,
        status=parsed.status,
        routed_via=RoutingTier.TIER_2_LLM_AUDITOR,
        confidence_score=parsed.confidence_score,
        violations=parsed.violations,
        suggested_title=parsed.suggested_title,
        suggested_description=parsed.suggested_description,
        estimated_cost_usd=total_cost,
        cost_saved_usd=0.0,
    )