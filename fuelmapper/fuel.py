"""Steps 3 and 4: measure the plants in each square and sort squares into types.

The main thing we look for is "ladder fuel": brush and low branches that let a
fire on the ground climb into the treetops, where it is much harder to stop.

Kramer et al. (2014) compared thinned and unthinned forest and found that plant
cover between 2 and 4 m told them apart best, so that is the band used here.
"""

from dataclasses import dataclass

import numpy as np

from .grid import Grid
from .scan import WATER

LADDER_LOW, LADDER_HIGH = 2.0, 4.0   # metres
TREE_HEIGHT = 5.0                    # metres; taller than this counts as a tree
BRUSH_HEIGHT = 0.5                   # metres; shorter than this counts as bare
LADDER_CUTOFF = 0.10                 # my choice, not from a paper. See README.
MIN_POINTS = 5                       # fewer than this and we don't guess

NO_DATA, WATER_CELL, OPEN, BRUSH, TREES_GAP, TREES_LADDER = range(6)
TYPE_NAMES = {
    NO_DATA: "Not enough data",
    WATER_CELL: "Water",
    OPEN: "Open ground",
    BRUSH: "Brush, no trees",
    TREES_GAP: "Trees, little ladder fuel",
    TREES_LADDER: "Trees with ladder fuel",
}


@dataclass
class FuelMap:
    grid: Grid
    height: np.ndarray   # tallest plant in each cell, metres
    ladder: np.ndarray   # 0 to 1, how full the 2-4 m band is
    kind: np.ndarray     # one of the types above


def measure_fuel(x, y, height, label, cell_size=5.0):
    """height is each point's height above the ground, not above sea level."""
    grid = Grid(x, y, cell_size)
    points = grid.count(np.ones(len(x), dtype=bool))
    water = grid.count(label == WATER)
    tallest = np.maximum(grid.highest(height), 0)

    # Of all the laser hits that got below 4 m, what share stopped at 2-4 m?
    # Points above 4 m are left out so thick treetops don't hide the answer.
    in_band = grid.count((height >= LADDER_LOW) & (height < LADDER_HIGH))
    below_top = grid.count(height < LADDER_HIGH)
    ladder = np.full(grid.shape, np.nan)
    enough = below_top >= MIN_POINTS
    ladder[enough] = in_band[enough] / below_top[enough]

    kind = np.full(grid.shape, NO_DATA)
    known = points >= MIN_POINTS
    kind[known & (tallest < BRUSH_HEIGHT)] = OPEN
    kind[known & (tallest >= BRUSH_HEIGHT) & (tallest < TREE_HEIGHT)] = BRUSH
    # With trees we also need enough hits low down to judge the ladder fuel.
    trees = known & enough & (tallest >= TREE_HEIGHT)
    kind[trees & (ladder < LADDER_CUTOFF)] = TREES_GAP
    kind[trees & (ladder >= LADDER_CUTOFF)] = TREES_LADDER
    kind[(points > 0) & (water > points / 2)] = WATER_CELL
    return FuelMap(grid, tallest, ladder, kind)


def summarize(fuel_map):
    """Percent of the land in each type. Water and no-data cells are left out."""
    kind = fuel_map.kind
    land = kind[(kind != NO_DATA) & (kind != WATER_CELL)]
    return {
        TYPE_NAMES[k]: 100 * np.mean(land == k) if len(land) else 0.0
        for k in (OPEN, BRUSH, TREES_GAP, TREES_LADDER)
    }
