import streamlit as st

from state import get_shared_filters


def render() -> None:
    st.title("About / Session Debug")

    st.markdown(
        """
        **What this demo is:** a standalone proof-of-capability for what
        Streamlit can look and feel like — multi-page navigation, a rich
        data grid, reactive filters, a modal drill-down, and custom
        theming — built entirely on fabricated in-memory pipeline run data.

        **What this demo is not:** a production dashboard. There is no live
        Databricks connection, no Unity Catalog, no write-back, no
        authentication, and no audit logging. Those come in a later phase
        once the UX here is worth building for real.
        """
    )

    st.divider()

    st.subheader("Shared state inspector")
    st.caption(
        "This page only reads shared_filters to display it — it never "
        "filters anything itself, so it stays functionally independent "
        "while still proving the state below is shared between the "
        "linked All Runs / Pipeline Detail pages."
    )

    shared_filters = get_shared_filters()
    start, end = shared_filters.get("date_range", (None, None))
    st.json(
        {
            "date_range": [str(start), str(end)],
            "selected_pipeline": shared_filters.get("selected_pipeline"),
        }
    )
