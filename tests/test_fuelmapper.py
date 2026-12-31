"""Tests on a fake forest, where we know the right answer because we made it."""

import laspy
import numpy as np
import pytest
from pyproj import CRS

from fuelmapper.fuel import (BRUSH, NO_DATA, OPEN, TREES_GAP, TREES_LADDER, WATER_CELL,
                             measure_fuel, summarize)
from fuelmapper.ground import find_ground
from fuelmapper.scan import load_scan


def hill(x, y):
    """A smooth slope with a gentle bump. Height in metres."""
    return 100 + 0.08 * x + 2 * np.sin(y / 25)


def test_finds_ground_under_trees():
    rng = np.random.default_rng(1)
    x, y = rng.uniform(0, 100, (2, 40_000))
    height = np.zeros(len(x))
    # 30 trees, 3 m wide each side, where almost no laser hits reach the dirt.
    for cx, cy in rng.uniform(5, 95, (30, 2)):
        tree = (np.hypot(x - cx, y - cy) < 3) & (rng.random(len(x)) < 0.97)
        height[tree] = rng.uniform(3, 15, tree.sum())
    error = np.abs(find_ground(x, y, hill(x, y) + height) - hill(x, y))
    assert np.median(error) < 0.10
    assert np.percentile(error, 95) < 0.40


def plot(heights, label=1):
    """Measure one 5 m square holding points at the given heights."""
    n = len(heights)
    x = y = np.linspace(0.1, 4.9, n)
    result = measure_fuel(x, y, np.array(heights, float), np.full(n, label))
    return result.kind[0, 0], result.ladder[0, 0]


def test_sorts_squares_into_types():
    assert plot([0] * 10)[0] == OPEN
    assert plot([0] * 5 + [1.5] * 5)[0] == BRUSH
    assert plot([0] * 10 + [12] * 10)[0] == TREES_GAP
    assert plot([0] * 5 + [3] * 5 + [12] * 10)[0] == TREES_LADDER


def test_ladder_share_ignores_treetops():
    # 5 of the 10 low hits are in the band. The 90 treetop hits don't count.
    assert plot([0] * 5 + [3] * 5 + [12] * 90)[1] == pytest.approx(0.5)


def test_does_not_guess():
    assert plot([0, 3, 12])[0] == NO_DATA            # too few points
    assert plot([0] + [12] * 30)[0] == NO_DATA       # treetops hid what's below
    assert plot([0] * 10, label=9)[0] == WATER_CELL


def test_percentages_add_up():
    rng = np.random.default_rng(2)
    x, y = rng.uniform(0, 50, (2, 5000))
    result = measure_fuel(x, y, rng.uniform(0, 10, 5000), np.ones(5000))
    assert sum(summarize(result).values()) == pytest.approx(100)


def test_feet_become_metres(tmp_path):
    header = laspy.LasHeader(point_format=6, version="1.4")
    header.scales = [0.001] * 3
    header.add_crs(CRS.from_epsg(2927))   # Washington State Plane South, US feet
    las = laspy.LasData(header)
    las.x, las.y, las.z = np.array([0.0, 100.0]), np.array([0.0, 100.0]), np.array([0.0, 100.0])
    las.write(tmp_path / "feet.las")
    scan = load_scan(tmp_path / "feet.las")
    assert np.ptp(scan.x) == pytest.approx(30.48, abs=0.01)
    assert np.ptp(scan.z) == pytest.approx(30.48, abs=0.01)
