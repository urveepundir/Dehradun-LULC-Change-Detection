"""Calculate indices without dividing by zero."""
from common import *
from contextlib import ExitStack
import json
from preprocess_soi import digest


def ratio(a,b):
    usable = np.isfinite(a) & np.isfinite(b) & (a+b>1e-6) & (a>=0) & (b>=0)
    return np.divide(a-b,a+b,out=np.full_like(a,np.nan),where=usable)


def process_soi(year):
    source = folder(2)/f"{year}.tif"
    audit = json.loads((folder(2)/"verified.json").read_text())
    checksum = digest(source)
    if checksum != audit["sha256"][source.name]:
        raise ValueError("Phase 2 composite changed. Verify it before calculating indices.")
    pairs = {"ndvi":("nir","red"), "ndbi":("swir1","nir"), "ndwi":("green","nir")}
    out = folder(3)
    with rio.open(source) as src, ExitStack() as stack:
        if (src.descriptions != tuple(bands) or src.crs.to_epsg()!=audit["grid_epsg"]
                or list(src.shape)!=audit["shape"] or src.res!=(30,30)):
            raise ValueError("Unexpected Phase 2 bands or grid")
        def create(filename,names):
            profile=dict(src.profile,count=len(names),predictor=3)
            dst=stack.enter_context(rio.open(out/filename,"w",**profile))
            dst.descriptions=tuple(names)
            dst.update_tags(source=source.name,source_sha256=checksum,year=year,
                            dates=src.tags()["dates"],district="Dehradun SOI",units="dimensionless")
            for i,name in enumerate(names,1):
                a,b=pairs[name]
                dst.update_tags(i,formula=f"({a} - {b}) / ({a} + {b})")
            return dst

        annual=create(f"{year}.tif",pairs)
        single={name:create(f"{name}_{year}.tif",[name]) for name in pairs}
        valid=0
        for _,win in src.block_windows(1):
            image=dict(zip(bands,src.read(window=win,masked=True).filled(np.nan)))
            values=[]
            for name,(a,b) in pairs.items():
                layer=ratio(image[a],image[b])
                encoded=np.where(np.isfinite(layer),layer,src.nodata).astype("float32")
                single[name].write(encoded,1,window=win)
                values.append(encoded)
            block=np.stack(values)
            annual.write(block,window=win)
            valid+=int((block!=src.nodata).all(axis=0).sum())
        print(year,valid,"valid index pixels",flush=True)


if __name__=="__main__":
    for year in years:
        if int(os.getenv("LULC_YEAR",year))!=year:
            continue
        if mode=="soi":
            process_soi(year)
            continue
        image, profile = read(folder(2)/f"{year}.tif")
        blue, green, red, nir, swir, swir2 = image
        indices = np.stack([ratio(nir,red),ratio(swir,nir),ratio(green,nir)])
        write(folder(3)/f"{year}.tif",indices,profile,features[6:])
        print(year, "valid index pixels", np.isfinite(indices).all(axis=0).sum())
