"""Audit all classified pixels and replay model predictions on training, validation and random locations."""
import os
import sys
import json
sys.path.insert(0, ".packages")
os.environ["LULC_MODE"] = "soi"
import joblib
from sklearn.metrics import f1_score
from common import np, pd, rio, folder, features, years, grid
from models_soi import samples, names, verified_input, digest


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    out = folder(5)
    settings = json.loads((out/"settings.json").read_text())
    check(settings["predictors"] == features, "Feature order")
    for path, sha in settings["inputs"].items():
        phase, file = path.split("/")
        check(digest(verified_input(int(phase), file)) == sha, path)
    scores = pd.read_csv(out/"validation.csv").set_index(["year","model"])
    check(scores.index.is_unique and len(scores) == 15, "Expected 15 scores")
    with rio.open(verified_input(2, "common_valid.tif")) as src:
        mask = src.read(1) == 1
        profile = src.profile
    check(mask.sum() == 3447903, "Unexpected study area")
    rng = np.random.default_rng(505)
    counts = []
    files = ["settings.json", "validation.csv"]
    for year in years:
        train, val = samples(year, "train"), samples(year, "validation")
        check(set(train.block).isdisjoint(val.block), "Shared blocks")
        rows, cols = np.unravel_index(rng.choice(np.flatnonzero(mask), 4096, replace=False), mask.shape)
        r = np.r_[train.row, val.row, rows]
        c = np.r_[train.col, val.col, cols]
        columns = []
        for phase in (2,3):
            with rio.open(verified_input(phase, f"{year}.tif")) as src:
                check(grid(src.profile) == grid(profile), "Feature grid")
                for i in src.indexes:
                    columns.append(src.read(i)[r,c])
        x = np.column_stack(columns)
        check(np.array_equal(x[:len(train)+len(val)], pd.concat([train,val])[features].to_numpy("float32")),
              "Sample features differ from rasters")
        for name in names:
            stem = f"{year}_{name}"
            model = joblib.load(out/f"{stem}.joblib")
            check(model.n_features_in_ == 9 and np.array_equal(model.classes_, np.arange(5)), stem)
            if name in ("KNN","SVM"):
                scaler = model.steps[0][1]
                check(scaler.n_samples_seen_ == len(train) and
                      np.allclose(scaler.mean_, x[:len(train)].mean(axis=0,dtype=float)), stem+" scaler")
            expected = model.predict(x)
            pred = expected[len(train):len(train)+len(val)]
            score = scores.loc[(year,name)]
            check(score.training == len(train) and score.validation == len(val) and
                  abs(score.validation_macro_f1 - f1_score(val.class_id, pred, average="macro")) < 1e-12, stem+" score")
            with rio.open(out/f"{stem}.tif") as src:
                check(grid(src.profile) == grid(profile) and src.nodata == 255 and src.count == 1
                      and src.dtypes == ("uint8",), stem+" grid")
                check(src.tags()["year"] == str(year) and src.tags()["model"] == name, stem+" metadata")
                data = src.read(1)
            check(np.array_equal(data != 255, mask) and set(np.unique(data[mask])) == set(range(5)), stem+" coverage")
            check(np.array_equal(data[r,c], expected), stem+" replay")
            for k, n in enumerate(np.bincount(data[mask])):
                counts.append(dict(year=year,model=name,class_id=k,label=settings["classes"][k],
                                   pixels=n,km2=round(n*.0009,4),percent=round(100*n/mask.sum(),4)))
            files.extend([stem+".joblib",stem+".tif"])
            print(stem, "passed", flush=True)
    pd.DataFrame(counts).to_csv(out/"class_counts.csv", index=False)
    files.append("class_counts.csv")
    report = dict(models=15, maps=15, valid_pixels_per_map=int(mask.sum()), classes=settings["classes"],
                  replay_per_map="All training and validation rows plus 4096 random valid pixels",
                  checks="Input hashes, feature values, scaling, validation macro F1, grid, mask, codes and prediction replay",
                  test_labels_used=False, sha256={f:digest(out/f) for f in files})
    (out/"verified.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
