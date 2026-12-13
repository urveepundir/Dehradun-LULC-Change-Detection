"""Shared data conventions. Run through run.py."""
import os
from pathlib import Path
import numpy as np
import pandas as pd
import rasterio as rio

mode = os.environ["LULC_MODE"]
demo = mode == "demo"
base = Path("outputs") / mode
years = (2015, 2020, 2025)
classes = ["Built-up", "Vegetation", "Agriculture", "Water", "Barren"]
bands = ["blue","green","red","nir","swir1","swir2"]
features = bands + ["ndvi","ndbi","ndwi"]


def folder(n):
    d = base / f"{n:02}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def read(path):
    if not Path(path).is_file():
        raise FileNotFoundError(f"Missing {path}. See README.md for inputs and run the earlier phases first.")
    with rio.open(path) as src:
        return src.read(masked=True).astype("float32").filled(np.nan), src.profile


def write(path, data, profile, names, categorical=False):
    nodata = 255 if categorical else -9999
    dtype = "uint8" if categorical else "float32"
    options = dict(profile, driver="GTiff", count=len(names), dtype=dtype,
                   nodata=nodata, compress="deflate")
    with rio.open(path, "w", **options) as dst:
        dst.write(np.where(np.isfinite(data), data, nodata).astype(dtype))
        dst.descriptions = tuple(names)
        dst.update_tags(dataset="SYNTHETIC PRACTICE ONLY" if demo else "Dehradun")


def grid(profile):
    return tuple(profile[k] for k in ("width","height","transform","crs"))
