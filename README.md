# CatalogGuard AI — Tiered E-Commerce Catalog & Compliance Auditor

An automated Trust & Safety moderation engine for e-commerce marketplaces that validates seller listings before publication using a **two-tier cost-optimized routing architecture**, **Human-in-the-Loop (HITL) ops queues**, and **deterministic Pydantic guardrails**.

---

## System Architecture

```text
Seller Feed (Single API / Bulk CSV)
        │
        ▼
┌───────────────────────────────┐
│  Tier-1: Deterministic Rules  │ ──► Violation Found (<5ms, $0.00 cost) ──► BLOCKED / NEEDS_FIX
│  (Regex, Pricing, Off-Platform)│
└───────────────┬───────────────┘
                │ Clean (Escalates only ambiguous/semantic cases)
                ▼
┌───────────────────────────────┐
│  Tier-2: LLM Semantic Auditor │ ──► Structured JSON (Pydantic) + Auto-Compliant Rewrite
│  (Groq Safeguard-20B / Qwen3) │
└───────────────┬───────────────┘
                │
                ▼
┌───────────────────────────────┐
│  SQLite Persistence & HITL UI │ ──► Auto-Publish Clean | Ops 1-Click Approve/Block Queue
└───────────────────────────────┘
```

---

## Key Engineering Highlights

- **Two-Tier Cost & Latency Routing:** Deflects obvious policy breaches (prohibited medical claims, counterfeit keywords, phone/WhatsApp diversion, predatory MRP discounts) at Tier-1 in `<5ms` with zero LLM inference cost, escalating only nuanced semantic checks (category mismatch, unverified superlatives) to Tier-2.
- **Strict Structured Outputs & Model Fallback:** Enforces deterministic JSON contracts via `Pydantic v2` with automatic fallback across `openai/gpt-oss-safeguard-20b`, `qwen/qwen3.8-27b`, and `openai/gpt-oss-20b`.
- **Concurrent Bulk Ingestion:** Processes multi-SKU seller CSV uploads concurrently using `asyncio.gather` and `asyncio.Semaphore` rate-limiting.
- **Human-in-the-Loop (HITL) Moderation Queue:** Persists audit telemetry in SQLite (`catalog_audit.db`) and routes `NEEDS_FIX` listings with AI-generated compliant rewrites to an Ops review dashboard.
- **Golden Evaluation Benchmark:** Includes a 15-case evaluation harness (`evals/test_catalog.py`) tracking end-to-end audit accuracy, Tier-1 deflection rate, latency breakdown, and inference cost savings.

---

## Tech Stack

- **Backend:** Python 3.11, FastAPI, Pydantic v2, AsyncGroq, SQLite, Asyncio
- **Frontend:** React, Vite, Tailwind CSS, Lucide Icons
- **Evaluation:** Custom Golden Dataset Benchmark (`evals/test_catalog.py`)

---

## Quickstart

### 1. Backend Setup
```bash
cd catalog-auditor
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Create a `.env` file inside `catalog-auditor/`:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-safeguard-20b
```
Start the FastAPI server:
```bash
uvicorn app.main:app --reload
```

### 2. Frontend Dashboard
```bash
cd catalog-ui
npm install
npm run dev
```
Open `http://localhost:5173` to access the Ops Moderation Queue, Bulk CSV Uploader, and Single SKU Sandbox.

### 3. Run Golden Evaluation Suite
```bash
cd catalog-auditor
python evals/test_catalog.py
```
