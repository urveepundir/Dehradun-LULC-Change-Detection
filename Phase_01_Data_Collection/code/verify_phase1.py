"""Offline checks of the raw observations, grid, boundary mask and QA coverage."""
import json,sys,hashlib
from pathlib import Path
sys.path.insert(0,".packages")
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from scene_plan import SELECTED

root=Path("data/01_inventory")
catalog=pd.read_csv(root/"soi_inventory.csv").set_index("scene",verify_integrity=True)
selected=catalog[catalog.selected==1]
assert set(selected.index)=={s for scenes in SELECTED.values() for s in scenes}
geom=json.loads((root/"SOI.geojson").read_text())["geometry"]
district=transform_geom("EPSG:4326","EPSG:32644",geom)
grid=None
rows=[]
for year,scenes in SELECTED.items():
    clear=[]
    for scene in scenes:
        path=root/"soi_scenes"/(scene+".tif")
        with rio.open(path) as src:
            assert src.descriptions==("blue","green","red","nir08","swir16","swir22","qa_pixel","qa_radsat")
            assert src.tags()["scene"]==scene and src.crs.to_epsg()==32644 and src.res==(30,30)
            if grid is None:
                grid=src.transform,src.shape
                inside=geometry_mask([district],src.shape,src.transform,invert=True)
            assert grid==(src.transform,src.shape)
            assert np.array_equal(src.dataset_mask()>0,inside)
            qa=src.read(7)[inside]
            assert np.all(qa>0), "Missing QA inside the boundary"
            valid=((qa&63)==0)&(src.read(8)[inside]==0)
            qa_count=int(valid.sum())
            for band in range(1,7):
                valid &= src.read(band)[inside]>0
            assert valid.any(), "No usable pixels"
            clear.append(valid)
        with path.open("rb") as file:
            digest=hashlib.file_digest(file,"sha256").hexdigest()
        rows.append(dict(scene=scene,**selected.loc[scene].to_dict(),district_pixels=len(valid),
                         excluded_zero_dn=qa_count-int(valid.sum()),
                         clear_pixels=valid.sum(),clear_percent=100*valid.mean(),sha256=digest))
    count=np.sum(clear,axis=0)
    for record in rows[-len(scenes):]:
        record.update(year_missing_pixels=int((count==0).sum()),year_clear_percent=100*(count>0).mean())
    print(year,len(count),"district pixels,",np.bincount(count,minlength=3),"with 0, 1, 2 usable observations")
pd.DataFrame(rows).to_csv(root/"selected_scenes.csv",index=False)
print("Phase 1 checks passed")
