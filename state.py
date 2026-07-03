"""Shared cross-page state.

Two distinct shared session_state keys exist in this app:

- st.session_state["shared_filters"]: date range + selected pipeline name.
  Read/written by the "All Runs" and "Pipeline Detail" pages -- pages that
  read/write this key are considered linked; anything else is page-local.
  The "About / Session Debug" page only reads it to display it, so it stays
  functionally independent while still proving the state is shared.

- st.session_state["_pages"]: a registry of st.Page objects, keyed by name,
  so components (e.g. the drill-down dialog) can call st.switch_page() on a
  callable-defined page without a circular import back to app.py. This is
  navigation plumbing, not a filter -- kept separate from shared_filters.
"""

from datetime import date, timedelta
from typing import Optional

import streamlit as st

SHARED_FILTERS_KEY = "shared_filters"
PAGES_REGISTRY_KEY = "_pages"
DEFAULT_DATE_RANGE_DAYS = 60


def init_shared_state() -> None:
    """Must run before st.navigation(...) so both linked pages see a
    consistent shape on their very first render."""
    if SHARED_FILTERS_KEY not in st.session_state:
        today = date.today()
        st.session_state[SHARED_FILTERS_KEY] = {
            "date_range": (today - timedelta(days=DEFAULT_DATE_RANGE_DAYS), today),
            "selected_pipeline": None,
        }
    st.session_state.setdefault(PAGES_REGISTRY_KEY, {})


def register_pages(pages: dict) -> None:
    st.session_state[PAGES_REGISTRY_KEY].update(pages)


def get_page(name: str):
    return st.session_state[PAGES_REGISTRY_KEY][name]


def get_shared_filters() -> dict:
    return st.session_state[SHARED_FILTERS_KEY]


def set_selected_pipeline(pipeline_name: Optional[str]) -> None:
    st.session_state[SHARED_FILTERS_KEY]["selected_pipeline"] = pipeline_name


def set_date_range(start: date, end: date) -> None:
    st.session_state[SHARED_FILTERS_KEY]["date_range"] = (start, end)
