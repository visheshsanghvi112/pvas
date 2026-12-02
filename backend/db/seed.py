"""
backend/db/seed.py
────────────────────────────────────────────────────────────────────────────
Schema, analytical view, and portal account bootstrapper for PVASF.
Creates the 15 relational tables, ensures analytical views exist, and
seeds initial RBAC portal user accounts cleanly without synthetic market,
client KYC, depository, or corporate-event data.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.db.database import Base, SessionLocal, engine
from backend.db.models import SysUser
from backend.security import hash_password


# ══════════════════════════════════════════════════════════════════════════════
#  Analytical Surveillance Views DDL
# ══════════════════════════════════════════════════════════════════════════════

VIEWS_DDL = """
CREATE VIEW IF NOT EXISTS v_daily_surveillance_summary AS
SELECT 
    d.symbol,
    d.trade_date,
    d.close_price,
    d.prev_close_price,
    ROUND(((d.close_price - COALESCE(d.prev_close_price, d.close_price)) / NULLIF(d.prev_close_price, 0)) * 100.0, 2) AS price_change_pct,
    d.total_traded_quantity,
    d.total_traded_value,
    d.upper_circuit_limit,
    d.lower_circuit_limit,
    CASE WHEN d.close_price >= d.upper_circuit_limit THEN 1 ELSE 0 END AS is_upper_circuit_hit,
    d.baseline_volume_mean,
    d.baseline_volume_std
FROM daily_market_eod d;

CREATE VIEW IF NOT EXISTS v_participant_conduct_ranking AS
SELECT 
    p.symbol,
    p.trade_date,
    p.client_pan,
    p.client_legal_name,
    p.trading_member_id,
    p.buy_quantity,
    p.sell_quantity,
    p.buy_turnover_value,
    p.sell_turnover_value,
    p.gross_positive_ltp_value,
    p.gross_negative_ltp_value,
    (p.gross_positive_ltp_value - p.gross_negative_ltp_value) AS net_ltp_impact,
    p.same_broker_wash_quantity,
    p.client_category
FROM participant_daily_trades p;

CREATE VIEW IF NOT EXISTS v_counterparty_concentration AS
SELECT 
    c.symbol,
    c.trade_date,
    c.buyer_pan,
    c.buyer_legal_name,
    c.seller_pan,
    c.seller_legal_name,
    c.buyer_tm_id,
    c.seller_tm_id,
    c.matched_quantity,
    c.matched_turnover_value,
    c.pairwise_ltp_push_value,
    c.is_same_broker_wash,
    c.algo_execution_flag
FROM counterparty_trade_pairs c;
"""


def seed_portal_users(db: Session) -> list[SysUser]:
    """
    Seed foundational portal operator accounts if not already present.
    Safe and idempotent; never mutates market data or client KYC.
    """
    existing = db.query(SysUser.username).all()
    existing_usernames = {u[0] for u in existing}
    users = [
        SysUser(
            username="vishesh_admin",
            email="vishesh@surveillance.exchange.org",
            full_name="Vishesh Sanghvi",
            department="Surveillance & Risk Oversight",
            hashed_password=hash_password("vishesh123"),
            role="Admin",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=365),
        ),
        SysUser(
            username="arao_analyst",
            email="arao@surveillance.exchange.org",
            full_name="Ananya Rao",
            department="Market Conduct Division",
            hashed_password=hash_password("arao123"),
            role="Analyst",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=200),
        ),
        SysUser(
            username="analyst_surv",
            email="analyst@surveillance.exchange.org",
            full_name="Surveillance Officer",
            department="Trade Investigations",
            hashed_password=hash_password("analyst123"),
            role="Analyst",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=150),
        ),
        SysUser(
            username="guest_viewer",
            email="viewer@surveillance.exchange.org",
            full_name="Audit Guest",
            department="Compliance Review",
            hashed_password=hash_password("guest123"),
            role="Viewer",
            is_active=True,
            created_at=datetime.utcnow() - timedelta(days=30),
        ),
    ]
    to_add = [u for u in users if u.username not in existing_usernames]
    if to_add:
        db.add_all(to_add)
        db.commit()
    return to_add


def seed_database(db: Session) -> dict[str, Any]:
    """
    Ensures database schema tables, analytical views, and initial portal user
    accounts exist. Never injects synthetic market, client KYC, or alert data.
    """
    Base.metadata.create_all(bind=engine)

    with engine.connect() as conn:
        for stmt in VIEWS_DDL.strip().split(";"):
            cleaned = stmt.strip()
            if cleaned:
                conn.execute(text(cleaned))
        conn.commit()

    created_users = seed_portal_users(db)
    return {
        "status": "SUCCESS",
        "portal_user_accounts_added": len(created_users),
    }


if __name__ == "__main__":
    session = SessionLocal()
    try:
        res = seed_database(session)
        print("Result:", res)
    finally:
        session.close()
