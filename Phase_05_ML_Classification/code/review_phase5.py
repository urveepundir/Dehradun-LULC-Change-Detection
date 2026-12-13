"""Draw all fifteen audited classifications on a common extent."""
from pathlib import Path
import os
import sys
import json
sys.path.insert(0, ".packages")
os.environ["MPLCONFIGDIR"] = str(Path(".cache").resolve())
os.environ["MPLBACKEND"] = "Agg"
os.environ["LULC_MODE"] = "soi"
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
from models_soi import names, palette, digest
from common import folder, years, pd, rio, np

out = folder(5)
report = json.loads((out/"verified.json").read_text())
for file, sha in report["sha256"].items():
    if digest(out/file) != sha:
        raise ValueError(f"Recheck {file} before plotting")
scores = pd.read_csv(out/"validation.csv").pivot(index="year",columns="model",values="validation_macro_f1")
ink, accent, paper = "#173741", "#006859", "#f7f6f1"
fig = plt.figure(figsize=(13,15),facecolor=paper)


def note(x, y, text, size=11, bold=False, color=ink, ha="left"):
    fig.text(x,y,text,fontsize=size,fontweight="bold" if bold else "normal",
             color=color,ha=ha,va="center")


note(.044,.969,"DEHRADUN    /    LAND COVER                                      PHASE 05     •     LANDSAT    /    30 M",11,True,accent)
note(.043,.935,"Five classifiers across three study years",25,True)
note(.044,.904,"Scores show validation macro F1 against annual reference maps. The highest score in each year is in bold.",12)
fig.legend(handles=[Patch(color=c,label=l) for c,l in zip(palette,report["classes"])],
           loc="center",bbox_to_anchor=(.5,.869),ncol=5,frameon=False,fontsize=12,labelcolor=ink)
for j, label in enumerate(["Random Forest","Linear SVM","XGBoost","Decision Tree","5-NN"]):
    note(.161+.182*j,.831,label,12,True,ha="center")
for i, year in enumerate(years):
    top = .812-i*.248
    fig.text(.04,top-.102,str(year),rotation=90,fontsize=17,color=ink,weight="bold",ha="center",va="center")
    for j, name in enumerate(names):
        center = .161+.182*j
        ax = fig.add_axes([center-.083,top-.211,.166,.211])
        with rio.open(out/f"{year}_{name}.tif") as src:
            image = src.read(1,masked=True)
        ax.imshow(image,cmap=ListedColormap(palette),vmin=0,vmax=4,interpolation="nearest")
        ax.set_axis_off()
        score = scores.loc[year,name]
        best = score == scores.loc[year].max()
        note(center,top-.222,f"{score:.3f}",13,best,accent if best else ink,"center")
note(.044,.051,"Same footprint in each panel    /    North up    /    3,447,903 pixels per map    /    EPSG 32644",11,True)
note(.044,.028,"Reference labels differ by year. In 2015, sparse vegetation accounts for 364 of 370 open-land samples.",11)
fig.savefig(out/"overview.png",dpi=160)
plt.close(fig)
