"""Render a comparable nine-panel overview and one sheet per index."""
import csv,json,os,sys
from pathlib import Path
sys.path.insert(0,".packages")
os.environ["MPLBACKEND"]="Agg"
os.environ["MPLCONFIGDIR"]=str(Path(".cache").resolve())
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap,Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
import numpy as np
import rasterio as rio
from preprocess_soi import digest

out=Path("outputs/soi/03")
audit=json.loads((out/"verified.json").read_text())
with (out/"statistics.csv").open() as f:
    stats={(r["index"],int(r["year"])):r for r in csv.DictReader(f)}
with rio.open(out.parent/"02/common_valid.tif") as src:
    shared=src.read(1)==1
specs=[
    ("NDVI","Vegetation",-.1,.9,["#76422e","#c69157","#ecd596","#e6edbe","#93bb68","#398455","#064e3b"]),
    ("NDBI","Built-up signal",-.5,.2,["#194367","#468ca6","#9bc7ce","#ebebdd","#efc291","#ce7042","#832c28"]),
    ("NDWI","Water signal",-.85,.2,["#905839","#c39864","#e9d8ae","#f6f5de","#93cecf","#2a8eae","#103465"])]
ink="#193746"
bg="#faf9f4"
years=[2015,2020,2025]
images={}
for name,*_ in specs:
    for year in years:
        path=out/f"{name.lower()}_{year}.tif"
        if digest(path)!=audit["sha256"][path.name]:
            raise ValueError("Input changed. Run the Phase 3 audit.")
        with rio.open(path) as src:
            data=src.read(1)
        # Average only common valid pixels in each preview block.
        total=np.pad(np.where(shared,data,0),((0,1),(0,1))).reshape(998,4,585,4).sum((1,3))
        n=np.pad(shared,((0,1),(0,1))).reshape(998,4,585,4).sum((1,3))
        images[name,year]=np.divide(total,n,out=np.full_like(total,np.nan),where=n>0)


def sheet(rows,filename):
    height=2.7+4.4*len(rows)
    fig=plt.figure(figsize=(12,height),facecolor=bg)
    def label(x,y,s,size,weight="normal",ha="left",color=ink):
        fig.text(x,1-y/height,s,fontsize=size,weight=weight,ha=ha,va="center",color=color)
    label(.04,.30,"DEHRADUN DISTRICT     /     PHASE 03",10,"bold",color="#276e68")
    label(.96,.30,"LANDSAT 8     •     30 m     •     UTM 44N",9,"bold","right")
    label(.04,.75,"Spectral indices across three study years" if len(rows)>1 else rows[0][0]+"   /   "+rows[0][1],21,"bold")
    label(.04,1.20,f"October–November composites   /   {shared.sum():,} comparable pixels   /   The same colour scale applies across each row.",10)
    xs=[.355,.595,.835]
    for x,y in zip(xs,years):
        label(x,1.69,str(y),15,"bold","center")
    for i,(name,topic,lo,hi,palette) in enumerate(rows):
        top=1.95+4.4*i
        cmap=LinearSegmentedColormap.from_list(name,palette)
        norm=Normalize(lo,hi,clip=True)
        fig.add_artist(Line2D([.04,.96],[1-(top-.03)/height]*2,color="#b8c8c6",lw=.8))
        label(.04,top+.62,name,19,"bold")
        label(.04,top+.99,topic,12)
        a,b={"NDVI":("NIR","Red"),"NDBI":("SWIR1","NIR"),"NDWI":("Green","NIR")}[name]
        label(.04,top+1.54,f"({a} − {b})",10)
        label(.04,top+1.79,f"÷ ({a} + {b})",10)
        bar=fig.add_axes([.046,1-(top+2.48)/height,.165,.14/height])
        ticks=[lo,.4,hi] if name=="NDVI" else [lo,0,hi]
        fig.colorbar(ScalarMappable(norm=norm,cmap=cmap),cax=bar,orientation="horizontal",ticks=ticks,format="%g",extend="both")
        bar.tick_params(labelsize=9,length=2)
        label(.04,top+3.2,"Higher values can",9)
        label(.04,top+3.43,{"NDVI":"indicate greener cover.","NDBI":"also indicate bare soil.","NDWI":"also occur in shadows."}[name],9)
        for x,y in zip(xs,years):
            ax=fig.add_axes([x-.105,1-(top+3.88)/height,.21,3.76/height])
            ax.imshow(images[name,y],norm=norm,cmap=cmap,interpolation="nearest")
            ax.axis("off")
            med=float(stats[name,y]["common_median"])
            label(x,top+4.09,f"Median   {med:.3f}".replace("-","−"),10,"bold","center")
    label(.04,height-.47,"Display limits affect colours only. Medians use full-resolution data. These indices alone cannot identify land-cover classes.",9)
    label(.04,height-.22,"USGS Landsat Collection 2 Level-2    /    Fixed study boundary from the Survey of India mirror",8,color="#4f676f")
    fig.savefig(out/filename,dpi=150)
    plt.close(fig)


sheet(specs,"overview.png")
for item in specs:
    sheet([item],item[0].lower()+".png")
