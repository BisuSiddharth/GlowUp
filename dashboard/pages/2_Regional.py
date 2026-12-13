import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

import data  # noqa: E402
from components.filters import require_data, sidebar_filters  # noqa: E402

st.set_page_config(page_title="Regional · GlowUp", page_icon="✨", layout="wide")
st.title("Regional")
if not require_data():
    st.stop()

df = data.regional(sidebar_filters())
if df.empty:
    st.info("No sales match these filters.")
    st.stop()

# choropleth wants ISO-3 codes
ISO3 = {
    "US": "USA",
    "CA": "CAN",
    "BR": "BRA",
    "GB": "GBR",
    "DE": "DEU",
    "FR": "FRA",
    "IN": "IND",
    "JP": "JPN",
    "SG": "SGP",
    "AU": "AUS",
}
df["iso3"] = df["country_code"].map(ISO3)
st.plotly_chart(
    px.choropleth(
        df,
        locations="iso3",
        color="revenue_usd",
        hover_name="country_name",
        color_continuous_scale="Viridis",
        title="Revenue by country (USD)",
    ),
    width="stretch",
)

by_region = df.groupby("region", as_index=False)[["revenue_usd", "orders"]].sum()
left, right = st.columns(2)
left.plotly_chart(
    px.bar(
        by_region.sort_values("revenue_usd"),
        x="revenue_usd",
        y="region",
        orientation="h",
        title="Revenue by region",
    ),
    width="stretch",
)
right.dataframe(
    df[["country_name", "region", "revenue_usd", "orders", "avg_order_value"]],
    hide_index=True,
    width="stretch",
    column_config={
        "revenue_usd": st.column_config.NumberColumn("Revenue", format="$%.0f"),
        "avg_order_value": st.column_config.NumberColumn("AOV", format="$%.2f"),
    },
)
