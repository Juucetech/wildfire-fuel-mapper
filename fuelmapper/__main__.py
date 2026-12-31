"""Run it with:  python -m fuelmapper your_scan.laz"""

import argparse
from pathlib import Path

import numpy as np

from .draw import draw_map, save_table
from .fuel import measure_fuel, summarize
from .ground import find_ground
from .scan import GROUND, load_scan


def main():
    parser = argparse.ArgumentParser(prog="fuelmapper", description="Map wildfire fuel from a laser scan.")
    parser.add_argument("scan", type=Path, help="a .las or .laz file")
    parser.add_argument("--cell", type=float, default=5.0, help="size of each map square in metres")
    parser.add_argument("--slope", type=float, default=0.15, help="raise this for steep land, e.g. 0.4")
    parser.add_argument("--out", type=Path, default=Path("output"), help="folder for the results")
    args = parser.parse_args()

    scan = load_scan(args.scan)
    print(f"Loaded {len(scan.x):,} points")

    ground = find_ground(scan.x, scan.y, scan.z, max_slope=args.slope)
    height = scan.z - ground   # Step 3: height above the ground

    # The survey company's own ground labels are never used to make the map,
    # so they're a fair way to check our ground.
    labeled = scan.label == GROUND
    if labeled.any():
        error = np.abs(height[labeled])
        print(f"Ground check: typically {100 * np.median(error):.0f} cm off the survey's ground "
              f"points; 95% are within {100 * np.percentile(error, 95):.0f} cm")

    fuel_map = measure_fuel(scan.x, scan.y, height, scan.label, args.cell)
    for name, percent in summarize(fuel_map).items():
        print(f"{percent:5.1f}%  {name}")

    args.out.mkdir(parents=True, exist_ok=True)
    picture = args.out / f"{args.scan.stem}_fuel.png"
    table = args.out / f"{args.scan.stem}_fuel.csv"
    draw_map(fuel_map, scan.x, scan.y, height, picture, f"Wildfire fuel map: {args.scan.stem}")
    save_table(fuel_map, table)
    print(f"Saved {picture} and {table}")


if __name__ == "__main__":
    main()
