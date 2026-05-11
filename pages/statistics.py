import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import date
import calendar
from data.storage import load_transactions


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
    transactions = load_transactions()

    if not transactions:
        st.info("Add some transactions on the Dashboard to see statistics here.")
        return

    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df["day"]  = df["date"].dt.date

    # Year filter
    years = sorted(df["date"].dt.year.unique(), reverse=True)
    selected_year = st.selectbox("Year", years, label_visibility="collapsed")
    df_y = df[df["date"].dt.year == selected_year].copy()

    income_yr   = df_y[df_y["type"] == "Income"]["amount"].sum()
    expense_yr  = df_y[df_y["type"] == "Expense"]["amount"].sum()
    net_yr      = income_yr - expense_yr
    active_days = df_y["day"].nunique()
    avg_per_day = expense_yr / max(active_days, 1)

    # ── KPI row ────────────────────────────────────────────────────────────────
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Income",         format_inr(income_yr))
    k2.metric("Expenses",       format_inr(expense_yr))
    k3.metric("Net Balance",    format_inr(net_yr))
    k4.metric("Avg Expense/Day",format_inr(avg_per_day))

    st.divider()

    # ── Monthly bar chart ──────────────────────────────────────────────────────
    st.subheader("Monthly Income vs Expenses")
    df_y["month_str"] = df_y["date"].dt.strftime("%b %Y")
    monthly = (
        df_y.groupby(["month_str", "type"])["amount"]
        .sum()
        .reset_index()
    )
    monthly["_sort"] = pd.to_datetime(monthly["month_str"], format="%b %Y")
    monthly = monthly.sort_values("_sort")

    if not monthly.empty:
        fig_bar = px.bar(
            monthly,
            x="month_str", y="amount", color="type", barmode="group",
            color_discrete_map={"Income": "#2ecc71", "Expense": "#e74c3c"},
            labels={"month_str": "", "amount": "Amount (₹)", "type": ""},
        )
        fig_bar.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=300,
            xaxis=dict(showgrid=False),
            yaxis=dict(gridcolor="rgba(128,128,128,0.2)", tickprefix="₹"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    # ── Pie + Line ─────────────────────────────────────────────────────────────
    col_pie, col_line = st.columns(2)

    with col_pie:
        st.subheader("Expenses by Category")
        exp_df = df_y[df_y["type"] == "Expense"]
        if not exp_df.empty:
            cat_df = exp_df.groupby("category")["amount"].sum().reset_index()
            fig_pie = px.pie(
                cat_df, values="amount", names="category",
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Set2,
            )
            fig_pie.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                margin=dict(l=0, r=0, t=10, b=0), height=300,
                showlegend=True,
            )
            fig_pie.update_traces(
                textinfo="percent",
                hovertemplate="<b>%{label}</b><br>₹%{value:,.0f}<br>%{percent}<extra></extra>",
            )
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.caption("No expense data for this year.")

    with col_line:
        st.subheader("Cumulative Balance")
        df_sorted = df_y.sort_values("date").copy()
        df_sorted["signed"] = df_sorted.apply(
            lambda r: r["amount"] if r["type"] == "Income" else -r["amount"], axis=1
        )
        df_sorted["cumulative"] = df_sorted["signed"].cumsum()

        fig_line = go.Figure()
        fig_line.add_trace(go.Scatter(
            x=df_sorted["date"], y=df_sorted["cumulative"],
            mode="lines+markers",
            line=dict(color="#3498db", width=2),
            marker=dict(size=4),
            fill="tozeroy",
            fillcolor="rgba(52,152,219,0.1)",
            hovertemplate="%{x|%d %b}<br>₹%{y:,.0f}<extra></extra>",
        ))
        fig_line.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=10, b=0), height=300,
            xaxis=dict(showgrid=False),
            yaxis=dict(gridcolor="rgba(128,128,128,0.2)", tickprefix="₹"),
        )
        st.plotly_chart(fig_line, use_container_width=True)

    st.divider()

    # ── Calendar view (native st.columns grid) ─────────────────────────────────
    st.subheader("Calendar View")

    months_avail   = sorted(df_y["date"].dt.month.unique())
    month_names    = [calendar.month_name[m] for m in months_avail]
    sel_month_name = st.selectbox("Month", month_names,
                                  index=len(month_names) - 1,
                                  label_visibility="collapsed")
    sel_month = months_avail[month_names.index(sel_month_name)]

    df_m      = df_y[df_y["date"].dt.month == sel_month]
    daily_inc = df_m[df_m["type"] == "Income"].groupby("day")["amount"].sum()
    daily_exp = df_m[df_m["type"] == "Expense"].groupby("day")["amount"].sum()

    cal     = calendar.monthcalendar(selected_year, sel_month)
    today   = date.today()
    WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    # Header row
    hdr_cols = st.columns(7)
    for i, wd in enumerate(WEEKDAYS):
        hdr_cols[i].markdown(f"**{wd}**")

    # Week rows
    for week in cal:
        week_cols = st.columns(7)
        for i, day_num in enumerate(week):
            with week_cols[i]:
                if day_num == 0:
                    st.write("")
                    continue
                d   = date(selected_year, sel_month, day_num)
                inc = daily_inc.get(d, 0)
                exp = daily_exp.get(d, 0)

                marker = "📍 " if d == today else ""
                st.markdown(f"**{marker}{day_num}**")
                if inc > 0:
                    st.caption(f"+₹{inc:,.0f}")
                if exp > 0:
                    st.caption(f"−₹{exp:,.0f}")

    st.divider()

    # ── Daily summary table ────────────────────────────────────────────────────
    st.subheader("Daily Summary")

    daily = (
        df_y.groupby(["day", "type"])["amount"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
    )
    if "Income" not in daily.columns:
        daily["Income"] = 0.0
    if "Expense" not in daily.columns:
        daily["Expense"] = 0.0

    daily["Net"] = daily["Income"] - daily["Expense"]
    daily = daily.sort_values("day", ascending=False).head(30)
    daily["day"] = pd.to_datetime(daily["day"]).dt.strftime("%d %b %Y")
    daily.columns.name = None
    daily = daily.rename(columns={"day": "Date"})

    st.dataframe(
        daily[["Date", "Income", "Expense", "Net"]].style.format({
            "Income":  "₹{:,.2f}",
            "Expense": "₹{:,.2f}",
            "Net":     "₹{:,.2f}",
        }),
        use_container_width=True,
        hide_index=True,
    )
    st.caption("Last 30 active days")
