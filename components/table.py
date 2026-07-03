"""Shared AgGrid table component, reused by the All Runs and Pipeline Detail
pages. Expects df to already be filtered and to have needs_attention /
needs_attention_reason columns (see utils.filtering.compute_needs_attention).

NOTE on open-detail trigger: opening the drill-down is driven by a
double-click, not row selection. A hidden virtual column ("open_signal")
is written by a grid-level onCellDoubleClicked JS handler via
params.node.setDataValue(...) -- this mirrors the streamlit-aggrid
maintainer's own recommended pattern for handling double-clicks
(see 82_Handling_Grid_events.py in PablocFonseca/streamlit-aggrid-examples),
and is more reliable than relying on update_on=["cellClicked"] directly,
which is documented as flaky in streamlit-aggrid >=1.1.3
(PablocFonseca/streamlit-aggrid#316). update_on=["cellValueChanged"] is
therefore both narrower AND safer than the old ["selectionChanged"]
approach: since no column here is editable, the ONLY thing that can ever
trigger cellValueChanged is our own setDataValue call -- sorting/filtering
no longer cause any Python round-trip at all. Row selection
(configure_selection) is kept purely for the cosmetic single-click
highlight; no Python logic is tied to it.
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

ON_CELL_DOUBLE_CLICKED_JS = JsCode(
    """
    function(params) {
        params.node.setDataValue('open_signal', Date.now());
    }
    """
)

DISPLAY_COLUMNS = [
    "run_id",
    "run_group_id",
    "open_signal",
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
    display["open_signal"] = 0.0
    display["status_icon"] = display["status"].map(STATUS_ICONS).fillna("")
    display["attention_badge"] = display["needs_attention"].map(lambda flag: "⚠️" if flag else "")
    display["run_start_display"] = display["run_start"].apply(format_timestamp)
    display["duration_display"] = display["duration_seconds"].apply(format_duration)
    display["error_message_display"] = display["error_message"].fillna("").apply(lambda text: truncate(text, 50))
    return display


def extract_double_clicked_run_id(response, state_key: str):
    """Detects a genuine new double-click via the open_signal virtual column
    (see module docstring). Returns the double-clicked row's run_id, or
    None if nothing new happened on this rerun."""
    if response is None:
        return None
    data = getattr(response, "data", None)
    if data is None or data.empty or "open_signal" not in data.columns:
        return None

    max_row = data.loc[data["open_signal"].idxmax()]
    max_signal = max_row["open_signal"]
    if not max_signal:
        return None

    last_seen_key = f"_last_open_signal_{state_key}"
    last_seen = st.session_state.get(last_seen_key, 0.0)
    if max_signal > last_seen:
        st.session_state[last_seen_key] = max_signal
        return max_row["run_id"]
    return None


def build_and_render_grid(df: pd.DataFrame, key: str, page_size: int = 25):
    """Renders the AgGrid table. Returns the raw grid response object from
    this run; use extract_double_clicked_run_id(response, key) to detect a
    double-click-to-open request."""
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
    gb.configure_column("open_signal", hide=True, editable=False)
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
    gb.configure_grid_options(
        getRowStyle=ROW_STYLE_JS,
        onCellDoubleClicked=ON_CELL_DOUBLE_CLICKED_JS,
    )

    grid_options = gb.build()

    return AgGrid(
        display,
        gridOptions=grid_options,
        update_on=["cellValueChanged"],
        allow_unsafe_jscode=True,
        theme="alpine",
        height=520,
        key=key,
    )
