import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

reports = Path("runs/final_experiment_run/reports")

story = pd.read_csv(reports / "judge_scores_per_story.csv")
topo = pd.read_csv(reports / "judge_scores_by_topology.csv")

plots_dir = reports / "plots"
plots_dir.mkdir(exist_ok=True)

# 1 Topology mean bar chart
plt.figure(figsize=(8,5))
sns.barplot(data=topo, x="topology_id", y="mean_overall")
plt.title("Mean Story Quality by Topology")
plt.ylabel("Mean Score")
plt.xlabel("Topology")
plt.tight_layout()
plt.savefig(plots_dir / "topology_mean_scores.png")
plt.close()

# 2 Distribution boxplot
plt.figure(figsize=(10,6))
sns.boxplot(data=story, x="topology_id", y="overall")
plt.title("Score Distribution by Topology")
plt.ylabel("Story Score")
plt.xlabel("Topology")
plt.tight_layout()
plt.savefig(plots_dir / "score_distribution.png")
plt.close()

# 3 Histogram of all scores
plt.figure(figsize=(8,5))
sns.histplot(story["overall"], bins=10, kde=True)
plt.title("Overall Story Score Distribution")
plt.xlabel("Score")
plt.ylabel("Count")
plt.tight_layout()
plt.savefig(plots_dir / "score_histogram.png")
plt.close()

print("Plots saved to:", plots_dir)