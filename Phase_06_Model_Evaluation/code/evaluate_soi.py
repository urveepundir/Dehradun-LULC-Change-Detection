"""Lock choices from validation, then score spatially held-out annual map labels."""
import json
import shutil
import joblib
from sklearn.metrics import accuracy_score, confusion_matrix, cohen_kappa_score, precision_recall_fscore_support
from common import folder, years, mode, features, np, pd, rio
from models_soi import names, samples, verified_input, digest


def freeze():
    if mode != "soi":
        raise ValueError("Use python run.py soi 6")
    out = folder(6)
    audit = json.loads((folder(5)/"verified.json").read_text())
    if audit["test_labels_used"]:
        raise ValueError("Phase 5 used test labels")
    for name, sha in audit["sha256"].items():
        if digest(folder(5)/name) != sha:
            raise ValueError(f"Changed Phase 5 artifact {name}")
    config = json.loads((folder(5)/"settings.json").read_text())
    for path, sha in config["inputs"].items():
        phase, file = path.split("/")
        if phase == "04" and digest(verified_input(4, file)) != sha:
            raise ValueError(f"Changed input {path}")
    scores = pd.read_csv(verified_input(5,"validation.csv"), float_precision="round_trip")
    table = scores.pivot(index="year", columns="model", values="validation_macro_f1")
    if set(table.columns) != set(names) or list(table.index) != list(years) or not table.ge(0).all().all() or not table.le(1).all().all():
        raise ValueError("Incomplete validation scores")
    selected = {str(y): table.loc[y,list(names)].idxmax() for y in years}
    record = dict(rule="Highest annual validation macro F1", tie_order=list(names),
                  selected=selected, phase5_sha256=digest(folder(5)/"verified.json"),
                  phase4_sha256=digest(folder(4)/"verified.json"))
    lock = out/"selection.json"
    if lock.exists():
        if json.loads(lock.read_text()) != record:
            raise ValueError("Frozen experiment changed. Preserve this evaluation and use a separate output directory.")
    else:
        with lock.open("x") as stream:
            json.dump(record, stream, indent=2)
    print("Frozen selections", selected, flush=True)
    return table, selected, config["classes"]


def main():
    table, selected, labels = freeze()
    out = folder(6)
    ids = np.arange(len(labels))
    rows = []
    for year in years:
        test = samples(year, "test")
        x = test[features].to_numpy("float32")
        y = test.class_id.to_numpy()
        points = test[["sample_id","row","col","block","class_id"]].copy()
        for name in names:
            stem = f"{year}_{name}"
            model = joblib.load(verified_input(5, stem+".joblib"))
            pred = model.predict(x)
            path = verified_input(5, stem+".tif")
            with rio.open(path) as src:
                mapped = src.read(1)[test.row, test.col]
            if not np.array_equal(mapped,pred) or not np.isin(pred,ids).all():
                raise ValueError(f"Model and raster predictions disagree for {stem}")
            points[name] = pred
            matrix = confusion_matrix(y, pred, labels=ids)
            pd.DataFrame(matrix,index=labels,columns=labels).to_csv(out/f"{stem}_matrix.csv",index_label="reference")
            p,r,f,s = precision_recall_fscore_support(y,pred,labels=ids,average=None,zero_division=0)
            pd.DataFrame(dict(class_id=ids,label=labels,support=s,predicted=matrix.sum(axis=0),
                              precision=p,recall=r,f1=f)).to_csv(out/f"{stem}_classes.csv",index=False)
            chosen = selected[str(year)] == name
            if chosen:
                shutil.copyfile(path,out/f"{year}.tif")
            rows.append(dict(year=year,model=name,selected=chosen,validation_macro_f1=table.loc[year,name],
                             n=len(y),correct=int(matrix.trace()),accuracy=accuracy_score(y,pred),
                             macro_precision=p.mean(),macro_recall=r.mean(),macro_f1=f.mean(),
                             kappa=cohen_kappa_score(y,pred)))
        points.to_csv(out/f"{year}_predictions.csv",index=False)
        annual = pd.DataFrame(rows[-len(names):])
        annual.to_csv(out/f"{year}_comparison.csv",index=False)
        print(annual.to_string(index=False),flush=True)
    pd.DataFrame(rows).to_csv(out/"comparison.csv",index=False)


if __name__ == "__main__":
    main()
