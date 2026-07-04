"""Date-range filter widget, isolated behind a single call site so the
underlying implementation (native st.date_input vs a community date-range
component) can be swapped without touching any filtering logic. Currently
stubbed to native st.date_input, plus a row of quick preset buttons
(Today / Yesterday / Last 7 days / ...) above it.

NOTE on the preset mechanism: st.segmented_control's selection persists in
session_state across reruns (it's a normal stateful widget), so its
on_change callback -- which only fires on a genuine new click, not on every
rerun -- writes the computed range into a one-shot override key
(_PRESET_OVERRIDE_KEY) rather than directly into shared state. render_date_
range_filter() consumes (pops) that override exactly once. Without this,
naively checking "is a preset selected" on every render would keep
force-overriding the date_input even after the user manually edited it --
the same class of bug already solved elsewhere in this app (see
components/table.py / components/drilldown.py's one-shot session_state
signal pattern).
"""

from datetime import date, timedelta

import streamlit as st

MIN_RANGE_DAYS = 120
_PRESET_KEY = "date_range_preset"
_PRESET_OVERRIDE_KEY = "_date_range_preset_override"

PRESETS = ["Today", "Yesterday", "Last 7 days", "Last 30 days", "Last 90 days"]


def _preset_range(preset: str) -> tuple[date, date]:
    today = date.today()
    if preset == "Today":
        return today, today
    if preset == "Yesterday":
        yesterday = today - timedelta(days=1)
        return yesterday, yesterday
    if preset == "Last 7 days":
        return today - timedelta(days=6), today
    if preset == "Last 30 days":
        return today - timedelta(days=29), today
    if preset == "Last 90 days":
        return today - timedelta(days=89), today
    return today, today


def _on_preset_selected() -> None:
    preset = st.session_state.get(_PRESET_KEY)
    if preset:
        st.session_state[_PRESET_OVERRIDE_KEY] = _preset_range(preset)


def render_date_range_filter(current_range: tuple[date, date]) -> tuple[date, date]:
    st.segmented_control(
        "Quick range",
        PRESETS,
        key=_PRESET_KEY,
        on_change=_on_preset_selected,
    )

    # One-shot: consumed exactly once, right after a preset is clicked, so
    # it doesn't keep overriding a subsequent manual date_input edit.
    preset_override = st.session_state.pop(_PRESET_OVERRIDE_KEY, None)
    effective_range = preset_override if preset_override else current_range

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
        value=effective_range,
        min_value=date.today() - timedelta(days=MIN_RANGE_DAYS),
        max_value=date.today(),
    )
    if isinstance(picked, tuple) and len(picked) == 2:
        return picked
    return effective_range
