"""Recheck the saved Phase 1 supporting data, offline, and generate a compact report."""
import csv
import hashlib
import json
from phase1_assets import root,out,geom,years,np,rio,transform_geom
from rasterio.features import geometry_mask
from shapely.geometry import shape
from shapely import prepare
from pathlib import Path

area=shape(geom)
tolerance=area.buffer(1e-9)
prepare(tolerance)
manifest=[]
summary=[]


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def record(path,year,source,units,count):
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    manifest.append(dict(file=path.name,year=year,source=source,units=units,
                         count=count,sha256=digest))


def raster(label,year=None):
    path=out/(label+(f"_{year}" if year else "")+".tif")
    with rio.open(path) as src:
        poly=transform_geom("EPSG:4326",src.crs,geom)
        valid=geometry_mask([poly],src.shape,src.transform,invert=True)
        a=src.read(1,masked=True)
        check(np.array_equal(~np.ma.getmaskarray(a),valid),f"Unexpected data gaps in {path}")
        values=a.compressed()
        check(np.isfinite(values).all() and values.min()>=0 and values.max()>0,path)
        if not year:
            with rio.open(next((root/"soi_scenes").glob("*.tif"))) as ref:
                check((src.shape,src.transform,src.crs)==(ref.shape,ref.transform,ref.crs),"Elevation misaligned")
            check(values.max()<(90 if label=="slope" else 9000),"Unexpected surface range")
            print(f"{label} {values.min():.1f} to {values.max():.1f} {src.tags()['units']}")
        else:
            check(src.res==(100,100) and src.tags()["year"]==str(year),path)
            if label=="built_surface":
                check(values.max()<=10000,path)
        record(path,year,src.tags()["source"],src.tags()["units"],int(values.size))
        return float(values.sum(dtype="float64")),(src.crs,src.shape,src.transform)


def vectors(kind,year):
    path=out/f"{kind}_{year}.geojson"
    meta=json.loads((out/f"osm_{year}.json").read_text())
    data=json.loads(path.read_text(encoding="utf8"))["features"]
    key="roads" if kind=="roads" else "places"
    check(len(data)==meta[key]>0 and meta["snapshot"]==f"{year}-01-01",path)
    ids=set()
    for feature in data:
        g=shape(feature["geometry"])
        properties=feature["properties"]
        check(not g.is_empty and g.is_valid and tolerance.covers(g),f"Invalid or out-of-district feature in {path}")
        check(properties["osm_id"] not in ids,path)
        ids.add(properties["osm_id"])
        if kind=="roads":
            check(g.geom_type in ("LineString","MultiLineString") and g.length>0 and properties["highway"],path)
        else:
            check(g.geom_type=="Point" and properties["place"] in ["city","town","hamlet","village"],path)
    record(path,year,meta["url"],"OSM features",len(data))
    return len(data)


def export(name,rows):
    with (out/name).open("w",newline="",encoding="utf8") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    raster("elevation")
    raster("slope")
    grids=set()
    for year in years:
        pop,grid=raster("population",year)
        built,bgrid=raster("built_surface",year)
        grids.update([grid,bgrid])
        check(len(grids)==1,"GHSL grids differ")
        summary.append(dict(year=year,roads=vectors("roads",year),settlements=vectors("settlements",year),
                            population_grid_sum=round(pop),built_surface_km2=round(built/1e6,3),
                            ghsl_status="projection" if year==2025 else "modelled estimate"))
        print(summary[-1])
    check(len(manifest)==14,"Missing supporting files")
    export("inventory.csv",manifest)
    export("summary.csv",summary)
    print("All 14 supporting layers passed")
