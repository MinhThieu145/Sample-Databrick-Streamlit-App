"""Row detail modal, triggered by AgGrid row selection on the All Runs page.

Dialog opening is driven by session_state flags (show_drilldown +
last_selected_run_id), never invoked directly inline with the grid call --
this decouples the dialog's lifecycle from AgGrid's own rerun noise (see
components/table.py docstring). The page's render() should:
  1. call maybe_show_drilldown(full_df) near the top, before building the
     grid, so a pending open-request from the previous rerun is honored.
  2. after reading the grid's selection, call note_row_selected(run_id) for
     a new selection -- this sets the flags and forces exactly one rerun.

KNOWN EDGE CASE (verify live, not exercised without running the app):
dismissing the dialog via the native X / Escape closes it client-side but
does not, by itself, clear show_drilldown in session_state (there is no
callback hook for that dismissal). If some other full-script rerun happens
afterward before the user re-selects a row, the dialog could reopen showing
the previous run. The explicit "Close" button below is the one guaranteed
clean-close path (it clears the flag and calls st.rerun()). If X/Escape
dismiss-then-reopen turns out to be a real annoyance when this is run
locally, the fix is to clear show_drilldown at the top of the page's
render() whenever build_and_render_grid's reported selection no longer
contains last_selected_run_id.

Visual styling note: the status badge below uses the same
":color-badge[label]" Markdown directive as the table's status pill. This
is NOT a link (no href), so it doesn't trigger Streamlit's "links always
open a new tab" behavior -- that only affects actual Markdown links.
"""

import streamlit as st

from state import get_page, set_selected_pipeline
from utils.formatting import format_timestamp
from utils.urls import build_adf_url

SHOW_DRILLDOWN_KEY = "show_drilldown"
LAST_SELECTED_RUN_ID_KEY = "last_selected_run_id"

BADGE_COLOR = {
    "Succeeded": "green",
    "Failed": "red",
    "InProgress": "orange",
    "Cancelled": "gray",
    "Queued": "blue",
}

STATUS_ICONS = {
    "Succeeded": "✅",
    "Failed": "❌",
    "InProgress": "🔄",
    "Cancelled": "⏸️",
    "Queued": "⏳",
}


def _status_badge(status: str) -> str:
    color = BADGE_COLOR.get(status, "gray")
    icon = STATUS_ICONS.get(status, "")
    return f":{color}-badge[{icon} {status}]"


def note_row_selected(run_id: str) -> None:
    """Call when the grid reports a (possibly new) selected run_id."""
    if st.session_state.get(LAST_SELECTED_RUN_ID_KEY) == run_id and st.session_state.get(SHOW_DRILLDOWN_KEY):
        return
    st.session_state[LAST_SELECTED_RUN_ID_KEY] = run_id
    st.session_state[SHOW_DRILLDOWN_KEY] = True
    st.rerun()


def maybe_show_drilldown(full_df) -> None:
    """full_df must be the FULL unfiltered cached dataset, not the current
    filtered view -- a rerun sibling (same run_group_id) may fall outside
    the active filters and must still be discoverable here."""
    if st.session_state.get(SHOW_DRILLDOWN_KEY):
        run_id = st.session_state.get(LAST_SELECTED_RUN_ID_KEY)
        if run_id:
            _show_run_detail_dialog(run_id, full_df)


def _close_dialog() -> None:
    st.session_state[SHOW_DRILLDOWN_KEY] = False


@st.dialog("Run Details")
def _show_run_detail_dialog(run_id, full_df) -> None:
    matches = full_df[full_df["run_id"] == run_id]
    if matches.empty:
        st.warning("This run is no longer available in the demo dataset.")
        if st.button("Close", icon=":material/close:"):
            _close_dialog()
            st.rerun()
        return

    run = matches.iloc[0]

    st.markdown(f"### {run['pipeline_name']}")
    st.markdown(_status_badge(run["status"]))

    with st.container(border=True):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f":material/dns: **Environment:** {run['environment']}")
            st.markdown(f":material/group: **Owner team:** {run['owner_team']}")
            st.markdown(f":material/bolt: **Trigger type:** {run['trigger_type']}")
            st.markdown(f":material/person: **Invoked by:** {run['invoked_by']}")
        with col2:
            st.markdown(f":material/schedule: **Run start:** {format_timestamp(run['run_start'])}")
            st.markdown(f":material/event_available: **Run end:** {format_timestamp(run['run_end'])}")
            st.markdown(f":material/update: **Last updated:** {format_timestamp(run['last_updated'])}")
            st.markdown(f":material/tag: **Run group:** `{run['run_group_id']}`")

    if run["status"] == "Failed" and run["error_message"]:
        st.markdown(":red-badge[:material/error: Error]")
        with st.container(border=True):
            st.code(run["error_message"], language="text")

    reruns = full_df[(full_df["run_group_id"] == run["run_group_id"]) & (full_df["run_id"] != run_id)]
    if not reruns.empty:
        st.markdown("**Other runs in this group**")
        with st.container(border=True):
            for _, sibling in reruns.sort_values("run_start").iterrows():
                st.markdown(f"{format_timestamp(sibling['run_start'])} — {_status_badge(sibling['status'])}")

    st.divider()

    adf_url = build_adf_url(run_id)
    st.link_button("Open in ADF Studio (placeholder)", adf_url, icon=":material/open_in_new:")

    action_col1, action_col2 = st.columns(2)
    with action_col1:
        if st.button("View all runs for this pipeline", type="primary", icon=":material/arrow_forward:"):
            set_selected_pipeline(run["pipeline_name"])
            _close_dialog()
            st.switch_page(get_page("pipeline_detail"))
    with action_col2:
        if st.button("Close", icon=":material/close:"):
            _close_dialog()
            st.rerun()
