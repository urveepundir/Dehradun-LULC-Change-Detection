"""Compare the three district outlines in an equal-area projection."""
import os
import json
import sys
from pathlib import Path
sys.path.insert(0,".packages")
os.environ["MPLCONFIGDIR"]=str(Path(".cache").resolve())
os.environ["MPLBACKEND"]="Agg"
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from shapely.plotting import plot_polygon
from shapely.geometry import mapping
from rasterio.warp import transform_geom
from importlib import import_module

equal_area=import_module("01_inventory").equal_area
root=Path("data/01_inventory")
old,soi,lgd=[equal_area(json.loads((root/f"{name}.geojson").read_text())["geometry"])
             for name in ["candidate","SOI","LGD"]]
if not all(g.is_valid and not g.is_empty for g in [old,soi,lgd]):
    raise ValueError("Invalid district geometry")
metrics={"official_reported_km2":3088,"original_km2":old.area/1e6,"SOI_km2":soi.area/1e6,
         "LGD_km2":lgd.area/1e6,"SOI_minus_original_km2":(soi-old).area/1e6,
         "original_minus_SOI_km2":(old-soi).area/1e6,
         "SOI_LGD_symmetric_difference_km2":soi.symmetric_difference(lgd).area/1e6,
         "SOI_LGD_iou_percent":100*soi.intersection(lgd).area/soi.union(lgd).area}
print(metrics)
(root/"comparison.json").write_text(json.dumps(metrics,indent=2))
fig,ax=plt.subplots(figsize=(7,8))
legend=[]
features=[]
for polygon,color,label in [(old&soi,"#b3c9c6","Shared area"),(soi-old,"#00766a","Added by SOI"),
                             (old-soi,"#ce542c","Outside SOI")]:
    plot_polygon(polygon,ax=ax,add_points=False,facecolor=color,edgecolor=color,linewidth=.4)
    legend.append(Patch(color=color,label=f"{label}  {polygon.area/1e6:,.1f} km²"))
    features.append(dict(type="Feature",properties={"area":label},
                         geometry=transform_geom("EPSG:6933","EPSG:4326",mapping(polygon))))
(root/"boundary_changes.geojson").write_text(json.dumps(dict(type="FeatureCollection",features=features)))
ax.set_aspect("equal")
ax.axis("off")
ax.legend(handles=legend,loc="center left",bbox_to_anchor=(1,.75),frameon=False,fontsize=10)
ax.set_title("Dehradun district | Boundary comparison",fontsize=16,pad=15)
fig.text(.5,.03,"Original analysis vs. Survey of India mirror   /   EPSG:6933",ha="center")
fig.tight_layout(rect=[0,.055,1,1])
fig.savefig(root/"comparison.png",dpi=135)
