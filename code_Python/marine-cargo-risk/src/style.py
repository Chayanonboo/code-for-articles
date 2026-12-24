"""Shared chart style (validated reference palette, light mode)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
GRAY, INK, INK2, GRID = "#b4b4b4", "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlecolor": INK,
    "axes.titlelocation": "left", "figure.dpi": 150, "savefig.bbox": "tight",
})


def finish(fig, path, source="Source: UK MAIB occurrence database 2013-2021 (public data)"):
    fig.text(0.01, -0.07, source, fontsize=8, color=INK2, ha="left")
    fig.savefig(path)
    plt.close(fig)
