"""Step 2: find the ground under the trees.

The laser hits leaves, branches and dirt, and nothing in the data says which is
which. The idea here, from Pingel, Clarke and McBride (2013):

1. Take the lowest point in every 1 m square. Most are dirt, but under thick
   trees the lowest point can still be a branch.
2. Slide a window over that surface and flatten any bump narrower than the
   window. Trees are narrow bumps. Hills are wide, so they survive.
3. Repeat with bigger windows. If flattening lowers a square by more than a
   real slope could explain, that square was a tree, so throw it out.
4. Fill the holes from the good squares around them.
"""

import numpy as np
from scipy import interpolate, ndimage

from .grid import Grid


def find_ground(x, y, z, cell_size=1.0, max_slope=0.15, max_window=18.0):
    """Return the height of the ground directly under (or at) every point.

    max_slope:  0.15 means 15 cm of rise per metre. Raise it for steep land.
    max_window: metres. Should be wider than the widest tree or roof.
    """
    grid = Grid(x, y, cell_size)
    lowest = grid.lowest(z)
    surface = fill_holes(lowest)

    is_tree = np.isnan(lowest)
    previous = surface
    for radius in range(1, int(np.ceil(max_window / cell_size)) + 1):
        flattened = ndimage.grey_opening(previous, footprint=disk(radius), mode="nearest")
        biggest_real_drop = max_slope * radius * cell_size
        is_tree |= (previous - flattened) > biggest_real_drop
        previous = flattened

    ground = np.where(is_tree, np.nan, lowest)
    if np.isnan(ground).all():
        raise ValueError("Could not find any ground in this scan")
    ground = fill_holes(ground)
    return read_surface(ground, grid, x, y)


def disk(radius):
    """A round window, as a square array of True/False."""
    side = np.arange(-radius, radius + 1)
    across, up = np.meshgrid(side, side)
    return across**2 + up**2 <= radius**2


def fill_holes(surface):
    """Fill NaN cells by blending between the known cells around them."""
    hole = np.isnan(surface)
    if not hole.any():
        return surface.copy()
    known = np.argwhere(~hole)
    values = surface[~hole]
    filled = surface.copy()

    # Blending needs a triangle of known cells. Outside of those, copy the
    # nearest known cell.
    filled[hole] = interpolate.NearestNDInterpolator(known, values)(np.argwhere(hole))
    if len(known) >= 4 and np.ptp(known[:, 0]) > 0 and np.ptp(known[:, 1]) > 0:
        blended = interpolate.griddata(known, values, np.argwhere(hole), method="linear")
        filled[hole] = np.where(np.isnan(blended), filled[hole], blended)
    return filled


def read_surface(surface, grid, x, y):
    """Read the surface at exact x, y spots, blending between cell centres."""
    row = (y - grid.bottom) / grid.cell_size - 0.5
    col = (x - grid.left) / grid.cell_size - 0.5
    return ndimage.map_coordinates(surface, [row, col], order=1, mode="nearest")
