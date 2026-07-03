import streamlit as st

from app_pages import about_debug, all_runs, pipeline_detail
from state import init_shared_state, register_pages

st.set_page_config(
    page_title="ADF Pipeline Monitor — Demo",
    page_icon="🛰️",
    layout="wide",
)

init_shared_state()

with st.sidebar:
    st.markdown("### 🛰️ ADF Pipeline Monitor")
    st.caption("Capability demo — fabricated data only")
    st.divider()

# Pages are defined as callables (not files) so app_pages/ can share imports
# and helpers cleanly. The directory is deliberately NOT named "pages/" to
# avoid colliding with Streamlit's legacy pages/ auto-discovery convention,
# since navigation here is built explicitly via st.Page + st.navigation.
#
# url_path is set explicitly on every page: each app_pages/*.py module
# exposes a function named "render", and Streamlit infers a page's URL
# pathname from the callable's __name__ when url_path isn't given -- three
# pages named "render" would otherwise all collide on the same inferred path.
all_runs_page = st.Page(all_runs.render, title="All Runs", icon="📋", url_path="all-runs", default=True)
pipeline_detail_page = st.Page(pipeline_detail.render, title="Pipeline Detail", icon="🔍", url_path="pipeline-detail")
about_page = st.Page(about_debug.render, title="About / Session Debug", icon="ℹ️", url_path="about")

# Registered so components/drilldown.py can st.switch_page() to
# pipeline_detail_page without a circular import back to this module.
register_pages(
    {
        "all_runs": all_runs_page,
        "pipeline_detail": pipeline_detail_page,
        "about": about_page,
    }
)

nav = st.navigation([all_runs_page, pipeline_detail_page, about_page])
nav.run()
