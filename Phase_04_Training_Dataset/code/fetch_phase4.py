"""Download date-matched map labels, projected to the revised SOI grid."""
import json,ssl,sys,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlencode
from urllib.request import urlopen
sys.path.insert(0,".packages")
import certifi
import numpy as np
import rasterio as rio
from rasterio.warp import reproject,Resampling
from preprocess_soi import digest

dest=Path("data/04_reference")
dest.mkdir(exist_ok=True,parents=True)
cache=Path(".cache/phase4")
cache.mkdir(exist_ok=True,parents=True)
ctx=ssl.create_default_context(cafile=certifi.where())
service="https://ic.imagery1.arcgis.com/arcgis/rest/services/Sentinel2_10m_LandCover/ImageServer"
with rio.open("outputs/soi/02/common_valid.tif") as template:
    inside=template.read(1)!=255
    grid=template.transform
    w,h=template.width,template.height
    bbox=",".join(map(str,template.bounds))
    crs=template.crs


def download(url):
    for retry in range(3):
        try:
            with urlopen(url,context=ctx,timeout=150) as f:
                return f.read()
        except OSError:
            if retry==2:
                raise
            time.sleep(3)


def get_tile(item):
    name,url=item
    path=cache/name
    if not path.exists():
        data=download(url)
        if not data.startswith((b"II",b"MM")):
            raise ValueError(str(data[:350]))
        path.write_bytes(data)
    print(path,path.stat().st_size,flush=True)
    return path


def acquire(year):
    output=dest/f"{year}.tif"
    if year==2015:
        source="GLC_FCS30D v2"
        tasks=[]
        for lat in [30,35]:
            tile=f"2015-E75N{lat}"
            link=f"https://data.source.coop/portolan-mirrors/glc-fcs30d/glc_fcs30d/2015/E70-E75/{tile}/{tile}.tif"
            tasks.append((tile+".tif",link))
    else:
        source="Esri / Impact Observatory Sentinel-2 annual land cover"
        query=service+"/query?"+urlencode(dict(f="json",where=f"Year={year}",returnIdsOnly="true"))
        oid,=json.loads(download(query))["objectIds"]
        params=dict(bbox=bbox,bboxSR=32644,imageSR=32644,size=f"{w},{h}",format="tiff",
                    pixelType="U8",interpolation="RSP_NearestNeighbor",adjustAspectRatio="false",
                    mosaicRule=json.dumps(dict(mosaicMethod="esriMosaicLockRaster",lockRasterIds=[oid])),
                    renderingRule=json.dumps(dict(rasterFunction="None")),f="image")
        tasks=[(f"esri_{year}_{oid}.tif",service+"/exportImage?"+urlencode(params))]
    target=np.zeros((h,w),dtype="uint8")
    provenance=[]
    for name,link in tasks:
        path=get_tile((name,link))
        with rio.open(path) as src:
            print(year,src.shape,src.crs,src.count,src.bounds,flush=True)
            if src.count!=1 or src.dtypes[0]!="uint8":
                raise ValueError("Expected one categorical byte band")
            if year!=2015 and (src.shape!=(h,w) or src.crs!=crs or not src.transform.almost_equals(grid)):
                raise ValueError("Unexpected Esri export grid")
            reproject(rio.band(src,1),target,dst_transform=grid,dst_crs=crs,src_nodata=0,
                      dst_nodata=0,init_dest_nodata=False,resampling=Resampling.nearest)
        provenance.append(dict(url=link,sha256=digest(path)))
    target[~inside]=0
    values,counts=np.unique(target[inside],return_counts=True)
    print(year,values,counts,flush=True)
    if len(values)<5 or (target[inside]==0).mean()>.02:
        raise ValueError("Review reference coverage")
    with rio.open(output,"w",driver="GTiff",width=w,height=h,count=1,dtype="uint8",
                  nodata=0,crs=crs,transform=grid,compress="deflate",tiled=True) as dst:
        dst.write(target,1)
        dst.set_band_description(1,"source_class")
        dst.update_tags(source=source,year=year)
    entry=dict(year=year,source=source,tiles=provenance,sha256=digest(output))
    if year!=2015:
        entry.update(year_query=query,object_id=oid)
    (dest/f"{year}.json").write_text(json.dumps(entry,indent=2))


if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(acquire,[2015,2020,2025]))
