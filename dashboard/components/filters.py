"""Global sidebar filters shared by every page."""

from __future__ import annotations

import streamlit as st

import data


def sidebar_filters() -> dict:
    opts = data.filter_options()
    st.sidebar.header("Filters")
    lo, hi = opts["dates"]["lo"], opts["dates"]["hi"]
    picked = st.sidebar.date_input("Date range", (lo, hi), min_value=lo, max_value=hi)
    start, end = picked if isinstance(picked, tuple) and len(picked) == 2 else (lo, hi)
    return {
        "start": start,
        "end": end,
        "regions": st.sidebar.multiselect("Region", opts["regions"], default=opts["regions"]),
        "categories": st.sidebar.multiselect(
            "Category", opts["categories"], default=opts["categories"]
        ),
        "channels": st.sidebar.multiselect("Channel", opts["channels"], default=opts["channels"]),
    }


def require_data() -> bool:
    """Friendly message instead of a stack trace when the warehouse is empty."""
    try:
        data.filter_options()
        return True
    except Exception as exc:  # noqa: BLE001
        st.error(
            "Could not read the warehouse. Start PostgreSQL and run `glowup run-all --offline`."
        )
        st.caption(str(exc).splitlines()[0])
        return False
