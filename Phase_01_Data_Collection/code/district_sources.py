"""Extract district 49 from checksummed public mirror tables, preserving the old outline."""
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, ".packages")
import duckdb
from shapely import from_wkb
from shapely.geometry import mapping

BASE = "https://github.com/yashveeeeeeer/india-geodata/releases/download/admin/districts/"
SOURCES = {
    "SOI": ("State_LGD", "DISTRICT_L", "adcd7d176fe32c41a6fd154432b674a848682ae405056c6e35c271c192889568"),
    "LGD": ("state_lgd", "dist_lgd", "c205da56ce0538b33b2f66838a4032cef79be7585543686892c8a85a5d21aebc"),
}
root = Path("data/01_inventory")
root.mkdir(parents=True, exist_ok=True)
Path(".cache").mkdir(exist_ok=True)
for source, (state, district, digest) in SOURCES.items():
    name = source + "_Districts.parquet"
    table = Path(".cache") / name
    if not table.exists():
        with urlopen(BASE + name, timeout=120) as response:
            table.write_bytes(response.read())
    if hashlib.sha256(table.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Review the changed release for {name} before replacing the reference.")
    rows = duckdb.read_parquet(str(table)).filter(
        f"{state}=5 AND {district}='49'").fetchall()
    if len(rows)!=1 or "DEHRADUN" not in str(rows[0][:-1]).upper():
        raise ValueError("District identity mismatch")
    shape = from_wkb(rows[0][-1])
    if not shape.is_valid or shape.is_empty:
        raise ValueError("Invalid reference geometry")
    properties = dict(source=source, district="Dehradun", state="Uttarakhand",
                      district_lgd=49, state_lgd=5, mirror=BASE+name, sha256=digest)
    feature = dict(type="Feature", properties=properties, geometry=mapping(shape))
    (root/f"{source}.geojson").write_text(json.dumps(feature), encoding="utf8")
    print(source, shape.bounds)
