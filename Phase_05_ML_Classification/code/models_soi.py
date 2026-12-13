"""Annual SOI classification. Only training and validation CSVs enter this phase."""
import json
import platform
import joblib
import sklearn
import xgboost
from sklearn.metrics import f1_score
from sklearn.utils.class_weight import compute_sample_weight
from sklearn.svm import LinearSVC
from classify import models
from common import np, pd, rio, folder, features, grid, years, mode
from samples_soi import verified_input
from preprocess_soi import digest

palette = ["#bd492e", "#307956", "#e8bd40", "#346cb3", "#b7a58c"]
names = ("RF", "SVM", "XGBoost", "Tree", "KNN")


def candidates():
    pool = models()
    pool["RF"].set_params(n_jobs=1, min_samples_leaf=2)
    pool["SVM"].steps[-1] = ("linear", LinearSVC(random_state=42, dual=False, max_iter=10000))
    pool["Tree"].set_params(min_samples_leaf=5)
    pool["KNN"].set_params(kneighborsclassifier__algorithm="kd_tree",
                           kneighborsclassifier__n_jobs=1)
    return pool


def samples(year, split):
    frame = pd.read_csv(verified_input(4, f"{year}_{split}.csv"))
    if not ((frame.year == year) & (frame.split == split)).all() or set(frame.class_id) != set(range(5)):
        raise ValueError("Wrong year, split or classes")
    return frame


def predictors(year, mask, profile):
    data = np.empty((mask.sum(), len(features)), dtype=np.float32)
    i = 0
    for phase, bands in [(2, features[:6]), (3, features[6:])]:
        with rio.open(verified_input(phase, f"{year}.tif")) as src:
            if grid(src.profile) != grid(profile) or list(src.descriptions) != bands:
                raise ValueError("Wrong feature grid or order")
            for band in src.indexes:
                data[:, i] = src.read(band, masked=True)[mask].filled(np.nan)
                i += 1
    if not np.isfinite(data).all() or np.abs(data).max() > 1:
        raise ValueError("Invalid features in common footprint")
    return data


def main(completed=()):
    if mode != "soi":
        raise ValueError("Use python run.py soi 5")
    out = folder(5)
    spec = json.loads(verified_input(4, "features.json").read_text())
    if spec["predictors"] != features or spec["target"] != "class_id":
        raise ValueError("Phase 4 schema changed")
    with rio.open(verified_input(2, "common_valid.tif")) as src:
        mask = src.read(1) == 1
        profile = dict(src.profile, count=1, dtype="uint8", nodata=255, compress="deflate")
    settings = dict(predictors=features, classes=spec["classes"], python=platform.python_version(),
                    sklearn=sklearn.__version__, xgboost=xgboost.__version__, numpy=np.__version__,
                    joblib=joblib.__version__, models={}, inputs={})
    scores = []
    for year in years:
        train, val = samples(year, "train"), samples(year, "validation")
        if set(train.block) & set(val.block):
            raise ValueError("Shared blocks")
        x = train[features].to_numpy("float32")
        y = train.class_id.to_numpy()
        weights = compute_sample_weight("balanced", y)
        data = None
        for name, model in candidates().items():
            stem = f"{year}_{name}"
            print("Fitting", stem, flush=True)
            if name == "KNN":
                model.fit(x, y)
            elif name == "SVM":
                model.fit(x, y, linear__sample_weight=weights)
            else:
                model.fit(x, y, sample_weight=weights)
            joblib.dump(model, out/f"{stem}.joblib", compress=3)
            settings["models"][stem] = dict(params=model.get_params(), balanced=name != "KNN")
            pred = model.predict(val[features].to_numpy("float32"))
            score = f1_score(val.class_id, pred, average="macro")
            scores.append(dict(year=year, model=name, training=len(train), validation=len(val),
                               validation_macro_f1=score))
            if stem in completed:
                with rio.open(out/f"{stem}.tif") as src:
                    saved = src.read(1)
                    if (grid(src.profile) != grid(profile) or not np.array_equal(saved != 255, mask)
                            or not np.array_equal(saved[val.row, val.col], pred)):
                        raise ValueError(f"Cannot reuse {stem}")
                print("Checked", stem, flush=True)
                continue
            if data is None:
                data = predictors(year, mask, profile)
            result = np.full(mask.shape, 255, dtype="uint8")
            predictions = np.empty(len(data), dtype="uint8")
            for i in range(0, len(data), 150000):
                predictions[i:i+150000] = model.predict(data[i:i+150000])
            result[mask] = predictions
            with rio.open(out/f"{stem}.tif", "w", **profile) as dst:
                dst.write(result, 1)
                dst.write_colormap(1, {k: tuple(bytes.fromhex(c[1:])) for k,c in enumerate(palette)})
                dst.set_band_description(1, "class_id")
                dst.update_tags(year=year, model=name, classes=json.dumps(spec["classes"]))
            print(stem, "validation macro F1", round(score, 4), flush=True)
        del data
    for phase, files in [(2, ["common_valid.tif"] + [f"{y}.tif" for y in years]),
                         (3, [f"{y}.tif" for y in years]),
                         (4, ["features.json"] + [f"{y}_{s}.csv" for y in years for s in ("train","validation")])]:
        for file in files:
            settings["inputs"][f"{phase:02}/{file}"] = digest(verified_input(phase, file))
    pd.DataFrame(scores).to_csv(out/"validation.csv", index=False)
    (out/"settings.json").write_text(json.dumps(settings, indent=2, default=str))


if __name__ == "__main__":
    main()
