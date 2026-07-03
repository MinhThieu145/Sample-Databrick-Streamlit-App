import plotly.express as px
import streamlit as st

from components.drilldown import maybe_show_drilldown, note_row_selected
from components.table import build_and_render_grid, extract_double_clicked_run_id
from data.generator import generate_dataset
from state import get_shared_filters, set_selected_pipeline
from utils.filtering import compute_needs_attention

STATUS_COLORS = {
    "Succeeded": "#16A34A",
    "Failed": "#DC2626",
    "InProgress": "#D97706",
    "Cancelled": "#6B7280",
    "Queued": "#2563EB",
}


def render() -> None:
    # Cached after the first call anywhere in the app (see data/generator.py)
    # -- this spinner only shows if a user deep-links here before visiting
    # All Runs first.
    with st.spinner("Generating demo pipeline run data..."):
        full_df = generate_dataset()

    # Same double-click-to-open drill-down as All Runs, reusing the same
    # generic helpers (see components/drilldown.py).
    maybe_show_drilldown(full_df)

    shared_filters = get_shared_filters()

    st.title("Pipeline Detail")

    available_pipelines = sorted(full_df["pipeline_name"].unique().tolist())
    selected_pipeline = shared_filters.get("selected_pipeline")
    if selected_pipeline not in available_pipelines:
        selected_pipeline = None

    if selected_pipeline:
        st.caption(f"Arrived pre-filtered from All Runs — showing **{selected_pipeline}**.")
    else:
        st.caption("No pipeline selected yet — pick one below. This page also works standalone.")

    default_index = available_pipelines.index(selected_pipeline) if selected_pipeline else 0
    picked = st.selectbox("Pipeline", options=available_pipelines, index=default_index)
    if picked != selected_pipeline:
        set_selected_pipeline(picked)
        selected_pipeline = picked

    pipeline_df = full_df[full_df["pipeline_name"] == selected_pipeline].copy()
    pipeline_df = compute_needs_attention(pipeline_df)

    if pipeline_df.empty:
        st.info("No runs found for this pipeline.")
        return

    st.subheader("Duration trend")
    trend_df = pipeline_df.dropna(subset=["duration_seconds"]).sort_values("run_start")
    if not trend_df.empty:
        fig = px.scatter(
            trend_df,
            x="run_start",
            y="duration_seconds",
            color="status",
            color_discrete_map=STATUS_COLORS,
            labels={"run_start": "Run start", "duration_seconds": "Duration (seconds)"},
        )
        # st.plotly_chart is core Streamlit (not a third-party component),
        # chosen over st.line_chart so runs can be colored by status.
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No completed runs yet to chart for this pipeline.")

    st.subheader("Run history")
    grid_key = f"pipeline_detail_grid_{selected_pipeline}"
    response = build_and_render_grid(pipeline_df, key=grid_key)
    double_clicked_run_id = extract_double_clicked_run_id(response, state_key=grid_key)
    if double_clicked_run_id:
        note_row_selected(double_clicked_run_id)
