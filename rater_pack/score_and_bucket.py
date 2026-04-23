from __future__ import annotations

import pandas as pd
from pathlib import Path

INPUT_CSV = Path("all_stories_extracted.csv")
OUTPUT_CSV = Path("all_stories_scored_bucketed.csv")
BUCKET_SUMMARY_CSV = Path("bucket_summary.csv")

# Choose one:
USE_MANUAL_METRIC_MEAN = True

# If True, overall score = average of these columns
SELECTED_COLUMNS = [
    "metric_well_formed",
    "metric_atomic",
    "metric_conceptually_sound",
    "metric_unambiguous",
    "metric_estimable",
]

def clamp_bucket(x):
    if pd.isna(x):
        return None
    x = max(1.0, min(5.0, float(x)))
    return int(round(x))

df = pd.read_csv(INPUT_CSV)

if USE_MANUAL_METRIC_MEAN:
    missing = [c for c in SELECTED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns for manual mean: {missing}")
    for c in SELECTED_COLUMNS:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["sampling_score"] = df[SELECTED_COLUMNS].mean(axis=1)
else:
    df["sampling_score"] = pd.to_numeric(df["judge_overall"], errors="coerce")

df["score_bucket"] = df["sampling_score"].apply(clamp_bucket)

df = df[df["score_bucket"].notna()].copy()
df["score_bucket"] = df["score_bucket"].astype(int)

summary = (
    df.groupby("score_bucket")
      .size()
      .reset_index(name="count")
      .sort_values("score_bucket")
)

df.to_csv(OUTPUT_CSV, index=False)
summary.to_csv(BUCKET_SUMMARY_CSV, index=False)

print(f"Wrote scored file to {OUTPUT_CSV}")
print(f"Wrote bucket summary to {BUCKET_SUMMARY_CSV}")
print(summary)