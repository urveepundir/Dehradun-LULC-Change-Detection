"""Phase 2 overview. Identical RGB stretch and observation legend across years."""
import os,sys,csv,json
from pathlib import Path
sys.path.insert(0,".packages")
os.environ["MPLCONFIGDIR"]=str(Path(".cache").resolve())
os.environ["MPLBACKEND"]="Agg"
import numpy as np
import rasterio as rio
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from datetime import date
from preprocess_soi import digest

out=Path("outputs/soi/02")
audit=json.loads((out/"verified.json").read_text())
for name,expected in audit["sha256"].items():
    if digest(out/name)!=expected:
        raise ValueError("Run verify_phase2.py before refreshing the review.")
ink="#183748"
bg="#f7f8f4"
colors=["#be3446","#e5a238","#348581"]
fig=plt.figure(figsize=(12,10),facecolor=bg)
def note(x,y,s,size,weight="normal",color=ink,ha="left"):
    fig.text(x,y,s,fontsize=size,fontweight=weight,color=color,ha=ha,va="center")

note(.046,.966,"DEHRADUN DISTRICT    /    PHASE 02                                      LANDSAT 8     •     30 m     •     UTM 44N",10,"bold")
note(.046,.913,"Surface reflectance and usable observations",22,"bold")
note(.046,.865,"October–November composites   /   Natural colour at left, usable dates per pixel at right",12)
rows=list(csv.DictReader((out/"coverage.csv").read_text().splitlines()))
for i,row in enumerate(rows):
    year=row["year"]
    left=.045+i*.316
    note(left,.802,year,21,"bold")
    with rio.open(out/f"{year}.tif") as src:
        dates=[date.fromisoformat(x).strftime("%d %b") for x in src.tags()["dates"].split(",")]
        values=src.read([3,2,1],out_shape=(3,1100,645),masked=True)
    note(left+.09,.8,"  +  ".join(dates),11)
    rgb=np.clip((values.filled(0).transpose(1,2,0)-.006)/.22,0,1)**.68
    rgb[values.mask[0]]=plt.matplotlib.colors.to_rgb(bg)
    with rio.open(out/f"{year}_quality.tif") as src:
        counts=src.read(1)
    ax=fig.add_axes([left,.457,.144,.308])
    ax.imshow(rgb,interpolation="antialiased")
    ax.axis("off")
    ax=fig.add_axes([left+.148,.457,.144,.308])
    # Aggregate by minimum to keep small single-date patches visible.
    padded=np.pad(counts,((0,(-counts.shape[0])%5),(0,(-counts.shape[1])%5)),constant_values=255)
    small=padded.reshape(padded.shape[0]//5,5,-1,5).min(axis=(1,3))
    ax.imshow(np.ma.masked_equal(small,255),vmin=0,vmax=2,cmap=ListedColormap(colors),interpolation="nearest")
    y,x=np.where(counts==0)
    ax.scatter(x/5,y/5,s=6,c=colors[0],edgecolors="none")
    ax.axis("off")
    note(left,.417,f"{float(row['usable_percent']):.4f}%",19,"bold","#166f69")
    note(left,.38,"Usable district pixels",10)
    for k,(label,field) in enumerate([("Both dates","both_dates"),("One date","one_date"),("Missing","missing")]):
        y=.329-k*.037
        note(left,y,label,11)
        note(left+.271,y,f"{int(row[field]):,}",11,"bold",ha="right")
    fig.add_artist(Line2D([left,left+.274],[.358,.358],color="#bfcecb",lw=.9))
fig.legend(handles=[Patch(color=colors[2],label="Two dates"),Patch(color=colors[1],label="One date"),
                    Patch(color=colors[0],label="Missing (enlarged)")],loc="center left",
           bbox_to_anchor=(.035,.192),ncol=3,frameon=False,fontsize=11)
note(.045,.13,f"Shared coverage   /   {audit['common_valid']:,} pixels valid in all three years   •   {audit['excluded']:,} excluded",14,"bold")
note(.045,.079,"Coverage previews show the lowest count per 5 × 5 block. Totals use the full-resolution rasters.",10)
note(.045,.045,"Source: USGS Landsat 8 Collection 2 Level-2 via Microsoft Planetary Computer. Fixed SOI study boundary.",9)
fig.savefig(out/"review.png",dpi=160)
plt.close(fig)
