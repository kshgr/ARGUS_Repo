"""Compare AQUSA unambiguity with the dedicated ambiguity assessment.

Both ordinal scales are higher-is-better (5 = no ambiguity). The AQUSA
criterion remains the declared source for the three-metric composite; the
dedicated assessment is reported alongside it, not substituted post hoc.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

try:
    from .common import MAPPINGS, OUTPUT_DIR, binary_map, ensure_output_dir, expected_binary_agreement, raw_agreement, safe_kappa
    from .extract_three_metric_scores import main as extract_main
except ImportError:  # Direct script execution
    from common import MAPPINGS, OUTPUT_DIR, binary_map, ensure_output_dir, expected_binary_agreement, raw_agreement, safe_kappa
    from extract_three_metric_scores import main as extract_main


AQUSA = "unambiguity_ordinal"
DEDICATED = "dedicated_ambiguity_assessment_ordinal"


def compare(frame: pd.DataFrame) -> None:
    aqusa = frame[AQUSA].astype(int)
    dedicated = frame[DEDICATED].astype(int)
    primary_a = binary_map(aqusa, "primary").astype(int)
    primary_d = binary_map(dedicated, "primary").astype(int)

    ordinal_summary = pd.DataFrame([{
        "primary_construct_source": "dimensions.unambiguous (AQUSA unambiguity criterion)",
        "comparison_source": "ambiguity_score (dedicated ambiguity assessment)",
        "direction": "higher_is_less_ambiguous",
        "n": len(frame),
        "exact_ordinal_agreement_count": int((aqusa == dedicated).sum()),
        "exact_ordinal_agreement_rate": raw_agreement(aqusa, dedicated),
        "quadratic_weighted_kappa": safe_kappa(aqusa, dedicated, weights="quadratic"),
        "spearman_correlation": aqusa.corr(dedicated, method="spearman"),
        "pearson_correlation": aqusa.corr(dedicated, method="pearson"),
        "mean_absolute_difference": mean_absolute_error(aqusa, dedicated),
        "ordinal_disagreement_count": int((aqusa != dedicated).sum()),
        "primary_boundary_disagreement_count": int((primary_a != primary_d).sum()),
        "primary_boundary_disagreement_rate": float((primary_a != primary_d).mean()),
    }])
    ordinal_summary.to_csv(OUTPUT_DIR / "ambiguity_measure_comparison.csv", index=False)

    crosstab = pd.crosstab(aqusa, dedicated).reindex(index=range(1, 6), columns=range(1, 6), fill_value=0)
    crosstab.index.name = "aqusa_unambiguity_score"
    crosstab.columns.name = "dedicated_ambiguity_assessment_score"
    crosstab.stack(future_stack=True).rename("count").reset_index().to_csv(
        OUTPUT_DIR / "ambiguity_measure_score_crosstab.csv", index=False
    )

    binary_rows = []
    for mapping in MAPPINGS:
        aqusa_b = binary_map(aqusa, mapping).astype(int)
        dedicated_b = binary_map(dedicated, mapping).astype(int)
        disagreements = aqusa_b != dedicated_b
        binary_rows.append({
            "mapping": mapping,
            "aqusa_label": "Absence of material ambiguity (AQUSA unambiguity)",
            "dedicated_label": "Absence of material ambiguity (dedicated assessment)",
            "n": len(frame),
            "binary_agreement_count": int((~disagreements).sum()),
            "binary_agreement_rate": raw_agreement(aqusa_b, dedicated_b),
            "expected_agreement": expected_binary_agreement(aqusa_b, dedicated_b),
            "binary_cohens_kappa": safe_kappa(aqusa_b, dedicated_b),
            "disagreement_count": int(disagreements.sum()),
            "disagreement_rate": float(disagreements.mean()),
            "aqusa_pass_count": int(aqusa_b.sum()),
            "aqusa_pass_rate": float(aqusa_b.mean()),
            "dedicated_pass_count": int(dedicated_b.sum()),
            "dedicated_pass_rate": float(dedicated_b.mean()),
            "crosses_primary_3_4_boundary_count": int((primary_a != primary_d).sum()),
        })
    pd.DataFrame(binary_rows).to_csv(
        OUTPUT_DIR / "ambiguity_measure_binary_comparison.csv", index=False
    )

    topology = frame.groupby("topology_id").agg(
        n=("story_uid", "size"),
        aqusa_unambiguity_ordinal_mean=(AQUSA, "mean"),
        dedicated_ambiguity_assessment_ordinal_mean=(DEDICATED, "mean"),
        aqusa_primary_pass_rate=("unambiguous_primary_pass", "mean"),
        dedicated_primary_pass_rate=("dedicated_ambiguity_primary_pass", "mean"),
    ).reset_index()
    topology["aqusa_ordinal_rank"] = topology["aqusa_unambiguity_ordinal_mean"].rank(
        method="min", ascending=False
    ).astype(int)
    topology["dedicated_ordinal_rank"] = topology["dedicated_ambiguity_assessment_ordinal_mean"].rank(
        method="min", ascending=False
    ).astype(int)
    topology["rank_change_dedicated_minus_aqusa"] = (
        topology["dedicated_ordinal_rank"] - topology["aqusa_ordinal_rank"]
    )
    rank_rho = topology["aqusa_ordinal_rank"].corr(topology["dedicated_ordinal_rank"], method="spearman")
    topology["topology_rank_spearman_rho"] = rank_rho
    topology.to_csv(OUTPUT_DIR / "ambiguity_measure_topology_comparison.csv", index=False)

    examples = frame.loc[aqusa != dedicated, [
        "story_uid", "scenario_id", "topology_id", "user_story",
        "acceptance_criteria_text", "nfrs_text", AQUSA, DEDICATED,
        "ambiguity_severity_ordinal", "ambiguity_types", "judge_rationale",
    ]].copy()
    examples["ordinal_difference_aqusa_minus_dedicated"] = aqusa[aqusa != dedicated] - dedicated[aqusa != dedicated]
    examples["aqusa_primary_pass"] = primary_a[aqusa != dedicated]
    examples["dedicated_primary_pass"] = primary_d[aqusa != dedicated]
    examples["crosses_primary_3_4_boundary"] = (
        examples["aqusa_primary_pass"] != examples["dedicated_primary_pass"]
    )
    examples = examples.sort_values(
        ["crosses_primary_3_4_boundary", "ordinal_difference_aqusa_minus_dedicated"],
        ascending=[False, False],
    )
    examples.to_csv(OUTPUT_DIR / "ambiguity_measure_disagreement_examples.csv", index=False)


def main() -> None:
    ensure_output_dir()
    source = OUTPUT_DIR / "three_metric_all_stories.csv"
    if not source.exists():
        extract_main()
    frame = pd.read_csv(source)
    required = {AQUSA, DEDICATED, "unambiguous_primary_pass", "dedicated_ambiguity_primary_pass"}
    if not required.issubset(frame.columns):
        extract_main()
        frame = pd.read_csv(source)
    compare(frame)
    print("Wrote AQUSA-versus-dedicated ambiguity comparison outputs")


if __name__ == "__main__":
    main()
