import asyncio
import csv
import io
import time
from typing import List
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

from app.schemas import ProductListingInput, AuditResult
from app.rule_engine import run_tier1_rule_engine
from app.llm_auditor import run_tier2_llm_auditor
from app.database import (
    init_db,
    save_audit_record,
    get_all_audit_logs,
    update_human_decision,
    get_persistent_metrics,
)

app = FastAPI(
    title="CatalogGuard AI — Production Trust & Safety Engine",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize SQLite database on startup
init_db()

# Limit concurrent Groq API calls to prevent rate-limit (429) spikes during bulk CSV uploads
LLM_SEMAPHORE = asyncio.Semaphore(3)


class HumanReviewAction(BaseModel):
    action: str  # "ACCEPT_AI_FIX" or "FORCE_BLOCK"


async def process_single_listing(listing: ProductListingInput) -> AuditResult:
    start_time = time.perf_counter()

    is_resolved, result = run_tier1_rule_engine(listing)
    if not is_resolved:
        async with LLM_SEMAPHORE:
            result = await run_tier2_llm_auditor(listing)

    result.latency_ms = round((time.perf_counter() - start_time) * 1000, 2)

    # Persist every audit event in SQLite DB
    save_audit_record(listing.model_dump(), result.model_dump())
    return result


@app.get("/")
async def health_check():
    return {"service": "CatalogGuard AI Production Engine", "status": "healthy"}


@app.post("/api/v1/audit", response_model=AuditResult)
async def audit_single_listing(listing: ProductListingInput):
    return await process_single_listing(listing)


@app.post("/api/v1/audit/csv")
async def audit_bulk_csv(file: UploadFile = File(...)):
    """
    Real Seller Ingestion Endpoint:
    Accepts bulk product catalog CSV, runs concurrent Tier-1/Tier-2 audits, and stores in DB.
    Expected columns: sku_id, title, description, category, price_inr, mrp_inr, brand
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    content = await file.read()
    decoded = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(decoded))

    listings: List[ProductListingInput] = []
    for idx, row in enumerate(reader, start=1):
        try:
            listings.append(
                ProductListingInput(
                    sku_id=row.get("sku_id", f"CSV-{idx}").strip(),
                    title=row["title"].strip(),
                    description=row["description"].strip(),
                    category=row["category"].strip(),
                    price_inr=float(row["price_inr"]),
                    mrp_inr=float(row["mrp_inr"]),
                    brand=row.get("brand", "").strip() or None,
                )
            )
        except Exception as e:
            raise HTTPException(status_code=422, detail=f"Invalid CSV row {idx}: {str(e)}")

    if not listings:
        raise HTTPException(status_code=400, detail="Uploaded CSV file is empty.")

    # Process all rows concurrently with Semaphore rate-limiting
    results = await asyncio.gather(*(process_single_listing(item) for item in listings))
    return {
        "processed_count": len(results),
        "results": results,
    }


@app.get("/api/v1/queue")
async def fetch_moderation_queue(limit: int = 50):
    return get_all_audit_logs(limit=limit)


@app.patch("/api/v1/queue/{record_id}/review")
async def review_queue_item(record_id: int, payload: HumanReviewAction):
    if payload.action not in {"ACCEPT_AI_FIX", "FORCE_BLOCK"}:
        raise HTTPException(status_code=400, detail="Invalid review action.")
    updated = update_human_decision(record_id, payload.action)
    if not updated:
        raise HTTPException(status_code=404, detail="Audit record not found.")
    return updated


@app.get("/api/v1/metrics")
async def get_router_metrics():
    return get_persistent_metrics()