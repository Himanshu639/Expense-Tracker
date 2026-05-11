"""
Database engine & table definitions.

- If DATABASE_URL env var is set  → PostgreSQL (Render.com / Supabase / Neon)
- Otherwise                        → SQLite (local development)
"""

import os
from pathlib import Path

from sqlalchemy import (
    Column, Integer, String, Numeric, DateTime,
    MetaData, Table, create_engine, text,
)
from sqlalchemy.pool import StaticPool

# ── Engine ─────────────────────────────────────────────────────────────────────

def _build_engine():
    url = os.environ.get("DATABASE_URL", "")
    if url:
        # Render (and older Heroku) export postgres:// — SQLAlchemy needs postgresql://
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        return create_engine(url, pool_pre_ping=True)
    else:
        # Local fallback: SQLite
        db_path = Path(__file__).parent / "expense_tracker.db"
        return create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )


engine = _build_engine()

# ── Schema ─────────────────────────────────────────────────────────────────────

metadata = MetaData()

transactions_table = Table(
    "transactions",
    metadata,
    Column("id",             Integer, primary_key=True, autoincrement=True),
    Column("name",           String(255), nullable=False),
    Column("amount",         Numeric(14, 2), nullable=False),
    Column("category",       String(120)),
    Column("date",           String(20)),          # stored as 'YYYY-MM-DD'
    Column("payment_method", String(50)),
    Column("type",           String(20)),           # 'Income' | 'Expense'
    Column("created_at",     String(50)),
)

settings_table = Table(
    "settings",
    metadata,
    Column("key",   String(100), primary_key=True),
    Column("value", String(500)),
)


# ── Init (called once at startup) ──────────────────────────────────────────────

def init_db() -> None:
    """Create all tables if they don't exist."""
    metadata.create_all(engine)
