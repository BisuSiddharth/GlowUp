import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

import data  # noqa: E402
from components.filters import require_data  # noqa: E402

st.set_page_config(page_title="Cohorts · GlowUp", page_icon="✨", layout="wide")
st.title("Cohort retention")
st.caption(
    "Each row is the group of customers who first bought in that month. "
    "Cells show the share of that group still buying N months later."
)
if not require_data():
    st.stop()

raw = data.cohorts()
if raw.empty:
    st.info("No cohort data yet.")
    st.stop()

sizes = raw[raw["months_since_first"] == 0].set_index("cohort_month")["active_customers"]
raw["retention"] = raw.apply(
    lambda r: r["active_customers"] / sizes[r["cohort_month"]] * 100, axis=1
)
matrix = raw.pivot(index="cohort_month", columns="months_since_first", values="retention")
matrix.index = matrix.index.astype(str).str[:7]

st.plotly_chart(
    px.imshow(
        matrix,
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="Magma",
        labels={"x": "Months since first purchase", "y": "Cohort", "color": "Retention %"},
    ),
    width="stretch",
)
st.subheader("Cohort sizes")
st.bar_chart(sizes.rename(index=lambda d: str(d)[:7]))
