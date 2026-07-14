"""Summarize higher-is-better unambiguity, AC testability, and estimate readiness."""
from __future__ import annotations

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

try:
    from .common import MAPPINGS, OUTPUT_DIR, ensure_output_dir
    from .extract_three_metric_scores import main as extract_main
except ImportError:  # Direct script execution
    from common import MAPPINGS, OUTPUT_DIR, ensure_output_dir
    from extract_three_metric_scores import main as extract_main


METRIC_SOURCES = {
    "unambiguity": ("unambiguity_ordinal", "unambiguous"),
    "acceptance_criteria_testability": ("acceptance_criteria_testability_ordinal", "acceptance_criteria_testability"),
    "estimate_readiness": ("estimate_readiness_ordinal", "estimate_readiness"),
}


def topology_summary(frame: pd.DataFrame, mapping_name: str) -> pd.DataFrame:
    rows = []
    for topology, group in frame.groupby("topology_id", sort=True):
        row: dict[str, object] = {"mapping": mapping_name, "topology_id": topology, "n": len(group)}
        for metric, (ordinal_col, pass_prefix) in METRIC_SOURCES.items():
            ordinal = group[ordinal_col]
            binary = group[f"{pass_prefix}_{mapping_name}_pass"]
            row[f"{metric}_ordinal_mean"] = ordinal.mean()
            row[f"{metric}_ordinal_median"] = ordinal.median()
            row[f"{metric}_binary_pass_rate"] = binary.mean()
            row[f"{metric}_failure_count"] = int((binary == 0).sum())
        row["pass_all_three_rate"] = group[f"pass_all_three_{mapping_name}"].mean()
        ordinal_cols = [source[0] for source in METRIC_SOURCES.values()]
        binary_cols = [f"{source[1]}_{mapping_name}_pass" for source in METRIC_SOURCES.values()]
        row["equal_weight_three_metric_ordinal_composite_mean"] = group[ordinal_cols].mean(axis=1).mean()
        row["ordinal_composite_mean"] = row["equal_weight_three_metric_ordinal_composite_mean"]
        row["binary_composite_pass_rate"] = group[binary_cols].mean(axis=1).mean()
        rows.append(row)
    result = pd.DataFrame(rows)
    result["ordinal_topology_rank"] = result["ordinal_composite_mean"].rank(
        method="min", ascending=False
    ).astype(int)
    result["binary_topology_rank"] = result["binary_composite_pass_rate"].rank(
        method="min", ascending=False
    ).astype(int)
    for metric in METRIC_SOURCES:
        result[f"{metric}_ordinal_rank"] = result[f"{metric}_ordinal_mean"].rank(
            method="min", ascending=False
        ).astype(int)
        result[f"{metric}_binary_rank"] = result[f"{metric}_binary_pass_rate"].rank(
            method="min", ascending=False
        ).astype(int)
    # Compatibility aliases retain the old column names without using them in composites.
    for old, canonical in {
        "ambiguity": "unambiguity",
        "testability": "acceptance_criteria_testability",
        "estimability": "estimate_readiness",
    }.items():
        for suffix in ["ordinal_mean", "ordinal_median", "binary_pass_rate", "failure_count", "ordinal_rank", "binary_rank"]:
            result[f"{old}_{suffix}"] = result[f"{canonical}_{suffix}"]
    return result.sort_values("ordinal_topology_rank")


def rank_sensitivity(summaries: dict[str, pd.DataFrame]) -> pd.DataFrame:
    ranking = pd.DataFrame(index=sorted(next(iter(summaries.values()))["topology_id"]))
    ordinal_source = summaries["primary"].set_index("topology_id")
    ranking["ordinal"] = ordinal_source["ordinal_composite_mean"]
    for mapping_name, summary in summaries.items():
        ranking[mapping_name] = summary.set_index("topology_id")["binary_composite_pass_rate"]
    rows = []
    names = list(ranking.columns)
    for i, first in enumerate(names):
        for second in names[i + 1:]:
            rows.append({
                "ranking_1": first,
                "ranking_2": second,
                "spearman_rho": ranking[first].corr(ranking[second], method="spearman"),
                "n_topologies": len(ranking),
            })
    return pd.DataFrame(rows)


def plot_pass_rates(summaries: dict[str, pd.DataFrame]) -> None:
    fig, axes = plt.subplots(3, 1, figsize=(12, 13), sharex=True, constrained_layout=True)
    plot_metrics = {
        "unambiguity": ("Absence of material ambiguity", "#376795"),
        "acceptance_criteria_testability": ("Acceptance-criteria testability", "#e07a5f"),
        "estimate_readiness": ("Estimate readiness", "#5b8e7d"),
    }
    for ax, (mapping_name, summary) in zip(axes, summaries.items()):
        plot = summary.sort_values("topology_id").set_index("topology_id")
        plot[[f"{m}_binary_pass_rate" for m in plot_metrics]].rename(
            columns={f"{m}_binary_pass_rate": label for m, (label, _) in plot_metrics.items()}
        ).plot.bar(ax=ax, color=[color for _, color in plot_metrics.values()], width=0.8)
        ax.set_title(f"{mapping_name.title()} binary mapping")
        ax.set_ylabel("Pass rate")
        ax.set_ylim(0, 1)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(loc="upper right")
    axes[-1].set_xlabel("Topology")
    fig.suptitle("Existing LLM equal-weight three-metric quality components (not human validated)", fontsize=14)
    fig.savefig(OUTPUT_DIR / "three_metric_pass_rates.png", dpi=180)
    plt.close(fig)


def main() -> None:
    ensure_output_dir()
    source = OUTPUT_DIR / "three_metric_all_stories.csv"
    if not source.exists():
        extract_main()
    frame = pd.read_csv(source)
    summaries = {name: topology_summary(frame, name) for name in MAPPINGS}
    for name, summary in summaries.items():
        summary.to_csv(OUTPUT_DIR / f"three_metric_topology_{name}.csv", index=False)
    rank_sensitivity(summaries).to_csv(OUTPUT_DIR / "topology_rank_sensitivity.csv", index=False)
    plot_pass_rates(summaries)
    print("Wrote topology summaries, rank sensitivity, and pass-rate plot")


if __name__ == "__main__":
    main()
