"""Retrieve versioned public data for the fixed Dehradun study area."""
import sys, ssl, json, zipfile, time, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
sys.path.insert(0, ".packages")
import certifi
import numpy as np
import rasterio as rio
from rasterio.mask import mask
from rasterio.warp import transform_geom, reproject, Resampling

root=Path("data/01_inventory")
out=root/"support"
cache=Path(".cache/phase1")
for folder in (cache,out):
    folder.mkdir(exist_ok=True,parents=True)
geom=json.loads((root/"SOI.geojson").read_text())["geometry"]
ctx=ssl.create_default_context(cafile=certifi.where())
years=(2015,2020,2025)


def fetch(url,name):
    path=cache/name
    if not path.exists():
        for attempt in range(3):
            try:
                with urlopen(url,context=ctx,timeout=120) as response:
                    data=response.read()
                path.write_bytes(data)
                print(name,len(data),flush=True)
                break
            except OSError:
                if attempt==2:
                    raise
                time.sleep(3)
    return path


def sources():
    for year in years:
        for variable in ("POP","BUILT_S"):
            code=f"GHS_{variable}_E{year}_GLOBE_R2023A_54009_100"
            name=code+"_V1_0_R6_C26.zip"
            url=f"https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_{variable}_GLOBE_R2023A/{code}/V1-0/tiles/{name}"
            yield name,url
    for lat in [29,30,31]:
        for lon in [77,78]:
            tile=f"Copernicus_DSM_COG_10_N{lat}_00_E{lon:03}_00_DEM"
            yield tile+".tif",f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif"


def clip_ghsl(name,url):
    with zipfile.ZipFile(cache/name) as z:
        member,=[e for e in z.namelist() if e.lower().endswith(".tif")]
        path=cache/Path(member).name
        if not path.exists():
            path.write_bytes(z.read(member))
    with rio.open(path) as src:
        assert src.res==(100,100)
        poly=transform_geom("EPSG:4326",src.crs,geom)
        pixels,aff=mask(src,[poly],crop=True,filled=False)
        assert pixels.count()>300000
        label="population" if "_POP_" in name else "built_surface"
        year=name.split("_E")[1][:4]
        with rio.open(out/f"{label}_{year}.tif","w",driver="GTiff",width=pixels.shape[2],
                      height=pixels.shape[1],count=1,dtype="float32",nodata=-9999,
                      crs=src.crs,transform=aff,compress="deflate") as dst:
            dst.write(pixels.astype("float32").filled(-9999))
            dst.update_tags(source=url,year=year,units="people per cell" if label=="population" else "square metres per cell",
                            interpretation="projection" if year=="2025" else "modelled estimate")
            dst.set_band_description(1,label)


def elevation(items):
    with rio.open(next((root/"soi_scenes").glob("*.tif"))) as scene:
        profile=dict(driver="GTiff",width=scene.width,height=scene.height,crs=scene.crs,
                     transform=scene.transform,dtype="float32",nodata=-9999,count=1,compress="deflate")
        inside=scene.dataset_mask()>0
        # Retain one exterior pixel for the central differences at the district edge.
        grid=scene.transform*rio.Affine.translation(-1,-1)
        padded=np.full((scene.height+2,scene.width+2),-9999,dtype="float32")
        for name,url in items:
            with rio.open(cache/name) as src:
                reproject(rio.band(src,1),padded,dst_transform=grid,
                          dst_crs=scene.crs,dst_nodata=-9999,init_dest_nodata=False,
                          resampling=Resampling.bilinear)
    heights=padded[1:-1,1:-1].copy()
    assert padded.min()>0
    dy,dx=np.gradient(padded,30.0)
    slope=np.degrees(np.arctan(np.hypot(dx,dy)))[1:-1,1:-1].copy()
    slope[~inside]=-9999
    with rio.open(out/"slope.tif","w",**profile) as dst:
        dst.write(slope,1)
        dst.set_band_description(1,"Surface slope in degrees")
        dst.update_tags(source="Copernicus DEM GLO-30",units="degrees",method="Central differences at 30 m")
    heights[~inside]=-9999
    with rio.open(out/"elevation.tif","w",**profile) as dst:
        dst.write(heights,1)
        dst.set_band_description(1,"Copernicus GLO-30 surface elevation in metres")
        dst.update_tags(source="Copernicus DEM GLO-30",units="metres")


if __name__=="__main__":
    items=list(sources())
    with ThreadPoolExecutor(4) as pool:
        jobs=[pool.submit(fetch,url,name) for name,url in items]
        for job in jobs:
            job.result()
    for name,url in items[:6]:
        clip_ghsl(name,url)
    elevation(items[6:])
    (out/"raster_sources.json").write_text(json.dumps([
        dict(url=url,sha256=hashlib.sha256((cache/name).read_bytes()).hexdigest()) for name,url in items],indent=2))
