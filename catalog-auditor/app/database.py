import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

DB_PATH = Path(__file__).resolve().parent.parent / "catalog_audit.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku_id TEXT NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            price_inr REAL NOT NULL,
            mrp_inr REAL NOT NULL,
            status TEXT NOT NULL,
            routed_via TEXT NOT NULL,
            confidence_score REAL NOT NULL,
            violations_json TEXT NOT NULL,
            suggested_title TEXT,
            suggested_description TEXT,
            latency_ms REAL NOT NULL,
            estimated_cost_usd REAL NOT NULL,
            cost_saved_usd REAL NOT NULL,
            human_review_state TEXT DEFAULT 'AUTO_PROCESSED',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def save_audit_record(listing_dict: Dict[str, Any], result_dict: Dict[str, Any]) -> int:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Determine initial Human-in-the-Loop state
    status = result_dict["status"]
    if status == "NEEDS_FIX":
        review_state = "PENDING_OPS_REVIEW"
    elif status == "APPROVED":
        review_state = "PUBLISHED_LIVE"
    else:
        review_state = "AUTO_BLOCKED"

    cursor.execute(
        """
        INSERT INTO audit_logs (
            sku_id, title, category, price_inr, mrp_inr, status, routed_via,
            confidence_score, violations_json, suggested_title, suggested_description,
            latency_ms, estimated_cost_usd, cost_saved_usd, human_review_state, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            listing_dict["sku_id"],
            listing_dict["title"],
            listing_dict["category"],
            listing_dict["price_inr"],
            listing_dict["mrp_inr"],
            status,
            result_dict["routed_via"],
            result_dict["confidence_score"],
            json.dumps(result_dict["violations"]),
            result_dict.get("suggested_title"),
            result_dict.get("suggested_description"),
            result_dict["latency_ms"],
            result_dict["estimated_cost_usd"],
            result_dict["cost_saved_usd"],
            review_state,
            datetime.utcnow().isoformat(),
        ),
    )
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_all_audit_logs(limit: int = 50) -> List[Dict[str, Any]]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()

    records = []
    for row in rows:
        item = dict(row)
        item["violations"] = json.loads(item.pop("violations_json"))
        records.append(item)
    return records


def update_human_decision(record_id: int, action: str) -> Optional[Dict[str, Any]]:
    """
    action: 'ACCEPT_AI_FIX' or 'FORCE_BLOCK'
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (record_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        return None

    record = dict(row)
    if action == "ACCEPT_AI_FIX":
        new_title = record["suggested_title"] or record["title"]
        cursor.execute(
            """
            UPDATE audit_logs
            SET title = ?, status = 'APPROVED', human_review_state = 'APPROVED_WITH_AI_FIX'
            WHERE id = ?
            """,
            (new_title, record_id),
        )
    elif action == "FORCE_BLOCK":
        cursor.execute(
            """
            UPDATE audit_logs
            SET status = 'BLOCKED', human_review_state = 'MANUALLY_BLOCKED'
            WHERE id = ?
            """,
            (record_id,),
        )

    conn.commit()
    cursor.execute("SELECT * FROM audit_logs WHERE id = ?", (record_id,))
    updated = dict(cursor.fetchone())
    updated["violations"] = json.loads(updated.pop("violations_json"))
    conn.close()
    return updated


def get_persistent_metrics() -> Dict[str, Any]:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            COUNT(*) as total_audited,
            SUM(CASE WHEN routed_via = 'TIER_1_RULE_ENGINE' THEN 1 ELSE 0 END) as tier1_resolved,
            SUM(CASE WHEN routed_via = 'TIER_2_LLM_AUDITOR' THEN 1 ELSE 0 END) as tier2_resolved,
            COALESCE(SUM(estimated_cost_usd), 0.0) as total_cost_usd,
            COALESCE(SUM(cost_saved_usd), 0.0) as total_saved_usd,
            SUM(CASE WHEN human_review_state = 'PENDING_OPS_REVIEW' THEN 1 ELSE 0 END) as pending_ops_review
        FROM audit_logs
        """
    )
    row = cursor.fetchone()
    conn.close()

    total = row[0] or 0
    t1 = row[1] or 0
    t2 = row[2] or 0
    cost = round(row[3] or 0.0, 6)
    saved = round(row[4] or 0.0, 6)
    pending = row[5] or 0
    deflection = round((t1 / total) * 100, 1) if total > 0 else 0.0

    return {
        "total_audited": total,
        "tier1_resolved": t1,
        "tier2_resolved": t2,
        "total_cost_usd": cost,
        "total_saved_usd": saved,
        "tier1_deflection_rate_pct": deflection,
        "pending_ops_review": pending,
    }