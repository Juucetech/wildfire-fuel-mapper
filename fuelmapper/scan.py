"""Step 1: load a scan. A scan is a long list of 3D points."""

from dataclasses import dataclass

import laspy
import numpy as np

# Survey companies label some points. These numbers are part of the LAS standard.
GROUND = 2
LOW_NOISE = 7
WATER = 9
HIGH_NOISE = 18


@dataclass
class Scan:
    x: np.ndarray       # metres east
    y: np.ndarray       # metres north
    z: np.ndarray       # metres up
    label: np.ndarray   # what the survey company said each point is


def load_scan(path):
    """Read a .las or .laz file and return its points in metres."""
    las = laspy.read(path)
    label = np.asarray(las.classification)
    horizontal, vertical = metres_per_unit(las.header.parse_crs())

    # Noise points are things like birds, or a laser that bounced twice.
    keep = (label != LOW_NOISE) & (label != HIGH_NOISE)
    if not keep.any():
        raise ValueError(f"{path} has no usable points")
    return Scan(
        x=np.asarray(las.x)[keep] * horizontal,
        y=np.asarray(las.y)[keep] * horizontal,
        z=np.asarray(las.z)[keep] * vertical,
        label=label[keep],
    )


def metres_per_unit(crs):
    """Many US scans are in feet. Return (horizontal, vertical) factors to metres.

    crs is the file's description of its map coordinates. If it has none,
    we assume metres.
    """
    if crs is None:
        return 1.0, 1.0
    if crs.is_geographic:
        raise ValueError("This scan is in degrees. Convert it to metres first (e.g. to UTM).")
    axes = [axis.unit_conversion_factor for axis in crs.axis_info]
    horizontal = axes[0]
    # If the file doesn't give a separate height unit, assume it matches.
    vertical = axes[2] if len(axes) > 2 else horizontal
    return horizontal, vertical
