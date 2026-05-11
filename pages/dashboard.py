import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import streamlit as st
from datetime import date, datetime
import pandas as pd
from data.storage import (
    load_transactions, add_transaction, delete_transaction,
    get_balance, load_settings, CATEGORIES,
)


def format_inr(amount: float) -> str:
    """Indian rupee formatting: ₹1,23,456.78"""
    negative = amount < 0
    amount = abs(amount)
    integer, dec = f"{amount:.2f}".split(".")
    if len(integer) > 3:
        last3 = integer[-3:]
        rest = integer[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        integer = ",".join(groups) + "," + last3
    result = f"₹{integer}.{dec}"
    return f"-{result}" if negative else result


def render():
    transactions = load_transactions()
    balance       = get_balance(transactions)
    total_income  = sum(t["amount"] for t in transactions if t["type"] == "Income")
    total_expense = sum(t["amount"] for t in transactions if t["type"] == "Expense")
    settings      = load_settings()
    opening       = settings.get("opening_balance", 0.0)

    # ── Balance ────────────────────────────────────────────────────────────────
    delta_label = f"Opening: {format_inr(opening)}" if opening else None
    st.metric("Current Balance", format_inr(balance), delta=delta_label)
    st.divider()

    # ── Summary row ────────────────────────────────────────────────────────────
    c1, c2, c3 = st.columns(3)
    c1.metric("Total Income",
              format_inr(total_income),
              f"{sum(1 for t in transactions if t['type']=='Income')} entries")
    c2.metric("Total Expenses",
              format_inr(total_expense),
              f"{sum(1 for t in transactions if t['type']=='Expense')} entries")
    c3.metric("Transactions", len(transactions))

    st.divider()

    # ── Add transaction ────────────────────────────────────────────────────────
    col_hdr, col_btn = st.columns([5, 1])
    col_hdr.subheader("Transactions")
    with col_btn:
        st.write("")
        if st.button("＋ Add", use_container_width=True):
            st.session_state["show_form"] = not st.session_state.get("show_form", False)

    if st.session_state.get("show_form", False):
        with st.form("add_tx", clear_on_submit=True):
            st.markdown("**New Transaction**")
            c1, c2 = st.columns(2)
            tx_name   = c1.text_input("Name", placeholder="e.g. Swiggy, Salary")
            tx_amount = c2.number_input("Amount (₹)", min_value=0.01, step=1.0, format="%.2f")

            c3, c4 = st.columns(2)
            tx_category = c3.selectbox("Category", CATEGORIES)
            tx_date     = c4.date_input("Date", value=date.today())

            c5, c6 = st.columns(2)
            tx_payment = c5.selectbox("Payment Method", ["UPI", "Cash"])
            tx_type    = c6.selectbox("Type", ["Expense", "Income"])

            s1, s2 = st.columns(2)
            save   = s1.form_submit_button("Save",   use_container_width=True)
            cancel = s2.form_submit_button("Cancel", use_container_width=True)

            if save:
                if not tx_name.strip():
                    st.error("Name is required.")
                else:
                    add_transaction(
                        name=tx_name.strip(), amount=tx_amount,
                        category=tx_category, date=str(tx_date),
                        payment_method=tx_payment, tx_type=tx_type,
                    )
                    st.session_state["show_form"] = False
                    st.rerun()
            if cancel:
                st.session_state["show_form"] = False
                st.rerun()

    # ── Transactions table ─────────────────────────────────────────────────────
    if not transactions:
        st.info("No transactions yet. Press **＋ Add** to get started.")
        return

    # Filters
    fc1, fc2, fc3 = st.columns([3, 2, 2])
    search      = fc1.text_input("Search", placeholder="Search by name…",
                                 label_visibility="collapsed")
    type_filter = fc2.selectbox("Type", ["All", "Income", "Expense"],
                                label_visibility="collapsed")
    sort_by     = fc3.selectbox("Sort",
                                ["Newest First", "Oldest First",
                                 "Highest Amount", "Lowest Amount"],
                                label_visibility="collapsed")

    filtered = transactions[:]
    if search:
        filtered = [t for t in filtered if search.lower() in t["name"].lower()]
    if type_filter != "All":
        filtered = [t for t in filtered if t["type"] == type_filter]

    sort_map = {
        "Newest First":   ("date",   True),
        "Oldest First":   ("date",   False),
        "Highest Amount": ("amount", True),
        "Lowest Amount":  ("amount", False),
    }
    sort_key, reverse = sort_map[sort_by]
    filtered = sorted(filtered, key=lambda t: t[sort_key], reverse=reverse)

    # Build display DataFrame
    rows = []
    for t in filtered:
        sign = "+" if t["type"] == "Income" else "−"
        rows.append({
            "Name":    t["name"],
            "Amount":  f"{sign}{format_inr(t['amount'])}",
            "Category":       t["category"],
            "Date":           datetime.strptime(t["date"], "%Y-%m-%d").strftime("%d %b %Y"),
            "Payment Method": t["payment_method"],
            "Type":           t["type"],
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, hide_index=True, width="stretch")
    st.caption(f"{len(filtered)} of {len(transactions)} transaction(s)")

    # ── Delete a transaction ───────────────────────────────────────────────────
    with st.expander("🗑️ Delete a Transaction"):
        if not filtered:
            st.caption("No transactions match the current filter.")
        else:
            # Build a label → id map for the dropdown
            options: dict[str, int] = {}
            for t in filtered:
                sign  = "+" if t["type"] == "Income" else "−"
                label = (
                    f"#{t['id']}  {t['name']}  ·  "
                    f"{sign}{format_inr(t['amount'])}  ·  "
                    f"{t['date']}  [{t['type']}]"
                )
                options[label] = t["id"]

            selected_label = st.selectbox(
                "Select transaction to delete",
                list(options.keys()),
                label_visibility="collapsed",
            )

            # Show a summary before confirming
            sel_tx = next(t for t in filtered if t["id"] == options[selected_label])
            sign   = "+" if sel_tx["type"] == "Income" else "−"
            st.write(
                f"**{sel_tx['name']}** — "
                f"{sign}{format_inr(sel_tx['amount'])}  |  "
                f"{sel_tx['category']}  |  "
                f"{sel_tx['date']}  |  "
                f"{sel_tx['payment_method']}  |  {sel_tx['type']}"
            )

            if st.button("Delete this transaction", type="primary"):
                delete_transaction(options[selected_label])
                st.success("Transaction deleted.")
                st.rerun()
