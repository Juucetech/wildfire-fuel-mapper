# Wildfire fuel mapper

Turns a laser scan of a forest into a map of where a ground fire could climb into the treetops.

![Fuel map of a forest in Quebec](docs/quebec.png)

Fire crews worry about **ladder fuel**: brush and low branches that carry a fire from the ground up into the trees. You can't see it well in photos from above because the treetops hide it. Laser scans (LiDAR) can, because some of the laser gets through the gaps.

## Try it

You need Python 3.10 or newer.

```
pip install -r requirements.txt
python get_samples.py
python -m fuelmapper samples/Topography.laz
```

The picture and a spreadsheet of the numbers land in `output/`. It works on other `.las` and `.laz` files too, as long as they aren't in degrees. For steep land, add `--slope 0.4`.

## How it works

1. **Load the scan** (`scan.py`). It's a list of 3D points. Feet are converted to metres.
2. **Find the ground** (`ground.py`). Take the lowest point in each 1 m square, then flatten narrow bumps. Trees are narrow, hills are wide, so the hills stay.
3. **Get plant height.** Subtract the ground from every point.
4. **Measure the fuel** (`fuel.py`). In each 5 m square, count what share of the low laser hits landed 2 to 4 m up, then sort the square into a type.

## How accurate is it?

The survey companies mark which points they think are ground. This tool doesn't use those marks to make the map, so they can be used to check it.

| Scan | Typical ground error | 95% of points within |
|---|---|---|
| Quebec, 26 m of hills | 4 cm | 19 cm |
| Arizona, already flattened (easy) | 2 cm | 13 cm |

`python -m pytest` also tests it on a fake forest where the right answer is known (needs `pip install pytest`).

## What it can't do

- **It doesn't predict fires.** It ignores wind, slope, weather and how dry the plants are.
- **Nobody has checked the fuel types on foot.** Only the ground height has been checked.
- **The 10% cutoff for "has ladder fuel" is a choice, not science.** At 5%, 68% of the Quebec land counts. At 20%, it's 54%.
- **Grey squares** had too few laser hits to judge.
- Buildings would be counted as trees.

## Credits

- Project by Nilay Lakhani. The code was written with Claude, an AI model made by Anthropic.
- Ground finding is a simplified version of [Pingel, Clarke and McBride (2013)](https://www.scilit.net/publications/2704400b1deda52a7e67f1c40fd218d6).
- The 2 to 4 m band comes from [Kramer et al. (2014)](https://research.fs.usda.gov/treesearch/49370).
- Sample scans are from [lidR](https://github.com/r-lidar/lidR).
