"""Collect roads and place nodes from dated Geofabrik extracts. © OpenStreetMap contributors."""
from phase1_assets import cache,ctx,out,geom,years
from urllib.request import urlopen,Request
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,time,os
import osmium as osm
from shapely.geometry import Polygon,shape,mapping,MultiLineString
from shapely import prepare,contains_xy,from_wkb,intersects

area=shape(geom)
prepare(area)
base="https://download.geofabrik.de/asia/"
sources={2015:"india-150101",2020:"india-200101",2025:"india/central-zone-250101"}
sizes={2015:165379393,2020:680589439,2025:337600554}


def download(year):
    url=base+sources[year]+".osm.pbf"
    path=cache/f"{year}.osm.pbf"
    if path.exists() and path.stat().st_size==sizes[year]:
        return path
    if year==2025:
        with urlopen(base+"india/central-zone.poly",context=ctx,timeout=40) as r:
            pts=[list(map(float,s.split())) for s in r.read().decode().splitlines() if len(s.split())==2]
            if not Polygon(pts).covers(area):
                raise ValueError("Regional extract does not cover study area")
    for retry in range(5):
        size=path.stat().st_size if path.exists() else 0
        if size==sizes[year]:
            return path
        try:
            with urlopen(Request(url,headers={"Range":f"bytes={size}-"}),context=ctx,timeout=90) as r:
                if size and (r.status!=206 or not r.headers.get("Content-Range","").startswith(f"bytes {size}-")):
                    raise ValueError("Invalid resume offset")
                with path.open("ab") as f:
                    while data:=r.read(1024*1024):
                        f.write(data)
        except OSError as e:
            print(year,e,flush=True)
            time.sleep(3)
    if path.stat().st_size!=sizes[year]:
        raise ValueError("Incomplete archive")
    return path


def save(year,kind,features):
    if not features:
        raise ValueError(f"No {kind} in {year}")
    result=dict(type="FeatureCollection",features=features,
                attribution="© OpenStreetMap contributors, ODbL 1.0. Extract via Geofabrik.")
    (out/f"{kind}_{year}.geojson").write_text(json.dumps(result,ensure_ascii=False),encoding="utf8")


def extract(year,path):
    print(year,"extracting",flush=True)
    places,roads=[],[]
    l,b,r,t=area.bounds
    allowed={"motorway","trunk","primary","secondary","tertiary","residential","unclassified",
             "living_street","service","road","motorway_link","trunk_link","primary_link",
             "secondary_link","tertiary_link"}
    nodes=osm.FileProcessor(str(path),osm.osm.NODE).with_filter(osm.filter.TagFilter(
        *[("place",v) for v in ["city","town","village","hamlet"]]))
    for n in nodes:
        if l<=n.location.lon<=r and b<=n.location.lat<=t and contains_xy(area,n.location.lon,n.location.lat):
            places.append(dict(type="Feature",geometry=dict(type="Point",coordinates=[n.location.lon,n.location.lat]),
                       properties=dict(osm_id=n.id,place=n.tags["place"],name=n.tags.get("name",""))))
    ways=osm.FileProcessor(str(path)).with_locations("flex_mem").with_filter(
        osm.filter.EntityFilter(osm.osm.WAY)).with_filter(osm.filter.KeyFilter("highway"))
    factory=osm.geom.WKBFactory()
    batch=[]
    skipped=0

    def clip_batch():
        lines=from_wkb([item[0] for item in batch])
        for i in intersects(area,lines).nonzero()[0]:
            clipped=lines[i].intersection(area)
            if clipped.geom_type=="GeometryCollection":
                clipped=MultiLineString([g for g in clipped.geoms if g.geom_type=="LineString"])
            if clipped.geom_type in ("LineString","MultiLineString") and clipped.length>0:
                roads.append(dict(type="Feature",geometry=mapping(clipped),properties=batch[i][1]))
        batch.clear()

    for way in ways:
        kind=way.tags["highway"]
        if kind not in allowed or way.tags.get("area")=="yes" or len(way.nodes)<2:
            continue
        try:
            line=bytes.fromhex(factory.create_linestring(way))
        except (RuntimeError, osm.InvalidLocationError):
            skipped+=1
            continue
        batch.append((line,dict(osm_id=way.id,highway=kind,name=way.tags.get("name",""))))
        if len(batch)==4096:
            clip_batch()
    if batch:
        clip_batch()
    save(year,"roads",roads)
    save(year,"settlements",places)
    with path.open("rb") as f:
        digest=hashlib.file_digest(f,"sha256").hexdigest()
    doc=dict(url=base+sources[year]+".osm.pbf",snapshot=f"{year}-01-01",
             sha256=digest,roads=len(roads),places=len(places),invalid_ways_in_source=skipped)
    (out/f"osm_{year}.json").write_text(json.dumps(doc,indent=2))
    print(doc,flush=True)


if __name__=="__main__":
    with ThreadPoolExecutor(3) as pool:
        import sys
        targets=[int(arg) for arg in sys.argv[1:]] or years
        jobs={y:pool.submit(download,y) for y in targets}
        for y in targets:
            extract(y,jobs[y].result())
