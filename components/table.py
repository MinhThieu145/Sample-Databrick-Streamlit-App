"""Shared AgGrid table component, reused by the All Runs and Pipeline Detail
pages. Expects df to already be filtered and to have needs_attention /
needs_attention_reason columns (see utils.filtering.compute_needs_attention).

NOTE on update_on: AgGrid's default update behavior reruns Streamlit on far
more than row selection (sorting, filtering, any model change). Combined
with the st.dialog drill-down, that causes a known "dialog won't close /
selection re-triggers" bug class. update_on=["selectionChanged"] is the
deliberate fix -- do not add modelChanged/filterChanged/sortChanged here.

NOTE on selected-row shape: the exact return shape of AgGrid(...) (dict-key
vs attribute access; DataFrame vs list[dict] for selected rows) has varied
across streamlit-aggrid releases. extract_selected_rows() below normalizes
defensively across both variations -- if a newer/older pinned version
changes this again, adjust only that one function.
"""

import pandas as pd
import streamlit as st
from st_aggrid import AgGrid, GridOptionsBuilder, JsCode

from data.lookups import STATUS_ICONS
from utils.formatting import format_duration, format_timestamp, truncate

ROW_STYLE_JS = JsCode(
    """
    function(params) {
        let style = {};
        if (params.data.status === 'Failed') {
            style.backgroundColor = '#FDECEC';
        } else if (params.data.status === 'Succeeded') {
            style.backgroundColor = '#EAF7EE';
        } else if (params.data.status === 'InProgress') {
            style.backgroundColor = '#FFF6E0';
        } else if (params.data.status === 'Cancelled') {
            style.backgroundColor = '#F1F1F1';
        }
        if (params.data.needs_attention) {
            style.borderLeft = '4px solid #DC2626';
        }
        return style;
    }
    """
)

DISPLAY_COLUMNS = [
    "run_id",
    "run_group_id",
    "status_icon",
    "attention_badge",
    "pipeline_name",
    "status",
    "environment",
    "owner_team",
    "trigger_type",
    "run_start_display",
    "duration_display",
    "error_message_display",
    "error_message",
    "needs_attention",
]


def _build_display_frame(df: pd.DataFrame) -> pd.DataFrame:
    display = df.copy()
    display["status_icon"] = display["status"].map(STATUS_ICONS).fillna("")
    display["attention_badge"] = display["needs_attention"].map(lambda flag: "⚠️" if flag else "")
    display["run_start_display"] = display["run_start"].apply(format_timestamp)
    display["duration_display"] = display["duration_seconds"].apply(format_duration)
    display["error_message_display"] = display["error_message"].fillna("").apply(lambda text: truncate(text, 50))
    return display


def extract_selected_rows(response) -> list:
    """Normalizes selected rows across streamlit-aggrid API variations."""
    selected = getattr(response, "selected_rows", None)
    if selected is None and isinstance(response, dict):
        selected = response.get("selected_rows")
    if selected is None:
        return []
    if isinstance(selected, pd.DataFrame):
        return selected.to_dict("records")
    return list(selected)


def build_and_render_grid(df: pd.DataFrame, key: str, page_size: int = 25):
    """Renders the AgGrid table. Returns the raw grid response object from
    this run; use extract_selected_rows(response) to read the selection."""
    if df.empty:
        st.info("No runs match your filters.")
        return None

    display = _build_display_frame(df)[DISPLAY_COLUMNS]

    gb = GridOptionsBuilder.from_dataframe(display)
    gb.configure_default_column(resizable=True, sortable=True, filter=False)
    gb.configure_column("run_id", hide=True)
    gb.configure_column("run_group_id", hide=True)
    gb.configure_column("needs_attention", hide=True)
    gb.configure_column("error_message", hide=True)
    gb.configure_column("status_icon", header_name="", width=50, sortable=False)
    gb.configure_column("attention_badge", header_name="⚠", width=50, sortable=False)
    gb.configure_column("pipeline_name", header_name="Pipeline", width=220)
    gb.configure_column("status", header_name="Status", width=110)
    gb.configure_column("environment", header_name="Env", width=90)
    gb.configure_column("owner_team", header_name="Owner Team", width=160)
    gb.configure_column("trigger_type", header_name="Trigger", width=130)
    gb.configure_column("run_start_display", header_name="Run Start", width=160)
    gb.configure_column("duration_display", header_name="Duration", width=110)
    gb.configure_column(
        "error_message_display",
        header_name="Error",
        width=260,
        tooltipField="error_message",
    )

    gb.configure_selection(selection_mode="single", use_checkbox=False)
    gb.configure_pagination(paginationAutoPageSize=False, paginationPageSize=page_size)
    gb.configure_grid_options(getRowStyle=ROW_STYLE_JS)

    grid_options = gb.build()

    return AgGrid(
        display,
        gridOptions=grid_options,
        update_on=["selectionChanged"],
        allow_unsafe_jscode=True,
        theme="alpine",
        height=520,
        key=key,
    )
