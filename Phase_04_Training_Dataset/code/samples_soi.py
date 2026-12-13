"""Build annual training, validation and test tables using map-based reference labels."""
import json
from common import *
from preprocess_soi import digest
from rasterio.warp import transform
from scipy.ndimage import uniform_filter

reference=Path("data/04_reference")
out=folder(4)
labels=["Built-up","Vegetation/Forest","Agriculture","Water","Barren/Open"]
codes_2015=[[190],[51,52,61,62,71,72,81,82,91,92,120,121,122,130],
            [10,11,12,20],[210],[150,152,153,200,201,202]]
codes_esri=[[7],[2,11],[5],[1],[8]]
splits=["train","validation","test"]
# 80 pixels = 2.4 km. Four pixels excluded on each edge of every block.
size=80
margin=4
seed=4804


def verified_input(phase,name):
    f=folder(phase)/name
    audit=json.loads((folder(phase)/"verified.json").read_text())
    if digest(f)!=audit["sha256"][name]:
        raise ValueError(f"Changed phase {phase} input: {name}")
    return f


def sample_pool(mask,agreement,limit,rng,blocked,training):
    # Randomize within each block. Give each block a first pick before revisiting.
    r,c=np.nonzero(mask)
    blocks=(r//size)*1000+c//size
    noise=rng.random(len(r))
    if training:
        noise-=agreement[r,c].astype(float)
    order=np.lexsort((noise,blocks))
    b=blocks[order]
    pos=np.arange(len(b))
    within=pos-np.maximum.accumulate(np.where(np.r_[True,b[1:]!=b[:-1]],pos,0))
    picks=order[np.lexsort((rng.random(len(b)),within))]
    kept=[]
    for i in picks:
        y,x=int(r[i]),int(c[i])
        if blocked[y,x]:
            continue
        kept.append((y,x))
        blocked[y-1:y+2,x-1:x+2]=True
        if len(kept)==limit:
            break
    if not kept:
        raise ValueError("Class missing from a spatial split")
    return np.array(kept).T


def main():
    with rio.open(verified_input(2,"common_valid.tif")) as src:
        inside=src.read(1)==1
        profile=src.profile
        aff,crs=src.transform,src.crs
    h,w=inside.shape
    rr,cc=np.ogrid[:h,:w]
    design=np.random.default_rng(seed).choice(3,size=((h+size-1)//size,(w+size-1)//size),p=[.6,.2,.2])
    split_map=design[rr//size,cc//size].astype("uint8")
    interior=(rr%size>=margin)&(rr%size<size-margin)&(cc%size>=margin)&(cc%size<size-margin)
    split_map[~interior]=3
    split_map[~inside]=255
    write(out/"spatial_split.tif",split_map[None],profile,["0_train_1_validation_2_test_3_buffer"],True)
    log=[]
    for year in years:
        ref=reference/f"{year}.tif"
        info=json.loads((reference/f"{year}.json").read_text())
        if digest(ref)!=info["sha256"] or info["year"]!=year:
            raise ValueError("Reference hash or year mismatch")
        with rio.open(ref) as src:
            if grid(src.profile)!=grid(profile) or src.tags()["year"]!=str(year):
                raise ValueError("Reference grid or year mismatch")
            raw=src.read(1)
        lut=np.full(256,255,dtype="uint8")
        for k,codes in enumerate(codes_2015 if year==2015 else codes_esri):
            lut[codes]=k
        mapped=lut[raw]
        mapped[~inside]=255
        write(out/f"labels_{year}.tif",mapped[None],profile,["class_id"],True)
        blocked=np.zeros_like(inside)
        records=[]
        rng=np.random.default_rng(seed+year)
        for k in (4,3,2,0,1):
            mask=mapped==k
            agreement=np.rint(uniform_filter(mask.astype("float32"),3,mode="constant")*9).astype("uint8")
            for s,name in enumerate(splits):
                eligible=mask & (split_map==s)
                target=(600,200,200)[s]
                r,c=sample_pool(eligible,agreement,target,rng,blocked,s==0)
                records.append(pd.DataFrame(dict(year=year,row=r,col=c,block=(r//size)*1000+c//size,
                    split=name,class_id=k,class_name=labels[k],source=info["source"],
                    source_code=raw[r,c],same_class_3x3=agreement[r,c])))
                log.append(dict(year=year,split=name,class_id=k,eligible=int(eligible.sum()),
                                sampled=len(r),blocks=len(np.unique((r//size)*1000+c//size))))
        df=pd.concat(records,ignore_index=True)
        x,y=rio.transform.xy(aff,df.row.to_numpy(),df.col.to_numpy())
        df["longitude"],df["latitude"]=transform(crs,"EPSG:4326",x,y)
        df["sample_id"]=[f"{year}-{r}-{c}" for r,c in zip(df.row,df.col)]
        for phase,names in [(2,bands),(3,features[6:])]:
            with rio.open(verified_input(phase,f"{year}.tif")) as src:
                if grid(src.profile)!=grid(profile) or list(src.descriptions)!=names:
                    raise ValueError("Unexpected feature raster")
                for num,key in enumerate(names,1):
                    df[key]=src.read(num)[df.row,df.col]
        if df.duplicated(["row","col"]).any() or not np.isfinite(df[features]).all().all() or (df[features].abs()>1).any().any():
            raise ValueError("Invalid or duplicate training data")
        df=df.sample(frac=1,random_state=year).reset_index(drop=True)
        df.to_csv(out/f"{year}.csv",index=False)
        for name in splits:
            df[df.split==name].to_csv(out/f"{year}_{name}.csv",index=False)
        counts=pd.crosstab(df.split,df.class_id).loc[splits]
        counts.to_csv(out/f"{year}_counts.csv")
        print(year,counts,flush=True)
    pd.DataFrame(log).to_csv(out/"sampling.csv",index=False)
    (out/"features.json").write_text(json.dumps(dict(predictors=features,target="class_id",classes=labels,
        block_pixels=size,edge_pixels=margin,seed=seed,GLC_FCS30D=codes_2015,Esri=codes_esri),indent=2))


if __name__=="__main__":
    main()
