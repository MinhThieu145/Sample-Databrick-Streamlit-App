from datetime import date, timedelta

import streamlit as st

from components.date_range_filter import render_date_range_filter
from components.drilldown import maybe_show_drilldown, note_row_selected
from components.metrics import render_summary_metrics
from components.table import build_and_render_grid, extract_double_clicked_run_id
from data.generator import generate_dataset
from data.lookups import LOOKUPS
from state import DEFAULT_DATE_RANGE_DAYS, get_shared_filters, set_date_range, set_selected_pipeline
from utils.filtering import apply_filters, compute_needs_attention

FILTER_WIDGET_KEYS = [
    "status_filter",
    "environment_filter",
    "owner_team_filter",
    "trigger_type_filter",
    "pipeline_search_filter",
    "date_range_preset",
]


def _default_date_range() -> tuple[date, date]:
    today = date.today()
    return today - timedelta(days=DEFAULT_DATE_RANGE_DAYS), today


def render() -> None:
    with st.spinner("Generating demo pipeline run data..."):
        full_df = generate_dataset()

    # Handle any pending drill-down open-request from the previous rerun
    # before building this run's grid (see components/drilldown.py).
    maybe_show_drilldown(full_df)

    shared_filters = get_shared_filters()

    st.title("All Runs")
    st.caption("Fabricated ADF-style pipeline run data. Filters below are reactive — no apply button.")

    with st.container(border=True):
        date_col, search_col = st.columns([1, 1])
        with date_col:
            date_range = render_date_range_filter(shared_filters["date_range"])
            set_date_range(*date_range)
        with search_col:
            pipeline_search = st.text_input(
                "Search pipeline name (fuzzy match)",
                key="pipeline_search_filter",
                placeholder="e.g. sails_daily",
            )

        filter_col1, filter_col2, filter_col3, filter_col4 = st.columns(4)
        with filter_col1:
            status_selected = st.multiselect("Status", LOOKUPS["status"], key="status_filter")
        with filter_col2:
            environment_selected = st.multiselect("Environment", LOOKUPS["environment"], key="environment_filter")
        with filter_col3:
            owner_team_selected = st.multiselect("Owner team", LOOKUPS["owner_team"], key="owner_team_filter")
        with filter_col4:
            trigger_type_selected = st.multiselect("Trigger type", LOOKUPS["trigger_type"], key="trigger_type_filter")

        if st.button("× Clear all filters"):
            for key in FILTER_WIDGET_KEYS:
                st.session_state.pop(key, None)
            set_date_range(*_default_date_range())
            st.rerun()

    filters = {
        "date_range": date_range,
        "status": status_selected,
        "environment": environment_selected,
        "owner_team": owner_team_selected,
        "trigger_type": trigger_type_selected,
        "pipeline_search": pipeline_search,
    }

    filtered_df = apply_filters(full_df, filters)
    filtered_df = compute_needs_attention(filtered_df)

    render_summary_metrics(filtered_df)

    response = build_and_render_grid(filtered_df, key="all_runs_grid")
    double_clicked_run_id = extract_double_clicked_run_id(response, state_key="all_runs_grid")
    if double_clicked_run_id:
        double_clicked_row = filtered_df.loc[filtered_df["run_id"] == double_clicked_run_id]
        if not double_clicked_row.empty:
            # Double-click both opens the drill-down and populates
            # shared_filters.selected_pipeline for the Page 2 link. Single
            # click still just highlights a row -- no state changes there.
            set_selected_pipeline(double_clicked_row.iloc[0]["pipeline_name"])
            note_row_selected(double_clicked_run_id)
