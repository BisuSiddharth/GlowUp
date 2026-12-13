import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

import data  # noqa: E402
from components.filters import require_data, sidebar_filters  # noqa: E402

st.set_page_config(page_title="Overview · GlowUp", page_icon="✨", layout="wide")
st.title("Overview")
if not require_data():
    st.stop()

f = sidebar_filters()
k = data.kpis(f)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue (USD)", f"${k['revenue']:,.0f}")
c2.metric("Orders", f"{k['orders']:,}")
c3.metric("Avg order value", f"${k['aov']:,.2f}")
c4.metric("Active customers", f"{k['customers']:,}")

monthly = data.monthly_revenue(f)
if monthly.empty:
    st.info("No sales match these filters.")
    st.stop()

st.plotly_chart(
    px.area(monthly, x="month", y="revenue_usd", title="Monthly revenue (USD)"), width="stretch"
)

left, right = st.columns(2)
top = data.top_products(f)
left.plotly_chart(
    px.bar(
        top.sort_values("revenue_usd"),
        x="revenue_usd",
        y="title",
        color="category",
        orientation="h",
        title="Top products by revenue",
    ),
    width="stretch",
)
right.plotly_chart(
    px.pie(
        data.revenue_by_category(f),
        names="category",
        values="revenue_usd",
        hole=0.45,
        title="Revenue by category",
    ),
    width="stretch",
)
