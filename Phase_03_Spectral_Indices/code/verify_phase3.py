"""Independent full-raster audit using Landsat band positions and float64 arithmetic."""
from contextlib import ExitStack
from importlib import import_module
from pathlib import Path
import json,os,sys

sys.path.insert(0,".packages")
os.environ["LULC_MODE"]="soi"
import numpy as np
import rasterio as rio
from preprocess_soi import digest,save_table

root=Path("outputs/soi")
srcdir,out=root/"02",root/"03"
names=("ndvi","ndbi","ndwi")


def check(test,detail):
    if not test:
        raise ValueError(detail)


def verify():
    ratio=import_module("03_indices").ratio
    probe=ratio(np.array([0.,1e-8,-1.,np.nan,1.,0.,.5]),np.array([0.,0.,2.,1.,0.,1.,.5]))
    np.testing.assert_allclose(probe,[np.nan]*4+[1.,-1.,0.],equal_nan=True)
    report=json.loads((srcdir/"verified.json").read_text())
    maskfile=srcdir/"common_valid.tif"
    check(digest(maskfile)==report["sha256"][maskfile.name],"Shared mask changed")
    with rio.open(maskfile) as ds:
        shared=ds.read(1)
        grid=(ds.crs,ds.shape,ds.transform)
    common=shared==1
    check(common.sum()==report["common_valid"],"Shared pixel count")
    intersection=shared!=255
    statistics=[]
    checksums={}
    for year in [2015,2020,2025]:
        source=srcdir/f"{year}.tif"
        checksum=digest(source)
        check(checksum==report["sha256"][source.name],"Input changed")
        paths=[out/source.name]+[out/f"{name}_{year}.tif" for name in names]
        with ExitStack() as stack:
            src=stack.enter_context(rio.open(source))
            combined,*singles=[stack.enter_context(rio.open(path)) for path in paths]
            check(src.descriptions==("blue","green","red","nir","swir1","swir2"),"Source band order")
            check((src.crs,src.shape,src.transform)==grid,"Source grid")
            check(combined.descriptions==names,"Index stack order")
            for ds in [combined,*singles]:
                check((ds.crs,ds.shape,ds.transform)==grid and ds.nodata==-9999,"Index grid or NoData")
                check(ds.tags()["source_sha256"]==checksum,"Source identity")
                check(ds.tags()["dates"]==src.tags()["dates"],"Acquisition dates")
            # One-based positions in the six-band composite. SWIR1 is Landsat B6.
            for i,(a,b) in enumerate([(4,3),(5,4),(2,4)]):
                name=names[i]
                check(singles[i].descriptions==(name,),name+" single-band label")
                errors=0.
                for row in range(0,src.height,256):
                    w=rio.windows.Window(0,row,src.width,min(256,src.height-row))
                    x,y=src.read([a,b],window=w,out_dtype="float64")
                    valid=(x>=0)&(y>=0)&(x+y>1e-6)&(shared[w.toslices()]!=255)
                    check(np.array_equal(valid,(x!=src.nodata)&(y!=src.nodata)),name+" unexpected input gap")
                    v=combined.read(i+1,window=w)
                    check(np.array_equal(v,singles[i].read(1,window=w)),name+" stack mismatch")
                    check(np.array_equal(v!=-9999,valid),name+" missing-data mismatch")
                    check((np.abs(v[valid])<=1).all(),name+" range error")
                    expected=2*x[valid]/(x[valid]+y[valid])-1
                    errors=max(errors,float(np.max(np.abs(expected-v[valid]),initial=0)))
                    intersection[w.toslices()] &= valid
                check(errors<2e-7,name+" formula error")
                value=combined.read(i+1)
                full=value[value!=-9999]
                matched=value[common]
                check((matched!=-9999).all(),name+" missing comparison pixel")
                lo,median,hi=np.percentile(matched,[2,50,98])
                statistics.append(dict(year=year,index=name.upper(),valid_pixels=len(full),
                    min_all=full.min(),max_all=full.max(),common_pixels=len(matched),
                    common_mean=matched.mean(dtype="float64"),common_median=median,
                    common_p02=lo,common_p98=hi,max_abs_error=errors))
                print(year,name,len(full),round(median,4),flush=True)
        for path in paths:
            checksums[path.name]=digest(path)
    check(np.array_equal(intersection,common),"Shared mask differs")
    save_table(out/"statistics.csv",statistics)
    checksums["statistics.csv"]=digest(out/"statistics.csv")
    result=dict(common_pixels=int(common.sum()),checks="All pixels, formulas, masks, range, grid, dates, source hashes and duplicate layers",
                tolerance=2e-7,max_abs_error=max(r["max_abs_error"] for r in statistics),sha256=checksums)
    (out/"verified.json").write_text(json.dumps(result,indent=2))
    print("Verified all nine maps and three stacks")


if __name__=="__main__":
    verify()
