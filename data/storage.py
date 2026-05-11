"""
All data access through the database (PostgreSQL on Render / SQLite locally).
JSON files are no longer used.
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import delete, insert, select, update

from data.database import engine, init_db, settings_table, transactions_table

# Ensure tables exist the first time this module is imported
init_db()


# ── Transactions ───────────────────────────────────────────────────────────────

def load_transactions() -> list[dict]:
    """Return all transactions ordered by date desc, then id desc."""
    with engine.connect() as conn:
        rows = conn.execute(
            select(transactions_table).order_by(
                transactions_table.c.date.desc(),
                transactions_table.c.id.desc(),
            )
        ).fetchall()
    result = []
    for r in rows:
        row = dict(r._mapping)
        row["amount"] = float(row["amount"])   # Numeric → float (avoids decimal.Decimal in pandas)
        result.append(row)
    return result


def add_transaction(
    name: str,
    amount: float,
    category: str,
    date: str,
    payment_method: str,
    tx_type: str,
) -> dict:
    """Insert a new transaction and return it as a dict."""
    entry = {
        "name":           name,
        "amount":         round(float(amount), 2),
        "category":       category,
        "date":           date,
        "payment_method": payment_method,
        "type":           tx_type,
        "created_at":     datetime.now().isoformat(),
    }
    with engine.begin() as conn:
        result = conn.execute(insert(transactions_table).values(**entry))
        entry["id"] = result.inserted_primary_key[0]
    return entry


def delete_transaction(tx_id: int) -> None:
    """Delete a transaction by its primary key."""
    with engine.begin() as conn:
        conn.execute(
            delete(transactions_table).where(transactions_table.c.id == tx_id)
        )


# ── Settings (key-value store) ─────────────────────────────────────────────────

def load_settings() -> dict:
    """Return all settings as a plain dict."""
    with engine.connect() as conn:
        rows = conn.execute(select(settings_table)).fetchall()
    result: dict = {}
    for r in rows:
        key, value = r.key, r.value
        # Coerce numeric-looking values back to float
        try:
            result[key] = float(value)
        except (ValueError, TypeError):
            result[key] = value
    return result


def save_setting(key: str, value) -> None:
    """Upsert a single setting."""
    str_value = str(value)
    with engine.begin() as conn:
        existing = conn.execute(
            select(settings_table).where(settings_table.c.key == key)
        ).first()
        if existing:
            conn.execute(
                update(settings_table)
                .where(settings_table.c.key == key)
                .values(value=str_value)
            )
        else:
            conn.execute(
                insert(settings_table).values(key=key, value=str_value)
            )


def save_settings(settings: dict) -> None:
    """Upsert multiple settings at once."""
    for key, value in settings.items():
        save_setting(key, value)


# ── Balance ────────────────────────────────────────────────────────────────────

def get_balance(transactions: Optional[list[dict]] = None) -> float:
    """Opening balance + income − expenses."""
    if transactions is None:
        transactions = load_transactions()
    settings = load_settings()
    balance = float(settings.get("opening_balance", 0.0))
    for t in transactions:
        amt = float(t["amount"])
        if t["type"] == "Income":
            balance += amt
        else:
            balance -= amt
    return round(balance, 2)


# ── Categories ─────────────────────────────────────────────────────────────────

CATEGORIES = [
    "🍔 Food & Dining",
    "🚗 Transport",
    "🛒 Groceries",
    "🏠 Housing & Rent",
    "💊 Health & Medical",
    "🎮 Entertainment",
    "👗 Shopping",
    "📚 Education",
    "💼 Salary",
    "💰 Freelance",
    "📈 Investment",
    "🎁 Gifts",
    "🔧 Utilities",
    "✈️ Travel",
    "📱 Subscriptions",
    "🏋️ Fitness",
    "👶 Family",
    "🐾 Pets",
    "💸 Miscellaneous",
]
