"""Fit on training points only and classify in batches."""
from common import *

from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from xgboost import XGBClassifier


def models():
    return {
        "RF":RandomForestClassifier(n_estimators=100,random_state=42,n_jobs=1),
        "SVM":make_pipeline(StandardScaler(),SVC()),
        "XGBoost":XGBClassifier(n_estimators=80,max_depth=4,random_state=42,n_jobs=1),
        "Tree":DecisionTreeClassifier(random_state=42),
        "KNN":make_pipeline(StandardScaler(),KNeighborsClassifier(n_neighbors=5))
    }


def classify(model,year,name):
    with rio.open(folder(2)/f"{year}.tif") as src, rio.open(folder(3)/f"{year}.tif") as idx:
        if grid(src.profile)!=grid(idx.profile):
            raise ValueError("Index grid mismatch")
        result = np.full((src.height,src.width),255,dtype="uint8")
        for row in range(0,src.height,64):
            window = rio.windows.Window(0,row,src.width,min(64,src.height-row))
            x = np.concatenate([s.read(window=window,masked=True).filled(np.nan)
                                for s in (src,idx)]).transpose(1,2,0)
            good = np.isfinite(x).all(axis=2)
            if good.any():
                result[row:row+64][good] = model.predict(x[good])
        write(folder(5)/f"{year}_{name}.tif",result[None],src.profile,["class_id"],True)
