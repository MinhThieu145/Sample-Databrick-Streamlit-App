import pandas as pd
import streamlit as st

from utils.formatting import format_duration


def render_summary_metrics(df: pd.DataFrame) -> None:
    """Renders the 4-metric summary row. Expects df to already have a
    needs_attention column (see utils.filtering.compute_needs_attention)."""
    total_runs = len(df)
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Runs", total_runs)

    with col2:
        success_rate = (df["status"] == "Succeeded").sum() / total_runs * 100 if total_runs else None
        st.metric("Success Rate", f"{success_rate:.0f}%" if success_rate is not None else "—")

    with col3:
        avg_duration = df["duration_seconds"].mean() if total_runs else None
        st.metric("Avg Duration", format_duration(avg_duration))

    with col4:
        needs_attention_count = int(df["needs_attention"].sum()) if "needs_attention" in df.columns else 0
        st.metric("Needs Attention", needs_attention_count)
