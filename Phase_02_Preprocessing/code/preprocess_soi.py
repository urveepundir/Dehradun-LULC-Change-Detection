"""Phase 2. Use the verified district windows, never the former district composites."""
from contextlib import ExitStack
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
import rasterio as rio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom

from scene_plan import SELECTED

ROOT = Path("data/01_inventory")
NAMES = ("blue", "green", "red", "nir", "swir1", "swir2")
RAW = ("blue","green","red","nir08","swir16","swir22","qa_pixel","qa_radsat")
FLAGS = ("fill", "dilated_cloud", "cirrus", "cloud", "shadow", "snow")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def save_table(path, rows):
    with path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def mask_scene(raw, inside):
    dn, qa, saturation = raw[:6], raw[6], raw[7]
    # All bands at a given pixel must come from the same set of observations.
    screened = inside & ((qa & 63) == 0) & (saturation == 0)
    valid = screened & (dn.min(axis=0) >= 7273) & (dn.max(axis=0) <= 43636)
    stats = {label:int(np.count_nonzero(inside & ((qa & (1 << bit)) != 0)))
             for bit,label in enumerate(FLAGS)}
    stats.update(radsat=int(np.count_nonzero(inside & (saturation != 0))),
                 qa_excluded=int((inside & ~screened).sum()),
                 range_excluded=int((screened & ~valid).sum()), used=int(valid.sum()))
    return valid, stats


def composite(pair, inside):
    total = np.zeros((6,*inside.shape), dtype="uint32")
    code = np.zeros(inside.shape, dtype="uint8")
    stats = []
    for k, raw in enumerate(pair):
        valid, s = mask_scene(raw, inside)
        total += np.where(valid,raw[:6],0)
        code |= valid.astype("uint8") << k
        stats.append(s)
    # With one or two clear values the median equals the arithmetic mean.
    count = (code>0).astype("uint8") + (code==3)
    value = total * 0.0000275 / np.maximum(count,1) - 0.2
    value[:,count==0] = -9999
    code[~inside] = 255
    count[~inside] = 255
    return value.astype("float32"), count, code, stats


def build(out):
    out.mkdir(parents=True,exist_ok=True)
    with (ROOT/"selected_scenes.csv").open(encoding="utf8") as f:
        records = {row["scene"]:row for row in csv.DictReader(f)}
    outline = json.loads((ROOT/"SOI.geojson").read_text())["geometry"]
    shape = transform_geom("EPSG:4326","EPSG:32644",outline)
    scene_stats,coverage = [],[]
    grid = None
    with ExitStack() as stack:
        files = {}
        for year,ids in SELECTED.items():
            if len(set(ids))!=2 or len(ids)!=2:
                raise ValueError("Expected two distinct inputs per year")
            for sid in ids:
                path = ROOT/"soi_scenes"/(sid+".tif")
                record = records[sid]
                if digest(path)!=record["sha256"] or not record["date"].startswith((f"{year}-10",f"{year}-11")):
                    raise ValueError(f"Unexpected source or acquisition date for {sid}")
                src = stack.enter_context(rio.open(path))
                if (src.tags().get("scene")!=sid or src.descriptions!=RAW or
                    set(src.dtypes)!={"uint16"} or src.crs.to_epsg()!=32644 or
                    (src.transform.a,src.transform.b,src.transform.d,src.transform.e)!=(30,0,0,-30)):
                    raise ValueError(f"Incorrect raw bands, CRS or resolution for {sid}")
                if grid is None:
                    grid = (src.transform,src.shape)
                    district = geometry_mask([shape],src.shape,src.transform,invert=True)
                if grid!=(src.transform,src.shape) or not np.array_equal(src.dataset_mask()>0,district):
                    raise ValueError(f"Grid or mask mismatch for {sid}")
                files[sid] = src
        common = district.copy()
        profile = dict(driver="GTiff",width=src.width,height=src.height,crs=src.crs,
                       transform=src.transform,tiled=True,blockxsize=256,blockysize=256,
                       compress="deflate",interleave="band",BIGTIFF="IF_SAFER")
        for year,ids in SELECTED.items():
            stats = [{},{}]
            totals = np.zeros(3,dtype="int64")
            dates = [records[i]["date"] for i in ids]
            print(year,*dates,flush=True)
            with rio.open(out/f"{year}.tif","w",**profile,count=6,dtype="float32",
                          nodata=-9999,predictor=3) as dst, rio.open(
                          out/f"{year}_quality.tif","w",**profile,count=2,dtype="uint8",nodata=255) as quality:
                dst.descriptions = NAMES
                dst.update_tags(district="Dehradun SOI",scene_ids=",".join(ids),dates=",".join(dates),
                                method="median of valid observations",units="unitless surface reflectance",
                                scaling="already applied DN * 0.0000275 - 0.2")
                quality.descriptions = ("valid_count","source_bits")
                quality.update_tags(first=dates[0],second=dates[1],source_bits="0 missing, 1 first, 2 second, 3 both")
                for _,window in dst.block_windows(1):
                    sl = window.toslices()
                    mask = district[sl]
                    pair = (files[i].read(window=window) for i in ids)
                    values,count,code,block = composite(pair,mask)
                    for accum,item in zip(stats,block):
                        for key,v in item.items():
                            accum[key] = accum.get(key,0)+v
                    common[sl] &= (count!=0)
                    totals += np.bincount(count[mask],minlength=3)
                    dst.write(values,window=window)
                    quality.write(np.stack([count,code]),window=window)
            for sid,row in zip(ids,stats):
                scene_stats.append(dict(scene=sid,date=records[sid]["date"],**row))
            coverage.append(dict(year=year,district_pixels=totals.sum(),missing=totals[0],
                                 one_date=totals[1],both_dates=totals[2],
                                 usable_percent=round(100*(1-totals[0]/totals.sum()),6)))
            print(coverage[-1],flush=True)
    with rio.open(out/"common_valid.tif","w",**profile,count=1,dtype="uint8",nodata=255) as dst:
        dst.write(np.where(district,common,255).astype("uint8"),1)
        dst.set_band_description(1,"valid_all_years")
    save_table(out/"scene_qa.csv",scene_stats)
    save_table(out/"coverage.csv",coverage)
    print("Comparable pixels",common.sum(),flush=True)


if __name__=="__main__":
    build(Path("outputs/soi/02"))
