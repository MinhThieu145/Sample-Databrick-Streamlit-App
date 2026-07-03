"""Presentation-only helpers -- no filtering/business logic here."""

import pandas as pd


def format_duration(duration_seconds) -> str:
    if duration_seconds is None or pd.isna(duration_seconds):
        return "—"
    total_seconds = int(duration_seconds)
    minutes, seconds = divmod(total_seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}h {minutes}m {seconds}s"
    if minutes:
        return f"{minutes}m {seconds}s"
    return f"{seconds}s"


def format_timestamp(value) -> str:
    if value is None or pd.isna(value):
        return "—"
    return pd.Timestamp(value).strftime("%Y-%m-%d %H:%M:%S")


def truncate(text: str, max_length: int = 60) -> str:
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[: max_length - 1].rstrip() + "…"
