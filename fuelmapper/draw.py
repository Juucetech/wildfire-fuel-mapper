"""Draw the results as one picture, and save the numbers as a spreadsheet."""

import csv

import matplotlib
matplotlib.use("Agg")  # draw to a file, no window needed
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from .fuel import (LADDER_HIGH, LADDER_LOW, NO_DATA, TYPE_NAMES, WATER_CELL)

TYPE_COLORS = ["#e4e4e4", "#7fb2d9", "#f3ead2", "#d9c27a", "#6f9f6b", "#c8412b"]


def draw_map(fuel_map, x, y, height, path, title):
    grid = fuel_map.grid
    width, depth = grid.cols * grid.cell_size, grid.rows * grid.cell_size
    extent = (0, width, 0, depth)
    hidden = (fuel_map.kind == WATER_CELL) | (fuel_map.kind == NO_DATA)

    fig = plt.figure(figsize=(15, 10), facecolor="white")
    maps = fig.add_gridspec(2, 3, left=0.05, right=0.98, top=0.89, bottom=0.40,
                            height_ratios=[1, 0.035], wspace=0.15, hspace=0.14)
    side = fig.add_gridspec(1, 1, left=0.05, right=0.98, top=0.27, bottom=0.07)
    fig.suptitle(title, fontsize=17, fontweight="bold", x=0.05, y=0.965, ha="left")

    ax = fig.add_subplot(maps[0, 0])
    img = ax.imshow(np.where(hidden, np.nan, fuel_map.height), origin="lower",
                    extent=extent, cmap="YlGn", vmin=0)
    ax.set_title("Tallest plant", loc="left")
    fig.colorbar(img, cax=fig.add_subplot(maps[1, 0]), label="metres", orientation="horizontal")

    ax = fig.add_subplot(maps[0, 1])
    img = ax.imshow(100 * np.where(hidden, np.nan, fuel_map.ladder), origin="lower",
                    extent=extent, cmap="OrRd", vmin=0, vmax=40)
    ax.set_title(f"Ladder fuel ({LADDER_LOW:.0f}-{LADDER_HIGH:.0f} m)", loc="left")
    fig.colorbar(img, cax=fig.add_subplot(maps[1, 1]), label="% of low laser hits",
                 orientation="horizontal", extend="max")

    ax = fig.add_subplot(maps[0, 2])
    ax.imshow(fuel_map.kind, origin="lower", extent=extent, interpolation="nearest",
              cmap=ListedColormap(TYPE_COLORS), vmin=-0.5, vmax=5.5)
    ax.set_title("Fuel type", loc="left")
    shown = [k for k in TYPE_NAMES if (fuel_map.kind == k).any()]
    ax.legend(handles=[Patch(facecolor=TYPE_COLORS[k], edgecolor="#999", label=TYPE_NAMES[k])
                       for k in shown],
              loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False)

    for ax in fig.axes:
        if ax.images:
            ax.set_facecolor(TYPE_COLORS[NO_DATA])
    draw_slice(fig.add_subplot(side[0, 0]), fuel_map, x, y, height)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def draw_slice(ax, fuel_map, x, y, height):
    """A side view of the 4 m wide strip that has the most ladder fuel points."""
    grid = fuel_map.grid
    north = y - grid.bottom
    band = (height >= LADDER_LOW) & (height < LADDER_HIGH)
    counts, edges = np.histogram(north[band], bins=np.arange(0, north.max() + 4, 4))
    start = edges[np.argmax(counts)]
    strip = (north >= start) & (north < start + 4)

    ax.axhspan(LADDER_LOW, LADDER_HIGH, color="#c8412b", alpha=0.12, lw=0)
    for chosen, color in ((strip & ~band, "#4d7a4a"), (strip & band, "#c8412b")):
        ax.scatter(x[chosen] - grid.left, height[chosen], s=5, color=color, lw=0)
    ax.set_title(f"Side view of a 4 m wide strip, {start:.0f} m from the south edge. "
                 "Red = ladder fuel height", loc="left")
    ax.set_xlabel("metres from the west edge")
    ax.set_ylabel("height (m)")
    ax.set_xlim(0, grid.cols * grid.cell_size)
    ax.set_ylim(bottom=-0.5)
    ax.spines[["top", "right"]].set_visible(False)


def save_table(fuel_map, path):
    """One row per cell, so it opens in Excel or Google Sheets."""
    grid = fuel_map.grid
    with open(path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["east_m", "north_m", "tallest_plant_m", "ladder_percent", "type"])
        for row in range(grid.rows):
            for col in range(grid.cols):
                kind = fuel_map.kind[row, col]
                if kind == NO_DATA:
                    continue
                ladder = fuel_map.ladder[row, col]
                writer.writerow([
                    round(grid.left + (col + 0.5) * grid.cell_size, 2),
                    round(grid.bottom + (row + 0.5) * grid.cell_size, 2),
                    round(fuel_map.height[row, col], 2),
                    "" if np.isnan(ladder) else round(100 * ladder, 1),
                    TYPE_NAMES[kind],
                ])
