"""Create an overview from the verified Phase 1 support layers."""
import os
import json
from pathlib import Path
os.environ["MPLCONFIGDIR"]=str(Path(".cache").resolve())
os.environ["MPLBACKEND"]="Agg"
from phase1_assets import out,geom,rio,np,years,transform_geom,reproject
from shapely.geometry import shape
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LogNorm

fig,axes=plt.subplots(2,4,figsize=(14,10))
fig.patch.set_facecolor("#f8f9f6")
fig.text(.045,.95,"Dehradun district    /    Phase 1 supporting data",fontsize=21,weight="bold",color="#163d45")
fig.text(.045,.91,"Each map uses the same district outline. Road and settlement counts depend on mapping coverage.",fontsize=11)
outline=shape(transform_geom("EPSG:4326","EPSG:32644",geom))
with rio.open(out/"elevation.tif") as ref:
    display_shape=(ref.height//4,ref.width//4)
    display_grid=ref.transform*rio.Affine.scale(ref.width/display_shape[1],ref.height/display_shape[0])


def preview(path):
    values=np.full(display_shape,-9999,dtype="float32")
    with rio.open(path) as src:
        reproject(rio.band(src,1),values,dst_transform=display_grid,dst_crs="EPSG:32644",dst_nodata=-9999)
    return np.ma.masked_equal(values,-9999)
for ax in axes.flat:
    ax.set_axis_off()
for i,y in enumerate(years):
    ax=axes[0,i]
    ax.fill(*outline.exterior.xy,color="#e0e7e5",edgecolor="#556d70",lw=.5)
    lines=[]
    roads=json.loads((out/f"roads_{y}.geojson").read_text(encoding="utf8"))["features"]
    for geometry in transform_geom("EPSG:4326","EPSG:32644",[f["geometry"] for f in roads]):
        line=shape(geometry)
        lines.extend(np.array(g.coords) for g in getattr(line,"geoms",[line]))
    ax.add_collection(LineCollection(lines,colors="#365a71",linewidths=.32))
    pts=json.loads((out/f"settlements_{y}.geojson").read_text(encoding="utf8"))["features"]
    x,z=zip(*[f["geometry"]["coordinates"] for f in pts])
    x,z=rio.warp.transform("EPSG:4326","EPSG:32644",x,z)
    ax.scatter(x,z,s=4,c="#d45225",edgecolors="none")
    ax.set_aspect("equal")
    ax.set_title(f"{y}   Roads and places",fontsize=12)
    ax.text(.5,-.035,f"{len(pts):,} mapped places",transform=ax.transAxes,ha="center",fontsize=10)
    ax=axes[1,i]
    values=preview(out/f"population_{y}.tif")
    img=ax.imshow(values,cmap="viridis",norm=LogNorm(vmin=.1,vmax=500,clip=True))
    ax.set_title(f"{y}   Population "+("projection" if y==2025 else "estimate"),fontsize=12)
for i,(name,title,cmap,units) in enumerate([
    ("elevation","Surface elevation","terrain","Metres"),("built_surface_2025","2025   Built surface projection","magma","m² per 100 m cell")]):
    ax=axes[i,3]
    v=preview(out/(name+".tif"))
    layer=ax.imshow(v,cmap=cmap)
    ax.set_title(title,fontsize=12)
    fig.colorbar(layer,ax=ax,fraction=.05,pad=.01,shrink=.65,label=units)
fig.subplots_adjust(left=.035,right=.95,top=.86,bottom=.14,hspace=.23,wspace=.15)
bar=fig.add_axes([.14,.09,.48,.012])
fig.colorbar(img,cax=bar,orientation="horizontal",label="People per 100 m cell (log scale)")
fig.text(.045,.016,"© OpenStreetMap contributors via Geofabrik   /   European Commission JRC GHSL R2023A   /   Copernicus DEM GLO-30",fontsize=9)
fig.savefig(out/"overview.png",dpi=130)
plt.close(fig)
