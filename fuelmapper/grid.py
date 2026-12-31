"""A grid of square cells laid over the scan, like graph paper over a map."""

import numpy as np


class Grid:
    def __init__(self, x, y, cell_size):
        if cell_size <= 0:
            raise ValueError("cell size must be more than 0")
        self.cell_size = cell_size
        self.left = np.floor(x.min() / cell_size) * cell_size
        self.bottom = np.floor(y.min() / cell_size) * cell_size
        self.cols = int((x.max() - self.left) // cell_size) + 1
        self.rows = int((y.max() - self.bottom) // cell_size) + 1
        self.shape = (self.rows, self.cols)

        # Which cell each point falls in. Row 0 is the south edge.
        self.col = ((x - self.left) // cell_size).astype(int)
        self.row = ((y - self.bottom) // cell_size).astype(int)

    def count(self, chosen):
        """How many of the chosen points (a True/False list) are in each cell."""
        total = np.zeros(self.shape, dtype=int)
        np.add.at(total, (self.row[chosen], self.col[chosen]), 1)
        return total

    def lowest(self, values):
        """The smallest value in each cell. Empty cells are NaN (not a number)."""
        result = np.full(self.shape, np.inf)
        np.minimum.at(result, (self.row, self.col), values)
        result[np.isinf(result)] = np.nan
        return result

    def highest(self, values):
        """The largest value in each cell. Empty cells are NaN."""
        return -self.lowest(-values)
