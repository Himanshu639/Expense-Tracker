import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv optional; env vars set directly in production

import streamlit as st

st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💸",
    layout="centered",
    initial_sidebar_state="collapsed",
)

# Only hide the sidebar collapse toggle — no other styling
st.markdown(
    "<style>[data-testid='collapsedControl']{display:none}"
    "section[data-testid='stSidebar']{display:none}"
    "[data-testid='stSidebarNav']{display:none}</style>",
    unsafe_allow_html=True,
)

st.title("💸 Expense Tracker")

tab_dash, tab_stats, tab_settings = st.tabs(["Dashboard", "Statistics", "Settings"])

with tab_dash:
    from pages.dashboard import render
    render()

with tab_stats:
    from pages.statistics import render as render_stats
    render_stats()

with tab_settings:
    from pages.settings import render as render_settings
    render_settings()
