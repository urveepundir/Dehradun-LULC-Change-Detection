"""Collect six raw Landsat windows for the SOI outline, without changing previous results."""
import sys, json, time
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, ".packages")
import numpy as np
import rasterio as rio
from rasterio.features import bounds, geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import transform_geom, reproject
from rasterio.windows import Window, from_bounds
from scene_plan import SELECTED

root = Path("data/01_inventory")
out = root/"soi_scenes"
out.mkdir(exist_ok=True)
api = "https://planetarycomputer.microsoft.com/api/"
keys = ["blue","green","red","nir08","swir16","swir22","qa_pixel","qa_radsat"]


def layout(name):
    feature=json.loads((root/f"{name}.geojson").read_text())
    geom=transform_geom("EPSG:4326","EPSG:32644",feature["geometry"])
    l,b,r,t=bounds(geom)
    x,y=np.floor(l/30)*30,np.ceil(t/30)*30
    grid=from_origin(x,y,30,30)
    size=(int(np.ceil((y-b)/30)),int(np.ceil((r-x)/30)))
    return grid,geometry_mask([geom],size,grid,invert=True)


grid,inside=layout("SOI")
old,old_mask=layout("candidate")
h,w=inside.shape
row=int((grid.f-old.f)/30)
col=int((grid.c-old.c)/30)
stop=old_mask.shape[1]-col
if not (0<row<h and 0<col and 0<stop<w and h-row<=old_mask.shape[0]):
    raise ValueError("Boundary changed. Revisit the shared grid window.")


def populate(task):
    scene,key,url=task
    # The earlier cache contains unmasked rectangles. Only the old composites were clipped.
    path=Path(".cache")/f"{scene}_{key}.npy"
    pixels=np.zeros((h,w),dtype="uint16")
    if path.exists():
        cached=np.load(path,mmap_mode="r")
        if cached.shape!=old_mask.shape or cached.dtype!=np.uint16:
            raise ValueError("Unexpected cached window")
        pixels[row:,:stop]=cached[:h-row,col:]
        strips=[(0,row,0,w),(row,h,stop,w)]
    else:
        strips=[(0,h,0,w)]
    for attempt in range(3):
        try:
            with rio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",GDAL_HTTP_TIMEOUT="45"):
                with rio.open(url) as src:
                    if src.crs.to_epsg()!=32644:
                        raise ValueError("Unexpected CRS")
                    for top,bottom,left,right in strips:
                        rr,cc=np.nonzero(inside[top:bottom,left:right])
                        if not len(rr):
                            continue
                        y,x=top+int(rr.min()),left+int(cc.min())
                        target=pixels[y:top+rr.max()+1,x:left+cc.max()+1]
                        transform=grid*rio.Affine.translation(x,y)
                        ext=rio.transform.array_bounds(*target.shape,transform)
                        win=from_bounds(*ext,src.transform)
                        clip=Window(int(win.col_off)-2,int(win.row_off)-2,int(win.width)+5,int(win.height)+5)
                        reproject(src.read(1,window=clip),target,src_transform=src.window_transform(clip),
                                  src_crs=src.crs,dst_transform=transform,dst_crs=src.crs)
            return pixels
        except rio.errors.RasterioError:
            time.sleep(2)
    raise RuntimeError(f"Could not read {scene} {key}") from None


def get(path):
    with urlopen(api+path,timeout=60) as response:
        return json.load(response)


for scenes in SELECTED.values():
    for scene in scenes:
        dest=out/f"{scene}.tif"
        if dest.exists():
            continue
        item=get("stac/v1/collections/landsat-c2-l2/items/"+scene)
        token=get("sas/v1/token/landsat-c2-l2")["token"]
        tasks=[(scene,k,item["assets"][k]["href"]+"?"+token) for k in keys]
        tmp=dest.with_suffix(".part")
        with ThreadPoolExecutor(6) as pool, rio.open(tmp,"w",driver="GTiff",width=w,height=h,
                count=8,dtype="uint16",crs="EPSG:32644",transform=grid,compress="deflate",
                tiled=True,interleave="band") as dst:
            dst.descriptions=tuple(keys)
            dst.update_tags(scene=scene,source="USGS Landsat 8 C2 L2",study_mask="SOI")
            for i,values in enumerate(pool.map(populate,tasks),1):
                values[~inside]=0
                dst.write(values,i)
            dst.write_mask(inside)
        tmp.replace(dest)
        print(scene, "saved",flush=True)
