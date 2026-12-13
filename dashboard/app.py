"""GlowUp dashboard entrypoint: ``streamlit run dashboard/app.py``."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import streamlit as st  # noqa: E402

from components.filters import require_data  # noqa: E402

st.set_page_config(page_title="GlowUp", page_icon="✨", layout="wide")

st.title("✨ GlowUp")
st.caption("Where messy data gets its glow up.")
st.markdown("""
Use the pages in the sidebar:

- **Overview**: revenue, orders, AOV and top products
- **Regional**: where the money comes from
- **Cohorts**: do customers come back?

All filters (date, region, category, channel) live in the sidebar and apply to every page.
""")
require_data()
