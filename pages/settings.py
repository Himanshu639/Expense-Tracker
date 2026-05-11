import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import streamlit as st
from data.storage import load_settings, save_settings, load_transactions, get_balance


def format_inr(amount: float) -> str:
    negative = amount < 0
    amount = abs(amount)
    integer, decimal = f"{amount:.2f}".split(".")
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
    result = f"₹{integer}.{decimal}"
    return f"-{result}" if negative else result


def render():
    settings = load_settings()
    current_opening = float(settings.get("opening_balance", 0.0))

    st.subheader("Settings")

    # ── Opening / Manual Balance ───────────────────────────────────────────────
    st.markdown("#### Set Opening Balance")
    st.write(
        "Set your actual current account balance. "
        "This is used as the starting point — all future transactions "
        "will be added or subtracted from this value."
    )

    with st.form("opening_balance_form"):
        col_input, col_info = st.columns([2, 3])
        with col_input:
            new_balance = st.number_input(
                "Opening Balance (₹)",
                value=current_opening,
                step=100.0,
                format="%.2f",
                help="Enter your current real-world account balance.",
            )
        with col_info:
            st.write("")
            st.write("")
            transactions = load_transactions()
            tx_effect = sum(
                t["amount"] if t["type"] == "Income" else -t["amount"]
                for t in transactions
            )
            projected = round(new_balance + tx_effect, 2)
            st.caption(
                f"Current opening: **{format_inr(current_opening)}**  \n"
                f"Effect of {len(transactions)} recorded transaction(s): "
                f"**{format_inr(tx_effect)}**  \n"
                f"Resulting balance after save: **{format_inr(projected)}**"
            )

        saved = st.form_submit_button("Save Opening Balance", use_container_width=False)
        if saved:
            settings["opening_balance"] = round(new_balance, 2)
            save_settings(settings)
            st.success(f"Opening balance set to **{format_inr(new_balance)}**. "
                       f"Your balance is now **{format_inr(projected)}**.")
            st.rerun()

    st.divider()

    # ── Danger zone ────────────────────────────────────────────────────────────
    st.markdown("#### Data")
    st.write("Current data files stored locally in the `data/` folder:")
    st.code("data/transactions.json   ← all transactions\n"
            "data/settings.json       ← opening balance & preferences", language="")

    transactions = load_transactions()
    st.caption(f"**{len(transactions)}** transaction(s) recorded in total.")
