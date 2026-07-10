import numpy as np
import matplotlib.pyplot as plt

# =========================
# Data
# =========================
metrics = ["ReCC", "ReCI", "CPV", "CaF", "FA"]

data = {
    "CausalCoK": [96.8, 81.5, 97.5, 97.4, 91.3],
    "CoK": [95.9, 79.1, 96.5, 96.2, 88.3],
    "Few-Shot CoT": [95.7, 78.6, 93.9, 93.9, 90.3],
}

methods = list(data.keys())

# =========================
# Figure style
# =========================
plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["font.size"] = 12
plt.rcParams["axes.linewidth"] = 1.0

colors = {
    "CausalCoK": "#F2E94E",      # highlighted method
    "CoK": "#9AD85B",
    "Few-Shot CoT": "#65D39A",
}

edge_colors = {
    "CausalCoK": "#C8B800",
    "CoK": "#5FAE35",
    "Few-Shot CoT": "#28A86B",
}

x = np.arange(len(metrics))
bar_width = 0.24

fig, ax = plt.subplots(figsize=(9.2, 6.5))

y_min, y_max = 75, 102
shade_top = 98.5
shade_ymax = (shade_top - y_min) / (y_max - y_min)

# =========================
# Background metric groups (stop below legend area)
# =========================
# Step-level: ReCC, ReCI
ax.axvspan(-0.5, 1.5, ymin=0, ymax=shade_ymax, color="#F4F6FA", alpha=0.9, zorder=0)

# Causal-level: CPV, CaF
ax.axvspan(1.5, 3.5, ymin=0, ymax=shade_ymax, color="#FFF8E6", alpha=0.9, zorder=0)

# Faithful prediction: FA
ax.axvspan(3.5, 4.5, ymin=0, ymax=shade_ymax, color="#F0FAF3", alpha=0.9, zorder=0)

# =========================
# Bars
# =========================
for i, method in enumerate(methods):
    offset = (i - 1) * bar_width
    ax.bar(
        x + offset,
        data[method],
        width=bar_width,
        label=method,
        color=colors[method],
        edgecolor=edge_colors[method],
        linewidth=1.4,
        zorder=3,
    )

# =========================
# Axes and labels
# =========================
ax.set_ylabel("Score", fontsize=14)
ax.set_xlabel("Evaluation Metrics", fontsize=14, labelpad=2)
ax.set_xticks(x)
ax.set_xticklabels(metrics, fontsize=12)
ax.tick_params(axis="x", pad=2)

ax.set_ylim(y_min, y_max)
ax.set_yticks(np.arange(75, 101, 5))
ax.grid(axis="y", linestyle="--", linewidth=0.7, alpha=0.45, zorder=0)

# Remove top/right spines for cleaner academic style
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# =========================
# Group labels inside plot bottom
# =========================
group_labels = [
    (0.5, "Step-level Reasoning"),
    (2.5, "Causal Faithfulness"),
    (4.0, "Faithful Prediction"),
]
for gx, label in group_labels:
    ax.text(
        gx,
        76.2,
        label,
        ha="center",
        va="bottom",
        fontsize=9,
        color="#555555",
        zorder=4,
    )

# =========================
# Legend (in top margin above shaded regions)
# =========================
ax.legend(
    loc="upper center",
    bbox_to_anchor=(0.5, 0.995),
    ncol=3,
    frameon=False,
    fontsize=11,
    borderaxespad=0,
)

# =========================
# Data table below bars
# =========================
table_data = [
    [f"{v:.1f}" for v in data["CausalCoK"]],
    [f"{v:.1f}" for v in data["CoK"]],
    [f"{v:.1f}" for v in data["Few-Shot CoT"]],
]

# Gap between chart and table: ~1/3 of original (~0.35 -> ~0.15)
table_height = 0.20
table_top = -0.20
table_bottom = table_top - table_height
table_title_y = table_top + 0.015

table = plt.table(
    cellText=table_data,
    rowLabels=methods,
    colLabels=metrics,
    cellLoc="center",
    rowLoc="center",
    loc="bottom",
    bbox=[0.10, table_bottom, 0.88, table_height],
)

table.auto_set_font_size(False)
table.set_fontsize(10)

# Style table header row
for j in range(len(metrics)):
    cell = table[(0, j)]
    cell.set_text_props(fontweight="bold", color="black")
    cell.set_facecolor("#F0F0F0")

# Color row labels
for i, method in enumerate(methods, start=1):
    cell = table[(i, -1)]
    cell.set_text_props(color="black")
    cell.set_facecolor(colors[method])

for key, cell in table.get_celld().items():
    cell.set_edgecolor("#D0D0D0")
    cell.set_linewidth(0.8)
    if key[1] >= 0:
        cell.set_text_props(ha="center")

ax.text(
    0.5,
    table_title_y,
    "Detailed Scores",
    transform=ax.transAxes,
    ha="center",
    va="bottom",
    fontsize=10,
    fontweight="bold",
    clip_on=False,
)

plt.subplots_adjust(bottom=0.34, top=0.92, left=0.10, right=0.97)

# =========================
# Save
# =========================
plt.savefig("process_causal_metrics_bar.pdf", bbox_inches="tight")
plt.savefig("process_causal_metrics_bar.png", dpi=600, bbox_inches="tight")
plt.savefig("process_causal_metrics_bar.svg", bbox_inches="tight")

plt.show()