"""Annual and combined visual reports for the verified SOI test results."""
import os
import sys
import json
from pathlib import Path
sys.path.insert(0,".packages")
os.environ["MPLCONFIGDIR"] = str(Path(".cache").resolve())
os.environ["MPLBACKEND"] = "Agg"
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import pandas as pd
import numpy as np
from preprocess_soi import digest

out = Path("outputs/soi/06")
audit = json.loads((out/"verified.json").read_text())
for path, sha in audit["sha256"].items():
    if digest(out/path) != sha:
        raise ValueError(f"Recheck {path} before plotting")
df = pd.read_csv(out/"comparison.csv").merge(pd.read_csv(out/"intervals.csv"),on=["year","model"])
models = dict(RF="Random Forest",SVM="Linear SVM",Tree="Decision Tree",XGBoost="XGBoost",KNN="KNN")
labels = ["Built-up","Vegetation","Agriculture","Water","Open"]
ink,accent,muted,paper = "#163943","#087268","#57707b","#faf9f4"
cmap = LinearSegmentedColormap.from_list("counts",["#eef2eb","#78c9b3","#064e4c"])

def panel(year, axes):
    data = df[df.year==year]
    s = data[data.selected].iloc[0]
    a,b,c = axes
    a.axis("off")
    def note(x,y,t,size=11,color=ink,bold=False):
        a.text(x,y,t,fontsize=size,color=color,fontweight="bold" if bold else "normal",transform=a.transAxes)
    note(0,.91,str(year),21,ink,True)
    note(0,.78,models[s.model],14,accent,True)
    note(0,.685,f"{s.correct:,} of {s.n:,} labels matched",10)
    for i,(title,col) in enumerate([("Accuracy","accuracy"),("Precision","macro_precision"),("Recall","macro_recall"),("F1","macro_f1"),("Kappa","kappa")]):
        note(0,.51-i*.108,title,11,muted)
        note(.65,.51-i*.108,f"{s[col]:.1%}" if i==0 else f"{s[col]:.3f}",11,ink,True)
    b.set_facecolor(paper)
    b.set_xlim(.47,.765)
    b.set_ylim(4.6,-.6)
    b.set_xticks([.5,.55,.6,.65,.7])
    b.set_yticks(range(5),[models[m] for m in data.model])
    b.tick_params(length=0,labelcolor=ink,pad=5)
    b.spines[:].set_visible(False)
    b.grid(axis="x",color="#dae1de")
    b.set_title("Test macro F1",color=ink,weight="bold",pad=13)
    for j,row in enumerate(data.itertuples()):
        color = accent if row.selected else muted
        b.plot([row.f1_low,row.f1_high],[j,j],color=color,lw=2.5)
        b.scatter(row.macro_f1,j,s=82 if row.selected else 44,color=color,zorder=3)
        b.text(.715,j,f"{row.macro_f1:.3f}",va="center",color=color,weight="bold" if row.selected else "normal")
        if row.selected:
            b.get_yticklabels()[j].set_color(accent)
            b.get_yticklabels()[j].set_weight("bold")
    cm = pd.read_csv(out/f"{year}_{s.model}_matrix.csv",index_col=0).to_numpy()
    frac = cm/cm.sum(1,keepdims=True)
    c.imshow(frac,cmap=cmap,vmin=0,vmax=1,aspect="auto")
    c.set_xticks(range(5),["Built","Veg.","Agri.","Water","Open"])
    c.set_yticks(range(5),labels)
    c.tick_params(length=0,labelcolor=ink,labelsize=10,pad=5)
    c.spines[:].set_visible(False)
    c.set_title("Reference rows  /  predicted columns",fontsize=11,weight="bold",color=ink,pad=13)
    for (i,j),value in np.ndenumerate(cm):
        c.text(j,i,str(value),ha="center",va="center",color="white" if frac[i,j]>.58 else ink,weight="bold" if i==j else "normal")

def draw(years,filename):
    h = 3.55*len(years)+2.35
    fig,axes = plt.subplots(len(years),3,figsize=(14,h),squeeze=False,facecolor=paper,
                            gridspec_kw={"width_ratios":[.75,1.26,1.16]})
    fig.subplots_adjust(left=.045,right=.96,top=1-1.58/h,bottom=1.19/h,hspace=.48,wspace=.53)
    fig.text(.045,1-.46/h,"Dehradun land cover   /   Held-out test results",fontsize=21,weight="bold",color=ink)
    fig.text(.045,1-.85/h,"Green marks the validation choice. Lines show 95% block bootstrap intervals. Matrix counts show the selected model, shaded by row share.",fontsize=11,color=ink)
    for year,axs in zip(years,axes):
        panel(year,axs)
    fig.text(.045,.47/h,"Precision, recall and F1 give equal weight to each class. Scores measure agreement with sampled map labels. Field accuracy remains unknown.",color=ink,fontsize=10.5)
    fig.savefig(out/filename,dpi=150)
    plt.close(fig)

for year in df.year.unique():
    draw([year],f"{year}.png")
draw(df.year.unique(),"overview.png")
