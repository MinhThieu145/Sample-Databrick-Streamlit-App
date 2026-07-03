"""Date-range filter widget, isolated behind a single call site so the
underlying implementation (native st.date_input vs a community date-range
component) can be swapped without touching any filtering logic. Currently
stubbed to native st.date_input.
"""

from datetime import date, timedelta

import streamlit as st

MIN_RANGE_DAYS = 120


def render_date_range_filter(current_range: tuple[date, date]) -> tuple[date, date]:
    # TODO: swap in a community date-range-picker component here (e.g.
    # `streamlit-date-picker`, already listed in requirements.txt) for a
    # nicer single-widget control -- deliberately left as native
    # st.date_input for now since the component's actual rendering/return
    # shape needs to be eyeballed by running the app locally (not done in
    # this build session) before committing to it over this fallback.
    # Whatever implementation is used must keep returning a plain
    # (date, date) tuple so callers (utils.filtering.apply_filters) never
    # need to change. Example shape to try:
    #
    #   from streamlit_date_picker import date_range_picker, PickerType
    #   result = date_range_picker(picker_type=PickerType.date,
    #                               start=current_range[0], end=current_range[1],
    #                               key="all_runs_date_range")
    #   # then normalize whatever `result` actually returns to (date, date)
    picked = st.date_input(
        "Date range",
        value=current_range,
        min_value=date.today() - timedelta(days=MIN_RANGE_DAYS),
        max_value=date.today(),
    )
    if isinstance(picked, tuple) and len(picked) == 2:
        return picked
    return current_range
