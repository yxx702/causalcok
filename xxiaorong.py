import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator


# =========================================================
# 1. Experimental results
# =========================================================
data = {
    "Dataset": [
        "AQUA",
        "ARC-C",
        "BoolQ",
        "Coin Flip",
        "CSQA",
        "GSM8K",
        "Last Letters Concatenation",
        "MultiArith",
        "OpenBookQA",
        "Sports Understanding",
        "StrategyQA",
        "SVAMP",
    ],
    "CausalCoK w/o TD": [
        21.8,
        28.7,
        16.1,
        70.0,
        64.4,
        83.9,
        35.6,
        94.3  ,
        70.1,
        9.2,
        35.6,
        80.5,
    ],
    "Causal-CoK": [
        87.4,
        81.6,
        51.7,
        78.2,
        80.5,
        93.1,
        87.4,
        100.0,
        85.1,
        72.4,
        48.3,
        94.3,
    ],
}

df = pd.DataFrame(data)

# Calculate absolute accuracy improvement
df["Improvement"] = df["Causal-CoK"] - df["CausalCoK w/o TD"]

# Sort datasets by improvement in descending order
df = df.sort_values(
    by="Improvement",
    ascending=False
).reset_index(drop=True)


# =========================================================
# 2. Figure configuration
# =========================================================
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.labelsize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

fig, ax = plt.subplots(figsize=(8.2, 6.3))

y = np.arange(len(df))

# Journal-friendly colors
cok_color = "#7A7A7A"
causal_cok_color = "#0072B2"
line_color = "#C5C5C5"


# =========================================================
# 3. Draw connecting lines
# =========================================================
for i in range(len(df)):
    ax.plot(
        [df.loc[i, "CausalCoK w/o TD"], df.loc[i, "Causal-CoK"]],
        [y[i], y[i]],
        color=line_color,
        linewidth=2.0,
        solid_capstyle="round",
        zorder=1,
    )


# =========================================================
# 4. Draw method markers
# =========================================================
# CoK: hollow circles
ax.scatter(
    df["CausalCoK w/o TD"],
    y,
    s=58,
    facecolors="white",
    edgecolors=cok_color,
    linewidths=1.6,
    marker="o",
    label="CausalCoK w/o TD",
    zorder=3,
)

# Causal-CoK: filled diamonds
ax.scatter(
    df["Causal-CoK"],
    y,
    s=64,
    color=causal_cok_color,
    edgecolors="white",
    linewidths=0.7,
    marker="D",
    label="Causal-CoK",
    zorder=4,
)

# =========================================================
# 5. Add accuracy and improvement annotations
# =========================================================
label_dy = 0.28  # place labels above markers (y-axis is inverted)
delta_x = 108.0  # dedicated column for gain values

for i, row in df.iterrows():
    w_o_td = row["CausalCoK w/o TD"]
    causal_cok = row["Causal-CoK"]
    y_label = y[i] - label_dy

    # CausalCoK w/o TD accuracy (above marker)
    ax.text(
        w_o_td,
        y_label,
        f"{w_o_td:.1f}",
        va="bottom",
        ha="center",
        fontsize=8,
        color=cok_color,
    )

    # Causal-CoK accuracy (above marker)
    ax.text(
        causal_cok,
        y_label,
        f"{causal_cok:.1f}",
        va="bottom",
        ha="center",
        fontsize=8,
        color=causal_cok_color,
        fontweight="semibold",
    )

    # Improvement delta (right margin, separate from point labels)
    ax.text(
        delta_x,
        y[i],
        rf"$\Delta$ +{row['Improvement']:.1f}",
        va="center",
        ha="left",
        fontsize=9,
        color=causal_cok_color,
        fontweight="semibold",
    )


# =========================================================
# 6. Axes and layout
# =========================================================
ax.set_yticks(y)
ax.set_yticklabels(df["Dataset"])

# Largest improvement appears at the top
ax.invert_yaxis()

# ax.set_xlabel("Accuracy (%)")
ax.set_xlim(0, 128)
ax.set_xticks(np.arange(0, 101, 20))
ax.xaxis.set_minor_locator(MultipleLocator(10))

# Light vertical grid lines
ax.grid(
    axis="x",
    which="major",
    linestyle="--",
    linewidth=0.7,
    alpha=0.35,
)

ax.grid(
    axis="x",
    which="minor",
    linestyle=":",
    linewidth=0.5,
    alpha=0.20,
)

ax.set_axisbelow(True)

# Remove unnecessary borders
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)


# =========================================================
# 9. Configure borders
# =========================================================
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

# Black vertical y-axis
ax.spines["left"].set_visible(True)
ax.spines["left"].set_color("#000000")
ax.spines["left"].set_linewidth(1.0)

# Bottom x-axis
ax.spines["bottom"].set_visible(True)
ax.set_ylabel("Datasets", fontsize=10)
ax.set_xlabel("Avg. accuracy (%)", fontsize=10)

# Remove y-axis tick marks
ax.tick_params(axis="y", length=0, pad=7)

# Legend
ax.legend(
    loc="lower center",
    bbox_to_anchor=(0.5, 1.01),
    ncol=2,
    frameon=False,
    handletextpad=0.5,
    columnspacing=1.8,
)

plt.tight_layout()


# =========================================================
# 7. Save publication-quality figures
# =========================================================
plt.savefig(
    "causal_cok_ablation_dumbbell.pdf",
    bbox_inches="tight",
)

plt.savefig(
    "causal_cok_ablation_dumbbell.svg",
    bbox_inches="tight",
)

plt.savefig(
    "causal_cok_ablation_dumbbell.png",
    dpi=600,
    bbox_inches="tight",
)

plt.show()

