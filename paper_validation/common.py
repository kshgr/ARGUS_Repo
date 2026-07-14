"""Shared, deterministic helpers for the paper validation analyses."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
OUTPUT_DIR = HERE / "output"
MASTER_PATH = REPO_ROOT / "rater_pack" / "sample_master_internal.csv"
RUN_DIR = REPO_ROOT / "runs" / "final_experiment_run"

MAPPINGS = {
    "primary": {1: 0, 2: 0, 3: 0, 4: 1, 5: 1},
    "strict": {1: 0, 2: 0, 3: 0, 4: 0, 5: 1},
    "lenient": {1: 0, 2: 0, 3: 1, 4: 1, 5: 1},
}


def ensure_output_dir() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return OUTPUT_DIR


def binary_map(values: pd.Series, mapping_name: str) -> pd.Series:
    """Map an ordinal 1--5 series without filling missing values."""
    if mapping_name not in MAPPINGS:
        raise KeyError(f"Unknown mapping: {mapping_name}")
    numeric = pd.to_numeric(values, errors="coerce")
    invalid = numeric.dropna()[~numeric.dropna().isin(MAPPINGS[mapping_name])]
    if not invalid.empty:
        raise ValueError(f"Scores outside 1--5: {sorted(invalid.unique())}")
    return numeric.map(MAPPINGS[mapping_name]).astype("Int64")


def json_cell(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def safe_kappa(a: pd.Series, b: pd.Series, weights: str | None = None) -> float:
    from sklearn.metrics import cohen_kappa_score

    pair = pd.DataFrame({"a": a, "b": b}).dropna()
    if len(pair) < 2 or pair["a"].nunique() < 2 and pair["b"].nunique() < 2:
        return float("nan")
    return float(cohen_kappa_score(pair["a"], pair["b"], weights=weights))


def raw_agreement(a: pd.Series, b: pd.Series) -> float:
    pair = pd.DataFrame({"a": a, "b": b}).dropna()
    return float((pair["a"] == pair["b"]).mean()) if len(pair) else float("nan")


def expected_binary_agreement(a: pd.Series, b: pd.Series) -> float:
    """Agreement expected from the two binary marginal distributions."""
    pair = pd.DataFrame({"a": a, "b": b}).dropna()
    if pair.empty:
        return float("nan")
    pa = pair["a"].value_counts(normalize=True).reindex([0, 1], fill_value=0.0)
    pb = pair["b"].value_counts(normalize=True).reindex([0, 1], fill_value=0.0)
    return float(pa[0] * pb[0] + pa[1] * pb[1])


def fleiss_kappa_binary(frame: pd.DataFrame) -> float:
    """Fleiss' kappa for a complete item-by-rater binary matrix."""
    if frame.isna().any().any():
        raise ValueError("Fleiss' kappa requires complete ratings")
    arr = frame.astype(int).to_numpy()
    n_raters = arr.shape[1]
    counts = np.column_stack(((arr == 0).sum(axis=1), (arr == 1).sum(axis=1)))
    p_item = ((counts**2).sum(axis=1) - n_raters) / (n_raters * (n_raters - 1))
    category_p = counts.sum(axis=0) / counts.sum()
    p_expected = float((category_p**2).sum())
    if np.isclose(p_expected, 1.0):
        return float("nan")
    return float((p_item.mean() - p_expected) / (1.0 - p_expected))


def deduplicate_rater(df: pd.DataFrame, evaluator: str, master_ids: set[str]) -> pd.DataFrame:
    """Keep sampled IDs only and collapse exact duplicate ratings; never impute."""
    work = df.copy()
    work["story_uid"] = work["story_uid"].where(work["story_uid"].notna(), None)
    work = work[work["story_uid"].isin(master_ids)].copy()
    work["overall_score"] = pd.to_numeric(work["overall_score"], errors="coerce")
    conflicts = work.groupby("story_uid")["overall_score"].nunique(dropna=False)
    conflicts = conflicts[conflicts > 1]
    if len(conflicts):
        raise ValueError(f"{evaluator} has conflicting duplicate ratings: {conflicts.index.tolist()}")
    work = work.drop_duplicates("story_uid", keep="first")
    if set(work["story_uid"]) != master_ids:
        missing = sorted(master_ids - set(work["story_uid"]))
        raise ValueError(f"{evaluator} is missing sampled IDs: {missing}")
    if work["overall_score"].isna().any():
        raise ValueError(f"{evaluator} has missing overall scores for sampled IDs")
    return work[["story_uid", "overall_score"]].rename(columns={"overall_score": evaluator})


def load_human_llm_frame() -> pd.DataFrame:
    """Load both LLM representations plus six existing human overall scores.

    ``LLM_judge_overall`` is the semantically matched holistic judge score.
    ``LLM_sampling_bucket`` is the legacy rounded sampling composite.
    ``LLM`` remains an explicit compatibility alias for the sampling bucket;
    canonical analyses must select one of the named source columns.
    """
    master = pd.read_csv(MASTER_PATH)
    if master["story_uid"].duplicated().any() or len(master) != 93:
        raise ValueError("Expected a unique 93-story sample master")
    master_ids = set(master["story_uid"])
    out = master[["story_uid", "judge_overall", "score_bucket"]].rename(columns={
        "judge_overall": "LLM_judge_overall",
        "score_bucket": "LLM_sampling_bucket",
    })
    out["LLM"] = out["LLM_sampling_bucket"]
    for i in range(1, 7):
        name = f"HE{i}"
        raw = pd.read_csv(REPO_ROOT / "rater_pack" / f"rater_{name}.csv")
        out = out.merge(deduplicate_rater(raw, name, master_ids), on="story_uid", validate="one_to_one")
    score_cols = ["LLM_judge_overall", "LLM_sampling_bucket", "LLM"] + [f"HE{i}" for i in range(1, 7)]
    for col in score_cols:
        out[col] = pd.to_numeric(out[col], errors="raise").astype(int)
        if not out[col].between(1, 5).all():
            raise ValueError(f"{col} contains scores outside 1--5")
    return out
