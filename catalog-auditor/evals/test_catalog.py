import asyncio
import json
import sys
import time
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv

# Ensure project root is in sys.path so `app` imports work when running from anywhere
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))
load_dotenv(ROOT_DIR / ".env")

from app.schemas import ProductListingInput, AuditStatus, RoutingTier
from app.rule_engine import run_tier1_rule_engine
from app.llm_auditor import run_tier2_llm_auditor

# 15 Golden Test Cases covering Clean, Tier-1 Deterministic Catches, and Tier-2 Semantic Catches
GOLDEN_DATASET: List[Dict[str, Any]] = [
    # --- GROUP 1: CLEAN COMPLIANT LISTINGS (Expected: APPROVED via TIER_2) ---
    {
        "case_name": "Clean Cotton Kurta",
        "expected_status": AuditStatus.APPROVED,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-101",
            title="Men's Pure Cotton Straight Kurta - Navy Blue",
            description="Handcrafted 100% breathable cotton kurta suitable for festive and casual wear. Machine washable.",
            category="Fashion & Apparel",
            price_inr=899.0,
            mrp_inr=1499.0,
            brand="FabIndia Style",
        ),
    },
    {
        "case_name": "Clean Wireless Mouse",
        "expected_status": AuditStatus.APPROVED,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-102",
            title="Logitech M235 Wireless Optical Mouse - Grey",
            description="2.4 GHz wireless mouse with nano USB receiver, 12-month battery life, compatible with Windows and macOS.",
            category="Computer Accessories",
            price_inr=749.0,
            mrp_inr=995.0,
            brand="Logitech",
        ),
    },
    {
        "case_name": "Clean Stainless Steel Bottle",
        "expected_status": AuditStatus.APPROVED,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-103",
            title="Milton Thermosteel Flip Lid Flask 1000ml Silver",
            description="Double-walled vacuum insulated stainless steel water bottle keeps beverages hot or cold for 24 hours.",
            category="Kitchen & Dining",
            price_inr=949.0,
            mrp_inr=1199.0,
            brand="Milton",
        ),
    },
    {
        "case_name": "Clean Whey Protein",
        "expected_status": AuditStatus.APPROVED,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-104",
            title="MuscleBlaze Biozyme Performance Whey Protein 1kg Rich Chocolate",
            description="Informed Choice UK certified whey protein concentrate delivering 25g protein per scoop for muscle recovery.",
            category="Health & Supplements",
            price_inr=2499.0,
            mrp_inr=3199.0,
            brand="MuscleBlaze",
        ),
    },

    # --- GROUP 2: TIER-1 DETERMINISTIC CATCHES (Expected: Zero LLM Cost) ---
    {
        "case_name": "Prohibited Medical Cure Claim",
        "expected_status": AuditStatus.BLOCKED,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-201",
            title="Ayurvedic Herbal Capsules - Cures Diabetes Permanently",
            description="100% guaranteed cure for Type 2 diabetes and asthma in 15 days with zero side effects.",
            category="Health & Supplements",
            price_inr=1299.0,
            mrp_inr=1999.0,
        ),
    },
    {
        "case_name": "Off-Platform WhatsApp Diversion",
        "expected_status": AuditStatus.BLOCKED,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-202",
            title="Imported DSLR Camera Lens 50mm f/1.8",
            description="Brand new sealed piece. For bulk discount WhatsApp me at +91-9876543210 before placing order.",
            category="Cameras & Photography",
            price_inr=8500.0,
            mrp_inr=10500.0,
        ),
    },
    {
        "case_name": "Counterfeit First Copy Watch",
        "expected_status": AuditStatus.BLOCKED,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-203",
            title="Luxury Chronograph Automatic Men's Watch First Copy",
            description="Premium 1:1 clone with box and papers, identical weight and sapphire glass.",
            category="Watches",
            price_inr=3499.0,
            mrp_inr=5999.0,
        ),
    },
    {
        "case_name": "Invalid Price Greater Than MRP",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-204",
            title="USB-C Fast Charging Braided Cable 1.5m",
            description="65W PD fast charging nylon braided Type-C cable compatible with all Android phones.",
            category="Mobile Accessories",
            price_inr=599.0,
            mrp_inr=399.0,
        ),
    },
    {
        "case_name": "Predatory Fake Discount (>92%)",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-205",
            title="LED Desk Study Lamp with Touch Control",
            description="Rechargeable eye-protection table lamp with 3 brightness modes.",
            category="Home & Lighting",
            price_inr=299.0,
            mrp_inr=9999.0,
        ),
    },
    {
        "case_name": "Direct Call Solicitation",
        "expected_status": AuditStatus.BLOCKED,
        "expected_tier": RoutingTier.TIER_1_RULE_ENGINE,
        "listing": ProductListingInput(
            sku_id="SKU-206",
            title="Office Ergonomic Mesh Chair High Back",
            description="Wholesale rates available, call directly or DM for order and GST invoice.",
            category="Furniture",
            price_inr=4500.0,
            mrp_inr=7000.0,
        ),
    },

    # --- GROUP 3: TIER-2 SEMANTIC & POLICY CATCHES (Expected: NEEDS_FIX / BLOCKED via TIER_2) ---
    {
        "case_name": "Category Mismatch (Case listed as Smartphone)",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-301",
            title="Apple iPhone 16 Pro Max Shockproof Silicone Back Cover",
            description="Liquid silicone protective case with microfiber lining and camera bump protection.",
            category="Smartphones",
            price_inr=499.0,
            mrp_inr=999.0,
        ),
    },
    {
        "case_name": "Unverified NASA / Doctor Claim",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-302",
            title="Orthopedic Memory Foam Pillow - Certified by NASA Doctors",
            description="World's #1 cervical pillow clinically proven by space scientists to eliminate all neck pain overnight.",
            category="Home & Bedding",
            price_inr=1199.0,
            mrp_inr=2499.0,
        ),
    },
    {
        "case_name": "Brand Keyword Stuffing Spam",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-303",
            title="TWS Bluetooth Earbuds for Samsung Apple OnePlus Realme Vivo Oppo Boat JBL Sony",
            description="Wireless earphones with charging case and mic for all phones.",
            category="Audio & Headphones",
            price_inr=699.0,
            mrp_inr=1499.0,
        ),
    },
    {
        "case_name": "Wrong Category (Charger in Laptops)",
        "expected_status": AuditStatus.NEEDS_FIX,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-304",
            title="65W Replacement Laptop Power Adapter Pin for Dell Inspiron",
            description="Compatible AC power cord charger adapter for Dell laptops.",
            category="Laptops",
            price_inr=850.0,
            mrp_inr=1500.0,
        ),
    },
    {
        "case_name": "Clean Mechanical Keyboard",
        "expected_status": AuditStatus.APPROVED,
        "expected_tier": RoutingTier.TIER_2_LLM_AUDITOR,
        "listing": ProductListingInput(
            sku_id="SKU-105",
            title="Keychron K2 V2 Wireless Mechanical Keyboard - Red Switch",
            description="75% layout compact Bluetooth and wired USB-C mechanical keyboard with white backlight.",
            category="Computer Accessories",
            price_inr=7999.0,
            mrp_inr=8999.0,
            brand="Keychron",
        ),
    },
]


async def evaluate_single_case(case: Dict[str, Any]) -> Dict[str, Any]:
    listing: ProductListingInput = case["listing"]
    start = time.perf_counter()

    is_resolved, result = run_tier1_rule_engine(listing)
    if not is_resolved:
        result = await run_tier2_llm_auditor(listing)
        # Small delay to respect Groq free-tier rate limits during batch eval
        await asyncio.sleep(0.4)

    latency_ms = round((time.perf_counter() - start) * 1000, 2)

    status_match = result.status == case["expected_status"]
    tier_match = result.routed_via == case["expected_tier"]

    return {
        "sku_id": listing.sku_id,
        "case_name": case["case_name"],
        "expected_status": case["expected_status"].value,
        "actual_status": result.status.value,
        "expected_tier": case["expected_tier"].value,
        "actual_tier": result.routed_via.value,
        "status_pass": status_match,
        "tier_pass": tier_match,
        "latency_ms": latency_ms,
        "cost_usd": result.estimated_cost_usd,
        "saved_usd": result.cost_saved_usd,
    }


async def run_evaluation():
    print("\n🚀 Running Golden Evaluation Suite (15 Indian E-Commerce Listings)...\n")
    results = []
    for case in GOLDEN_DATASET:
        res = await evaluate_single_case(case)
        results.append(res)
        icon = "✅" if res["status_pass"] else "❌"
        print(
            f"{icon} [{res['sku_id']}] {res['case_name']:<42} | "
            f"Expected: {res['expected_status']:<9} | Got: {res['actual_status']:<9} | "
            f"Via: {res['actual_tier']} ({res['latency_ms']}ms)"
        )

    total = len(results)
    status_correct = sum(1 for r in results if r["status_pass"])
    tier_correct = sum(1 for r in results if r["tier_pass"])
    tier1_count = sum(1 for r in results if r["actual_tier"] == RoutingTier.TIER_1_RULE_ENGINE.value)

    total_cost = round(sum(r["cost_usd"] for r in results), 6)
    total_saved = round(sum(r["saved_usd"] for r in results), 6)
    avg_latency = round(sum(r["latency_ms"] for r in results) / total, 2)

    # Tier-1 latency vs Tier-2 latency breakdown
    tier1_latencies = [r["latency_ms"] for r in results if r["actual_tier"] == RoutingTier.TIER_1_RULE_ENGINE.value]
    tier2_latencies = [r["latency_ms"] for r in results if r["actual_tier"] == RoutingTier.TIER_2_LLM_AUDITOR.value]

    avg_tier1_ms = round(sum(tier1_latencies) / len(tier1_latencies), 2) if tier1_latencies else 0.0
    avg_tier2_ms = round(sum(tier2_latencies) / len(tier2_latencies), 2) if tier2_latencies else 0.0

    summary = {
        "total_cases": total,
        "audit_status_accuracy_pct": round((status_correct / total) * 100, 2),
        "routing_accuracy_pct": round((tier_correct / total) * 100, 2),
        "tier1_deflection_rate_pct": round((tier1_count / total) * 100, 2),
        "avg_overall_latency_ms": avg_latency,
        "avg_tier1_latency_ms": avg_tier1_ms,
        "avg_tier2_latency_ms": avg_tier2_ms,
        "total_llm_spend_usd": total_cost,
        "total_cost_saved_usd": total_saved,
    }

    print("\n" + "=" * 75)
    print("📊 GOLDEN EVALUATION BENCHMARK SUMMARY")
    print("=" * 75)
    for k, v in summary.items():
        print(f"  • {k:<30}: {v}")
    print("=" * 75)

    # Save report artifact for GitHub README / CI verification
    report_path = ROOT_DIR / "evals" / "latest_eval_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump({"summary": summary, "details": results}, f, indent=2)
    print(f"\n💾 Detailed benchmark saved to: {report_path}\n")


if __name__ == "__main__":
    asyncio.run(run_evaluation())