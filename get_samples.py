"""Download two small real forest scans to try the tool on.

They come from lidR, a free laser scanning toolkit for the R language (GPL-3):
https://github.com/r-lidar/lidR
"""

from pathlib import Path
from urllib.request import urlretrieve

SOURCE = "https://raw.githubusercontent.com/r-lidar/lidR/master/inst/extdata/"

folder = Path("samples")
folder.mkdir(exist_ok=True)
for name in ("Topography.laz", "MixedConifer.laz"):
    urlretrieve(SOURCE + name, folder / name)
    print("Downloaded", folder / name)
