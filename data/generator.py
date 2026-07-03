"""Fabricated pipeline-run dataset generator.

generate_dataset() must return ONLY immutable, deterministic fabricated
facts. It is wrapped in @st.cache_data, so anything computed relative to
wall-clock "now" (e.g. a "needs attention: long-running" flag) must NOT be
baked in here -- it would freeze stale for the life of the app process.
That recomputation instead lives in utils.filtering.compute_needs_attention,
which is called fresh on every render.
"""

import random
import uuid
from datetime import timedelta

import numpy as np
import pandas as pd
import streamlit as st

from data.lookups import ERROR_MESSAGES, INVOKED_BY_NAMES, LOOKUPS, STATUS_WEIGHTS, PIPELINE_NAMES

DAYS_OF_HISTORY = 60
STATUSES = list(STATUS_WEIGHTS.keys())
STATUS_PROBS = list(STATUS_WEIGHTS.values())
RERUN_STATUS_PROBS = [0.80, 0.08, 0.02, 0.02, 0.08]  # biased toward Succeeded: reruns tell a recovery story


def _pipeline_duration_bias_minutes(pipeline_name: str) -> int:
    """Stable (non-hash-randomized) per-pipeline duration bias for variety."""
    stable_value = sum(ord(c) for c in pipeline_name)
    return 5 + (stable_value % 20)


def _sample_run_start(rng: np.random.Generator, now: pd.Timestamp) -> pd.Timestamp:
    day_offset = int(rng.integers(0, DAYS_OF_HISTORY))
    candidate_date = (now - timedelta(days=day_offset)).normalize()
    # ~80% weekday bias: nudge weekend dates back to the preceding Friday
    if candidate_date.weekday() >= 5 and rng.random() < 0.7:
        candidate_date = candidate_date - timedelta(days=(candidate_date.weekday() - 4))
    hour = int(np.clip(rng.normal(loc=13, scale=4), 0, 23))
    minute = int(rng.integers(0, 60))
    second = int(rng.integers(0, 60))
    return candidate_date + timedelta(hours=hour, minutes=minute, seconds=second)


def _build_row(
    rng: np.random.Generator,
    pipeline_name: str,
    status: str,
    environment: str,
    owner_team: str,
    trigger_type: str,
    run_start: pd.Timestamp,
    run_group_id: str,
    now: pd.Timestamp,
) -> dict:
    duration_multiplier = {
        "Succeeded": 1.0,
        "Failed": 0.55,
        "Cancelled": 0.35,
        "InProgress": 1.0,
        "Queued": 1.0,
    }[status]
    base_seconds = _pipeline_duration_bias_minutes(pipeline_name) * 60 * duration_multiplier
    duration_seconds = int(rng.lognormal(mean=np.log(max(base_seconds, 30)), sigma=0.35))

    if status in ("Succeeded", "Failed", "Cancelled"):
        run_end = run_start + timedelta(seconds=duration_seconds)
        last_updated = run_end
    elif status == "InProgress":
        run_end = pd.NaT
        duration_seconds = None
        last_updated = now - timedelta(minutes=int(rng.integers(0, 5)))
    else:  # Queued
        run_end = pd.NaT
        duration_seconds = None
        last_updated = run_start + timedelta(minutes=int(rng.integers(0, 3)))

    error_message = random.choice(ERROR_MESSAGES) if status == "Failed" else None

    return {
        "run_id": str(uuid.uuid4()),
        "pipeline_name": pipeline_name,
        "status": status,
        "environment": environment,
        "owner_team": owner_team,
        "trigger_type": trigger_type,
        "run_start": run_start,
        "run_end": run_end,
        "duration_seconds": duration_seconds,
        "error_message": error_message,
        "run_group_id": run_group_id,
        "invoked_by": random.choice(INVOKED_BY_NAMES),
        "last_updated": last_updated,
    }


def _seed_attention_rows(now: pd.Timestamp) -> list[dict]:
    """Hand-authored rows that reliably trip 'needs attention' regardless of
    when the demo is actually run, per spec -- not left to random chance."""
    seeded = []

    for hours_ago in (3.5, 4.0, 5.0, 6.0):
        run_start = now - timedelta(hours=hours_ago)
        seeded.append(
            {
                "run_id": str(uuid.uuid4()),
                "pipeline_name": random.choice(PIPELINE_NAMES),
                "status": "InProgress",
                "environment": random.choice(LOOKUPS["environment"]),
                "owner_team": random.choice(LOOKUPS["owner_team"]),
                "trigger_type": random.choice(LOOKUPS["trigger_type"]),
                "run_start": run_start,
                "run_end": pd.NaT,
                "duration_seconds": None,
                "error_message": None,
                "run_group_id": str(uuid.uuid4()),
                "invoked_by": random.choice(INVOKED_BY_NAMES),
                "last_updated": now - timedelta(minutes=random.randint(1, 4)),
            }
        )

    for hours_ago in (0.5, 1.5, 2.5):
        run_start = now - timedelta(hours=hours_ago, minutes=random.randint(5, 20))
        duration_seconds = random.randint(120, 600)
        run_end = run_start + timedelta(seconds=duration_seconds)
        seeded.append(
            {
                "run_id": str(uuid.uuid4()),
                "pipeline_name": random.choice(PIPELINE_NAMES),
                "status": "Failed",
                "environment": random.choice(LOOKUPS["environment"]),
                "owner_team": random.choice(LOOKUPS["owner_team"]),
                "trigger_type": random.choice(LOOKUPS["trigger_type"]),
                "run_start": run_start,
                "run_end": run_end,
                "duration_seconds": duration_seconds,
                "error_message": random.choice(ERROR_MESSAGES),
                "run_group_id": str(uuid.uuid4()),
                "invoked_by": random.choice(INVOKED_BY_NAMES),
                "last_updated": run_end,
            }
        )

    return seeded


@st.cache_data(show_spinner=False)
def generate_dataset(seed: int = 42, n_base_runs: int = 180) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    random.seed(seed)
    now = pd.Timestamp.now()

    primary_rows = []
    for _ in range(n_base_runs):
        pipeline_name = random.choice(PIPELINE_NAMES)
        status = rng.choice(STATUSES, p=STATUS_PROBS)
        environment = random.choice(LOOKUPS["environment"])
        owner_team = random.choice(LOOKUPS["owner_team"])
        trigger_type = random.choice(LOOKUPS["trigger_type"])
        run_start = _sample_run_start(rng, now)
        run_group_id = str(uuid.uuid4())
        primary_rows.append(
            _build_row(rng, pipeline_name, status, environment, owner_team, trigger_type, run_start, run_group_id, now)
        )

    # Rerun chains for ~15-20% of primary runs, biased toward Failed ones.
    failed_rows = [r for r in primary_rows if r["status"] == "Failed"]
    other_rows = [r for r in primary_rows if r["status"] != "Failed"]
    random.shuffle(failed_rows)
    random.shuffle(other_rows)
    target_rerun_count = int(len(primary_rows) * 0.18)
    rerun_sources = (failed_rows + other_rows)[:target_rerun_count]

    rerun_rows = []
    for source_row in rerun_sources:
        n_reruns = 1 if rng.random() < 0.7 else 2
        prev_row = source_row
        for _ in range(n_reruns):
            gap = timedelta(minutes=int(rng.integers(5, 45)))
            base_time = prev_row["run_end"] if pd.notna(prev_row["run_end"]) else prev_row["run_start"] + timedelta(minutes=30)
            rerun_start = base_time + gap
            rerun_status = rng.choice(STATUSES, p=RERUN_STATUS_PROBS)
            rerun_row = _build_row(
                rng,
                source_row["pipeline_name"],
                rerun_status,
                source_row["environment"],
                source_row["owner_team"],
                "Manual",
                rerun_start,
                source_row["run_group_id"],
                now,
            )
            rerun_rows.append(rerun_row)
            prev_row = rerun_row

    all_rows = primary_rows + rerun_rows + _seed_attention_rows(now)

    df = pd.DataFrame(all_rows)
    df["run_start"] = pd.to_datetime(df["run_start"])
    df["run_end"] = pd.to_datetime(df["run_end"])
    df["last_updated"] = pd.to_datetime(df["last_updated"])
    df = df.sort_values("run_start").reset_index(drop=True)
    return df
