import math
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt


REPORTS_DIR = Path("runs/final_experiment_run/reports")
INPUT_CSV = REPORTS_DIR / "judge_scores_by_topology.csv"
OUT_DIR = REPORTS_DIR / "plots"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def make_radar_chart(df: pd.DataFrame, metric_cols: list[str], title: str, output_path: Path) -> None:
    labels = [c.replace("mean_", "").replace("_", " ").title() for c in metric_cols]    
    num_vars = len(labels)

    angles = [n / float(num_vars) * 2 * math.pi for n in range(num_vars)]
    angles += angles[:1]  # close the loop

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))

    for _, row in df.iterrows():
        values = [float(row[col]) if pd.notna(row[col]) else 0.0 for col in metric_cols]
        values += values[:1]  # close the loop

        ax.plot(angles, values, linewidth=2, label=row["topology_id"])
        ax.fill(angles, values, alpha=0.08)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_yticklabels([])
    ax.set_title(title, pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.25, 1.10))

    plt.tight_layout()
    plt.savefig(output_path, dpi=200)
    plt.close()


def main():
    df = pd.read_csv(INPUT_CSV)

    # pick all mean_* columns except mean_overall for dimension radar
    dimension_cols = [
        c for c in df.columns
        if c.startswith("mean_") and c != "mean_overall"
    ]

    if not dimension_cols:
        raise ValueError("No dimension columns found in judge_scores_by_topology.csv")

    # 1) Radar chart for AQUSA / dimension means
    make_radar_chart(
        df=df,
        metric_cols=dimension_cols,
        title="Topology Performance Across Quality Dimensions",
        output_path=OUT_DIR / "radar_dimensions.png",
    )

    # 2) Optional: smaller radar including overall + dimensions
    overall_plus_dims = ["mean_overall"] + dimension_cols
    make_radar_chart(
        df=df,
        metric_cols=overall_plus_dims,
        title="Topology Performance (Overall + Dimensions)",
        output_path=OUT_DIR / "radar_overall_plus_dimensions.png",
    )

    print(f"Radar charts saved to: {OUT_DIR}")


if __name__ == "__main__":
    main()