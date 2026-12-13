"""Phase 1. Screen Landsat scenes by intersection with the SOI study polygon."""
import csv
import sys
sys.path.insert(0,".packages")
import json
from pathlib import Path
from urllib.request import urlopen
from rasterio.warp import transform_geom
from shapely.geometry import shape
from scene_plan import SELECTED

root = Path("data/01_inventory")
endpoint = "https://planetarycomputer.microsoft.com/api/stac/v1/search"


def equal_area(geometry):
    return shape(transform_geom("EPSG:4326", "EPSG:6933", geometry))


def search(year, bbox):
    url = (f"{endpoint}?collections=landsat-c2-l2&bbox={bbox}&limit=500"
           f"&datetime={year}-10-01T00:00:00Z/{year}-11-30T23:59:59Z")
    with urlopen(url, timeout=90) as response:
        result = json.load(response)
    if any(link["rel"]=="next" for link in result["links"]):
        raise ValueError("Search has more pages. Split the date range before reporting counts.")
    return result["features"]


def inventory():
    geom = json.loads((root/"SOI.geojson").read_text())["geometry"]
    district = equal_area(geom)
    bbox = ",".join(map(str, shape(geom).bounds))
    rows = []
    for year, plan in SELECTED.items():
        seen = set()
        for item in search(year,bbox):
            sid, props = item["id"], item["properties"]
            if props["platform"]!="landsat-8" or not sid.endswith("_T1") or sid in seen:
                continue
            footprint = equal_area(item["geometry"])
            overlap = district.intersection(footprint).area / district.area
            if overlap <= 0:
                continue
            seen.add(sid)
            selected = sid in plan
            if selected and overlap < .99999:
                raise ValueError(f"Review incomplete footprint for {sid}")
            rows.append(dict(year=year, scene=sid, date=props["datetime"][:10],
                             scene_cloud_percent=props.get("eo:cloud_cover"),
                             district_footprint_percent=round(100*overlap,6),
                             selected=int(selected),
                             source=f"{endpoint[:-6]}collections/landsat-c2-l2/items/{sid}"))
        if not seen.issuperset(plan):
            raise ValueError(f"Missing selected scenes {set(plan)-seen}")
        print(year, len(seen), "intersecting scenes,", len(plan), "selected")
    with (root/"soi_inventory.csv").open("w",newline="",encoding="utf8") as handle:
        writer=csv.DictWriter(handle,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(sorted(rows,key=lambda x:(x["date"],x["scene"])))


if __name__=="__main__":
    inventory()
