"""Pure filtering/derived-state functions -- no Streamlit calls here.

apply_filters() is a pure AND-combination and holds no time-relative logic.
compute_needs_attention() is the one function in this module that reads
wall-clock "now" -- it must be called fresh on every render and must never
be wrapped in @st.cache_data (see data/generator.py docstring for why).
"""

import pandas as pd
from rapidfuzz import fuzz

FUZZY_MATCH_THRESHOLD = 65
LONG_RUNNING_THRESHOLD_MINUTES = 45
RECENT_FAILURE_THRESHOLD_HOURS = 4


def apply_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """filters keys: date_range (tuple[date, date]), status/environment/
    owner_team/trigger_type (list[str], empty/None = no restriction), and
    pipeline_search (str, fuzzy-matched against pipeline_name)."""
    result = df

    date_range = filters.get("date_range")
    if date_range and date_range[0] and date_range[1]:
        start, end = date_range
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end) + pd.Timedelta(days=1)  # inclusive of the end date
        result = result[(result["run_start"] >= start_ts) & (result["run_start"] < end_ts)]

    for column in ("status", "environment", "owner_team", "trigger_type"):
        selected = filters.get(column)
        if selected:
            result = result[result[column].isin(selected)]

    search_text = (filters.get("pipeline_search") or "").strip()
    if search_text:
        matching_names = _fuzzy_match_pipeline_names(result["pipeline_name"].unique().tolist(), search_text)
        result = result[result["pipeline_name"].isin(matching_names)]

    return result


def _fuzzy_match_pipeline_names(pipeline_names: list[str], search_text: str) -> list[str]:
    search_lower = search_text.lower()
    return [name for name in pipeline_names if fuzz.partial_ratio(search_lower, name.lower()) >= FUZZY_MATCH_THRESHOLD]


def compute_needs_attention(
    df: pd.DataFrame,
    long_running_threshold_minutes: int = LONG_RUNNING_THRESHOLD_MINUTES,
    recent_failure_threshold_hours: int = RECENT_FAILURE_THRESHOLD_HOURS,
) -> pd.DataFrame:
    """Adds needs_attention (bool) and needs_attention_reason columns,
    evaluated against pd.Timestamp.now() at call time."""
    df = df.copy()
    now = pd.Timestamp.now()

    is_long_running = (df["status"] == "InProgress") & (
        (now - df["run_start"]) > pd.Timedelta(minutes=long_running_threshold_minutes)
    )
    is_recent_failure = (df["status"] == "Failed") & (
        (now - df["last_updated"]) <= pd.Timedelta(hours=recent_failure_threshold_hours)
    )

    df["needs_attention"] = is_long_running | is_recent_failure
    df["needs_attention_reason"] = ""
    df.loc[is_long_running, "needs_attention_reason"] = "Long-running"
    df.loc[is_recent_failure & ~is_long_running, "needs_attention_reason"] = "Recently failed"

    return df
