"""Create an overview of the Phase 4 sampling design and label counts."""
from pathlib import Path
import sys,os,json
sys.path.insert(0,".packages")
os.environ["MPLCONFIGDIR"]=str(Path(".cache").resolve())
os.environ["MPLBACKEND"]="Agg"
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.colors import ListedColormap
import numpy as np
import pandas as pd
import rasterio as rio
from preprocess_soi import digest

out=Path("outputs/soi/04")
report=json.loads((out/"verified.json").read_text())
for name,value in report["sha256"].items():
    if digest(out/name)!=value:
        raise ValueError("Rerun verification before drawing maps")
ink="#153b44"
bg="#faf9f4"
colors=["#196e71","#e49a26","#764ea0"]
classes=["#bd492e","#307956","#e8bd40","#346cb3","#b7a58c"]
labels=["Built-up","Vegetation","Agriculture","Water","Bare / sparse"]
names=["train","validation","test"]
years=[2015,2020,2025]
fig=plt.figure(figsize=(13,10),facecolor=bg)
def note(x,y,t,size=10,bold=False,align="left",color=ink):
    fig.text(x,y,t,fontsize=size,fontweight="bold" if bold else "normal",color=color,ha=align,va="center")

note(.04,.965,"DEHRADUN    /    PHASE 04                                              LANDSAT 8     •     30 m     •     UTM 44N",10,True)
note(.04,.918,"Where the training and test samples come from",21,True)
note(.04,.874,"Each geographic block keeps its role across all three years. Grey strips separate the block interiors.",11)
with rio.open(out/"spatial_split.tif") as src:
    blocks=src.read(1,masked=True)
ax=fig.add_axes([.025,.455,.225,.37])
ax.imshow(blocks,cmap=ListedColormap(colors+["#e4e0d9"]),vmin=0,vmax=3,interpolation="nearest")
ax.axis("off")
note(.1375,.841,"2.4 km blocks",13,True,"center")
fig.legend(handles=[Patch(color=c,label=k.title()) for c,k in zip(colors,names)],loc="center",
           bbox_to_anchor=(.1375,.428),frameon=False,ncol=3,fontsize=8,handlelength=1,columnspacing=.9)
for i,y in enumerate(years):
    df=pd.read_csv(out/f"{y}.csv")
    left=.27+i*.238
    ax=fig.add_axes([left,.455,.215,.37])
    ax.imshow(np.ma.masked_where(blocks.mask,np.ones(blocks.shape)),cmap=ListedColormap(["#e1e6e1"]),interpolation="nearest")
    ax.scatter(df.col,df.row,s=1.4,c=np.array(colors)[df.split.map(dict(zip(names,range(3))))],linewidths=0)
    ax.axis("off")
    note(left+.1075,.841,f"{y}   /   {len(df):,} points",13,True,"center")
    note(left+.1075,.428,"GLC_FCS30D" if i==0 else "Esri Sentinel-2",10,False,"center")
note(.04,.373,"Samples by map class",15,True)
for i,y in enumerate(years):
    x=.27+.238*i
    for j,s in enumerate(names):
        note(x+.036+j*.071,.331,s.title(),9,True,"center",colors[j])
    counts=pd.read_csv(out/f"{y}_counts.csv",index_col=0)
    for k in range(6):
        pos=.298-k*.034
        if i==0:
            note(.046,pos,labels[k] if k<5 else "Total",11,k==5)
        for j,s in enumerate(names):
            n=counts.loc[s,str(k)] if k<5 else counts.loc[s].sum()
            note(x+.036+j*.071,pos,f"{n:,}",10,k==5,"center")
note(.04,.078,"2015 includes sparse vegetation under 15% cover in the open-land class. Water and open land have fewer samples that year.",10)
note(.04,.043,"Reference labels are map estimates. A held-out score measures agreement with those maps. Source definitions differ between 2015 and later years.",9)
fig.savefig(out/"splits.png",dpi=145)
plt.close(fig)

fig,axes=plt.subplots(1,3,figsize=(11,7),facecolor=bg)
for ax,y in zip(axes,years):
    with rio.open(out/f"labels_{y}.tif") as src:
        a=src.read(1,masked=True)
    ax.imshow(a,cmap=ListedColormap(classes),vmin=0,vmax=4,interpolation="nearest")
    ax.axis("off")
    ax.set_title(f"{y}   /   "+("GLC_FCS30D" if y==2015 else "Esri Sentinel-2"),fontsize=12)
fig.suptitle("Reference labels on the common district grid",fontsize=18,color=ink)
fig.legend(handles=[Patch(color=c,label=k) for k,c in zip(labels,classes)],loc="lower center",
           bbox_to_anchor=(.5,.045),frameon=False,ncol=5)
fig.text(.5,.018,"Use for sampling only. Differences between products can resemble land-cover change.",ha="center")
fig.tight_layout(rect=(0,.1,1,.96))
fig.savefig(out/"reference.png",dpi=145)
plt.close(fig)
