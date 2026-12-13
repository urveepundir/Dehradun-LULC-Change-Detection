"""Audit exported samples against the original reference rasters and all nine features."""
from pathlib import Path
from itertools import combinations
import sys,json
sys.path.insert(0,".packages")
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform
from scipy.spatial import cKDTree
from preprocess_soi import digest

root=Path("outputs/soi")
out=root/"04"
refs=Path("data/04_reference")
predictors=["blue","green","red","nir","swir1","swir2","ndvi","ndbi","ndwi"]
splits=["train","validation","test"]


def require(test,reason):
    if not test:
        raise ValueError(reason)


def main():
    meta=json.loads((out/"features.json").read_text())
    require(meta["predictors"]==predictors,"Unexpected predictor columns")
    with rio.open(root/"02/common_valid.tif") as src:
        shared=src.read(1)==1
        shape,aff,crs=src.shape,src.transform,src.crs
    def raster(path):
        src=rio.open(path)
        require((src.shape,src.transform,src.crs)==(shape,aff,crs),str(path))
        return src
    with raster(out/"spatial_split.tif") as src:
        split_map=src.read(1)
    observations=[]
    stats=[]
    breakdown=[]
    files=[out/"features.json",out/"spatial_split.tif",out/"sampling.csv"]
    for year in (2015,2020,2025):
        f=out/f"{year}.csv"
        df=pd.read_csv(f)
        files.append(f)
        observations.append(df)
        require((df.year==year).all() and not df.isna().any().any(),"Missing fields")
        require(not df.duplicated(["row","col"]).any(),"Repeated pixel")
        r,c=df.row.to_numpy(),df.col.to_numpy()
        require(shared[r,c].all(),"Invalid input pixel")
        require(np.array_equal(df.block,(r//80)*1000+c//80),"Block ID")
        require(all(((x%80>=4)&(x%80<76)).all() for x in (r,c)),"Buffer violation")
        require(np.array_equal(np.array(splits)[split_map[r,c]],df.split),"Split map")
        x,y=transform("EPSG:4326",crs,df.longitude.to_numpy(),df.latitude.to_numpy())
        np.testing.assert_allclose(x,aff.c+30*(c+.5),atol=.001,rtol=0)
        np.testing.assert_allclose(y,aff.f-30*(r+.5),atol=.001,rtol=0)
        ref=refs/f"{year}.tif"
        info=json.loads(ref.with_suffix(".json").read_text())
        require(digest(ref)==info["sha256"] and info["year"]==year,"Reference provenance")
        require((df.source==info["source"]).all(),"Source identity")
        with raster(ref) as src:
            source=src.read(1)
        require(np.array_equal(source[r,c],df.source_code),"Reference class mismatch")
        codes=meta["GLC_FCS30D" if year==2015 else "Esri"]
        mapped=np.full(shape,255,"uint8")
        for i,group in enumerate(codes):
            mapped[np.isin(source,group)&shared]=i
        labels=out/f"labels_{year}.tif"
        with raster(labels) as src:
            require(np.array_equal(mapped,src.read(1)),"Class mapping")
        files.append(labels)
        require(np.array_equal(mapped[r,c],df.class_id),"Class ID")
        require(np.array_equal(np.array(meta["classes"])[df.class_id],df.class_name),"Class names")
        same=sum((mapped[r+dr,c+dc]==df.class_id).astype(int) for dr in [-1,0,1] for dc in [-1,0,1])
        require(np.array_equal(same,df.same_class_3x3),"Neighborhood counts")
        for phase,names in [("02",predictors[:6]),("03",predictors[6:])]:
            path=root/phase/f"{year}.tif"
            require(digest(path)==json.loads((root/phase/"verified.json").read_text())["sha256"][path.name],"Source hash")
            with raster(path) as src:
                require(list(src.descriptions)==names,"Feature order")
                for i,name in enumerate(names,1):
                    np.testing.assert_array_equal(src.read(i)[r,c],df[name].to_numpy(dtype="float32"))
        require(np.isfinite(df[predictors]).all().all() and df[predictors].abs().max().max()<=1,"Invalid features")
        counts_file=out/f"{year}_counts.csv"
        files.append(counts_file)
        counts=pd.read_csv(counts_file,index_col=0)
        for key in splits:
            part=df[df.split==key].reset_index(drop=True)
            path=out/f"{year}_{key}.csv"
            pd.testing.assert_frame_equal(part,pd.read_csv(path))
            files.append(path)
            require(set(part.class_id)==set(range(5)),"Missing class")
            for i,group in part.groupby("class_id"):
                require(len(group)==counts.loc[key,str(i)],"Class balance table")
                stats.append(dict(year=year,split=key,class_id=i,class_name=meta["classes"][i],
                                  samples=len(group),blocks=group.block.nunique(),
                                  pure_3x3=int((group.same_class_3x3==9).sum())))
            for (i,code),group in part.groupby(["class_id","source_code"]):
                breakdown.append(dict(year=year,split=key,class_id=i,source_code=code,samples=len(group)))
        print(year,len(df),"sample rows verified",flush=True)
    allrows=pd.concat(observations,ignore_index=True)
    require(allrows.sample_id.is_unique and allrows.groupby("block").split.nunique().max()==1,"Spatial leakage")
    require(allrows.groupby(["row","col"]).split.nunique().max()==1,"Cross-year pixel leakage")
    xy={name:allrows.loc[allrows.split==name,["row","col"]].values*30 for name in splits}
    distances={a+"_"+b:float(cKDTree(xy[a]).query(xy[b])[0].min()) for a,b in combinations(splits,2)}
    require(min(distances.values())>=270,"Insufficient separation")
    pd.DataFrame(stats).to_csv(out/"quality.csv",index=False)
    pd.DataFrame(breakdown).to_csv(out/"source_counts.csv",index=False)
    files.extend([out/"quality.csv",out/"source_counts.csv"])
    result=dict(rows=len(allrows),split_counts=allrows.split.value_counts().to_dict(),
                min_cross_split_metres=distances,shared_blocks_between_splits=0,
                missing_fields=0,within_year_duplicate_pixels=0,verified_features=predictors,
                label_type="Spatially held-out map labels. No field validation.",
                sha256={f.name:digest(f) for f in files})
    (out/"verified.json").write_text(json.dumps(result,indent=2))
    print(result["split_counts"],distances)


if __name__=="__main__":
    main()
