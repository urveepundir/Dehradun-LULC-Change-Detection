"""Recalculate every output from the original windows, scaling before averaging."""
from pathlib import Path
import sys
import json
from contextlib import ExitStack
sys.path.insert(0,".packages")
import numpy as np
import rasterio as rio
from rasterio.features import geometry_mask
from rasterio.warp import transform_geom
from preprocess_soi import ROOT, NAMES, digest, save_table, composite
import csv

out=Path("outputs/soi/02")


def check(ok,message):
    if not ok:
        raise ValueError(message)


def test_flags():
    # Include all QA exclusion bits, water, saturation, DN limits, and missing data.
    a=np.full((8,1,16),12000,dtype=np.uint16)
    a[6:]=0
    a[6,0,:6]=[1,2,4,8,16,32]
    a[6,0,6]=128
    a[7,0,7]=2
    a[0,0,8:12]=[7272,7273,43636,43637]
    b=a.copy()
    b[6]=1
    b[6,0,12:14]=0
    b[:6]=20000
    a[6,0,13:15]=1
    inside=np.ones((1,16),bool)
    inside[0,15]=False
    data,count,code,_=composite([a,b],inside)
    np.testing.assert_array_equal(code[0],[0,0,0,0,0,0,1,0,0,1,1,0,3,2,0,255])
    np.testing.assert_array_equal(count[0],[0,0,0,0,0,0,1,0,0,1,1,0,2,1,0,255])
    np.testing.assert_allclose(data[0,0,[6,9,10,12,13]],[.13,.0000075,.99999,.24,.35],atol=1e-7)
    check((data[:,(count==0)|(count==255)]==-9999).all(),"NoData handling")


def rows(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def verify():
    test_flags()
    records=rows(ROOT/"selected_scenes.csv")
    table=rows(out/"coverage.csv")
    qa={r["scene"]:r for r in rows(out/"scene_qa.csv")}
    geo=transform_geom("EPSG:4326","EPSG:32644",json.loads((ROOT/"SOI.geojson").read_text())["geometry"])
    stats=[]
    files=[]
    with rio.open(out/"common_valid.tif") as footprint:
        shared=footprint.read(1)
        grid=(footprint.shape,footprint.transform,footprint.crs)
        inside=geometry_mask([geo],footprint.shape,footprint.transform,invert=True)
        check(footprint.nodata==255 and footprint.res==(30,30) and footprint.crs.to_epsg()==32644,"Common grid")
    expected=inside.copy()
    for year in [2015,2020,2025]:
        pair=sorted([r for r in records if int(r["year"])==year],key=lambda r:r["date"])
        check(len(pair)==2,"Input pair")
        with ExitStack() as stack:
            sources=[]
            for entry in pair:
                path=ROOT/"soi_scenes"/(entry["scene"]+".tif")
                check(digest(path)==entry["sha256"],str(path))
                sources.append(stack.enter_context(rio.open(path)))
            dst=stack.enter_context(rio.open(out/f"{year}.tif"))
            quality=stack.enter_context(rio.open(out/f"{year}_quality.tif"))
            for ds in [*sources,dst,quality]:
                check((ds.shape,ds.transform,ds.crs)==grid,"Grid mismatch")
            check(dst.descriptions==NAMES and dst.nodata==-9999 and quality.nodata==255,"Band metadata")
            check(dst.tags()["dates"]==",".join(r["date"] for r in pair),"Source date mismatch")
            counts=np.zeros(3,"int64")
            used=np.zeros(2,"int64")
            for start in range(0,dst.height,256):
                win=rio.windows.Window(0,start,dst.width,min(256,dst.height-start))
                sl=win.toslices()
                flags=[]
                acc=np.zeros((6,int(win.height),dst.width),"float64")
                for k,src in enumerate(sources):
                    raw=src.read(window=win)
                    valid=inside[sl] & (raw[7]==0)
                    for flag in [1,2,4,8,16,32]:
                        valid &= (raw[6]&flag)==0
                    sr=raw[:6].astype("float64")*2.75e-5-.2
                    valid &= ((sr>=0)&(sr<=1)).all(axis=0)
                    used[k]+=valid.sum()
                    acc[:,valid]+=sr[:,valid]
                    flags.append(valid)
                n=flags[0].astype("uint8")+flags[1]
                codes=flags[0]+2*flags[1]
                valid=n>0
                counts+=np.bincount(n[inside[sl]],minlength=3)
                expected[sl]&=valid
                q=quality.read(window=win)
                check(np.array_equal(q[0],np.where(inside[sl],n,255)),"Observation count")
                check(np.array_equal(q[1],np.where(inside[sl],codes,255)),"Source code")
                actual=dst.read(window=win)
                check((actual[:,~valid]==-9999).all(),"Wrong value outside valid coverage")
                acc[:,n==2]*=.5
                check(np.allclose(actual[:,valid],acc[:,valid],rtol=0,atol=5e-8),"Reflectance mismatch")
            row=next(r for r in table if int(r["year"])==year)
            check(list(counts)==[int(row[k]) for k in ["missing","one_date","both_dates"]],"Coverage report")
            check(list(used)==[int(qa[r["scene"]]["used"]) for r in pair],"Scene totals")
            for i,band in enumerate(NAMES,1):
                values=dst.read(i,masked=True).compressed()
                check(len(values)==counts[1]+counts[2] and values.min()>=0 and values.max()<=1,"Band range")
                lo,mid,hi=np.percentile(values,[2,50,98])
                stats.append(dict(year=year,band=band,pixels=len(values),minimum=values.min(),
                                  p02=lo,median=mid,p98=hi,maximum=values.max()))
            print(year,"verified",sum(counts[1:]),"pixels across all six bands",flush=True)
        files.extend([out/f"{year}.tif",out/f"{year}_quality.tif"])
    check(np.array_equal(shared,np.where(inside,expected,255)),"Shared mask differs")
    save_table(out/"band_stats.csv",stats)
    files.append(out/"common_valid.tif")
    result=dict(grid_epsg=32644,shape=list(inside.shape),district_pixels=int(inside.sum()),
                common_valid=int(expected.sum()),excluded=int((inside&~expected).sum()),
                checks="QA edge cases, input hashes, all band values, counts, source dates, common mask",
                boundary_sha256=digest(ROOT/"SOI.geojson"),
                sha256={f.name:digest(f) for f in files})
    (out/"verified.json").write_text(json.dumps(result,indent=2))
    print("Passed. Common pixels:",result["common_valid"])


if __name__=="__main__":
    verify()
