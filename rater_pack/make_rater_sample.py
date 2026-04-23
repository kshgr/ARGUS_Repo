from __future__ import annotations

import math
import pandas as pd
from pathlib import Path

INPUT_CSV = Path("all_stories_scored_bucketed.csv")
OUTPUT_DIR = Path("rater_pack")
TARGET_SAMPLE_SIZE = 93
RANDOM_SEED = 42

RATER_NAMES = ["Rater1", "Rater2", "Rater3", "Rater4", "Rater5"]

# Human scoring columns to leave blank
HUMAN_METRICS = [
    "overall_score",
    "rate_clarity",
    "rate_ambiguity",
    "rate_completeness",
    "rate_testability",
    "rate_scope",
    "comments",
]

def proportional_allocation(counts: pd.Series, target_n: int) -> pd.Series:
    exact = counts / counts.sum() * target_n
    base = exact.apply(math.floor)
    remainders = exact - base

    allocated = base.copy()
    shortfall = target_n - allocated.sum()

    if shortfall > 0:
        for idx in remainders.sort_values(ascending=False).index[:shortfall]:
            allocated.loc[idx] += 1
    elif shortfall < 0:
        for idx in remainders.sort_values(ascending=True).index[:abs(shortfall)]:
            if allocated.loc[idx] > 0:
                allocated.loc[idx] -= 1

    return allocated.astype(int)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(INPUT_CSV)
df["score_bucket"] = pd.to_numeric(df["score_bucket"], errors="coerce")
df = df[df["score_bucket"].notna()].copy()
df["score_bucket"] = df["score_bucket"].astype(int)

bucket_counts = df["score_bucket"].value_counts().sort_index()
allocation = proportional_allocation(bucket_counts, TARGET_SAMPLE_SIZE)

parts = []
for bucket, n in allocation.items():
    subset = df[df["score_bucket"] == bucket]
    if n > len(subset):
        raise ValueError(f"Bucket {bucket}: requested {n}, only {len(subset)} available")
    parts.append(subset.sample(n=n, random_state=RANDOM_SEED))

sampled = pd.concat(parts, ignore_index=True)
sampled = sampled.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)
sampled["evaluation_order"] = range(1, len(sampled) + 1)

# Internal master file with true scores retained
sampled.to_csv(OUTPUT_DIR / "sample_master_internal.csv", index=False)

# Summary
allocation_df = pd.DataFrame({
    "score_bucket": allocation.index,
    "population_count": [bucket_counts[b] for b in allocation.index],
    "sample_count": allocation.values,
})
allocation_df.to_csv(OUTPUT_DIR / "sample_allocation_summary.csv", index=False)

# Blind rater sheet
rater_cols = [
    "evaluation_order",
    "story_uid",
    "display_story_id",
    "scenario_id",
    "problem_statement",
    "persona_text",
    "user_story",
    "acceptance_criteria_text",
    "nfrs_text",
]

rater_df = sampled[rater_cols].copy()

for col in HUMAN_METRICS:
    rater_df[col] = ""

rater_df.to_csv(OUTPUT_DIR / "rater_template.csv", index=False)

for name in RATER_NAMES:
    rater_df.to_csv(OUTPUT_DIR / f"ratings_{name}.csv", index=False)

print(f"Wrote sampled master to: {OUTPUT_DIR / 'sample_master_internal.csv'}")
print(f"Wrote allocation summary to: {OUTPUT_DIR / 'sample_allocation_summary.csv'}")
print(f"Wrote rater template to: {OUTPUT_DIR / 'rater_template.csv'}")
print(f"Wrote {len(RATER_NAMES)} rater sheets.")
print(allocation_df)