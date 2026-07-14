"""Optional, topology-blind direct binary Gemini judgement of the existing sample.

No calls are made unless ``--run`` is supplied and Gemini credentials exist.
The threshold comparison uses the preregistered primary (>=4) compression.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import pandas as pd
from dotenv import load_dotenv
from sklearn.metrics import confusion_matrix

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from backend.config_loader import build_llm, load_experiment_config
try:
    from .common import MASTER_PATH, OUTPUT_DIR, REPO_ROOT, binary_map, ensure_output_dir, safe_kappa, raw_agreement
except ImportError:  # Direct script execution
    from common import MASTER_PATH, OUTPUT_DIR, REPO_ROOT, binary_map, ensure_output_dir, safe_kappa, raw_agreement


SYSTEM_PROMPT = """You are an impartial requirements-engineering evaluator.
Evaluate only the supplied user story, acceptance criteria, and NFRs. Do not use external
assumptions. A pass means the artifact is sufficiently clear/testable/bounded for engineering;
a fail means material clarification is needed. Return strict JSON only. You are not given and
must not infer prior scores, human ratings, generation method, topology, or score bucket."""

USER_TEMPLATE = """For every item, return exactly one object in the same order:
{{"sample_index": <integer>, "ambiguity_pass": <0|1>, "ambiguity_evidence": "<specific text evidence>",
"testability_pass": <0|1>, "testability_evidence": "<specific text evidence>",
"estimability_pass": <0|1>, "estimability_evidence": "<specific text evidence>"}}

Definitions:
- ambiguity_pass=1 only when wording and behavioral conditions have no material competing interpretation.
- testability_pass=1 only when acceptance criteria support objective, observable verification.
- estimability_pass=1 only when scope, entities, rules, dependencies, and boundaries are sufficiently defined to estimate.

Return {{"results": [objects]}}. Items:
{items}
"""


def blinded_items(sample: pd.DataFrame, start: int, stop: int) -> list[dict[str, object]]:
    subset = sample.iloc[start:stop]
    return [
        {
            "sample_index": int(i + 1),
            "user_story": row.user_story,
            "acceptance_criteria_text": row.acceptance_criteria_text,
            "nfrs_text": "" if pd.isna(row.nfrs_text) else row.nfrs_text,
        }
        for i, row in subset.iterrows()
    ]


def run_judge(batch_size: int = 10) -> pd.DataFrame:
    load_dotenv(REPO_ROOT / ".env")
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        raise RuntimeError("Gemini credentials are unavailable; optional direct judgement was not run")
    cfg = load_experiment_config(str(REPO_ROOT / "backend" / "configs.yaml"))
    role = cfg["llm"]["roles"]["judge"]
    if role.get("provider") != "gemini":
        raise RuntimeError("Configured judge is not Gemini")
    llm = build_llm({"roles": {"judge": role}})
    sample = pd.read_csv(MASTER_PATH)
    if len(sample) != 93 or sample.story_uid.nunique() != 93:
        raise AssertionError("Expected the existing unique 93-story sample")
    outputs = []
    for start in range(0, len(sample), batch_size):
        items = blinded_items(sample, start, min(start + batch_size, len(sample)))
        response = llm.call_json(
            role="judge",
            system_prompt=SYSTEM_PROMPT,
            user_prompt=USER_TEMPLATE.format(items=json.dumps(items, ensure_ascii=False)),
            max_output_tokens=6000,
        )
        parsed = response.json if response.json is not None else json.loads(response.text)
        batch = parsed.get("results", [])
        if len(batch) != len(items):
            raise ValueError(f"Direct judge returned {len(batch)} of {len(items)} requested items")
        outputs.extend(batch)
        print(f"Directly judged {len(outputs)}/93 stories")
    direct = pd.DataFrame(outputs)
    expected = list(range(1, 94))
    if sorted(direct.sample_index.tolist()) != expected:
        raise ValueError("Direct judge sample indices are missing or duplicated")
    for col in ["ambiguity_pass", "testability_pass", "estimability_pass"]:
        direct[col] = pd.to_numeric(direct[col], errors="raise").astype(int)
        if not direct[col].isin([0, 1]).all():
            raise ValueError(f"{col} is not binary")
    direct = sample[["story_uid"]].reset_index(drop=True).join(
        direct.sort_values("sample_index").reset_index(drop=True)
    )
    direct.insert(1, "judge_model", role["model"])
    direct.to_csv(OUTPUT_DIR / "direct_binary_llm_93.csv", index=False)
    return direct


def compare(direct: pd.DataFrame | None = None) -> None:
    if direct is None:
        path = OUTPUT_DIR / "direct_binary_llm_93.csv"
        if not path.exists():
            raise FileNotFoundError("No direct binary results exist; run with --run first")
        direct = pd.read_csv(path)
    sample = pd.read_csv(MASTER_PATH)
    score_cols = {
        "ambiguity": "metric_unambiguous",
        "testability": "ac_ac_testability",
        "estimability": "metric_estimable",
    }
    joined = sample[["story_uid", *score_cols.values()]].merge(direct, on="story_uid", validate="one_to_one")
    summary, examples = [], []
    for metric, score_col in score_cols.items():
        compressed = binary_map(joined[score_col], "primary").astype(int)
        observed = joined[f"{metric}_pass"].astype(int)
        tn, fp, fn, tp = confusion_matrix(observed, compressed, labels=[0, 1]).ravel()
        summary.append({
            "metric": metric, "mapping": "primary_scores_ge_4", "n": len(joined),
            "cohens_kappa": safe_kappa(observed, compressed),
            "raw_agreement": raw_agreement(observed, compressed),
            "tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "disagreement_count": int((observed != compressed).sum()),
            "disagreement_rate": float((observed != compressed).mean()),
        })
        for score in range(1, 6):
            mask = joined[score_col] == score
            summary[-1][f"score_{score}_n"] = int(mask.sum())
            summary[-1][f"score_{score}_disagreement_rate"] = float((observed[mask] != compressed[mask]).mean()) if mask.any() else float("nan")
        mismatch = joined.loc[observed != compressed, ["story_uid", score_col, f"{metric}_pass", f"{metric}_evidence"]].copy()
        mismatch.insert(1, "metric", metric)
        mismatch = mismatch.rename(columns={score_col: "original_ordinal_score", f"{metric}_pass": "direct_binary_pass", f"{metric}_evidence": "direct_evidence"})
        mismatch["compressed_primary_pass"] = binary_map(mismatch["original_ordinal_score"], "primary").astype(int)
        examples.append(mismatch)
    pd.DataFrame(summary).to_csv(OUTPUT_DIR / "compressed_vs_direct_binary.csv", index=False)
    pd.concat(examples, ignore_index=True).to_csv(OUTPUT_DIR / "binary_disagreement_examples.csv", index=False)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="make Gemini calls for the 93-story sample")
    parser.add_argument("--compare-only", action="store_true", help="compare an existing direct output")
    parser.add_argument("--batch-size", type=int, default=10)
    args = parser.parse_args()
    ensure_output_dir()
    if args.run:
        compare(run_judge(args.batch_size))
    elif args.compare_only:
        compare()
    else:
        print("Optional analysis skipped. Supply --run to make Gemini calls when credentials are available.")


if __name__ == "__main__":
    main()
