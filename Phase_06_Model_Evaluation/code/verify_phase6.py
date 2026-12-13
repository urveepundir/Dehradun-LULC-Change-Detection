"""Reconstruct scores from raster pixels and estimate sensitivity to sampled blocks."""
import os
import sys
import json
sys.path.insert(0, ".packages")
os.environ["LULC_MODE"] = "soi"
from common import folder, years, pd, np, rio
from models_soi import names, digest, verified_input, samples
from evaluate_soi import freeze


def check(ok, context):
    if not ok:
        raise ValueError(context)


def block_intervals(points, year):
    # Resample entire populated test blocks, keeping paired predictions together.
    blocks, index = np.unique(points.block,return_inverse=True)
    n = len(blocks)
    rng = np.random.default_rng(6000 + year)
    weights = rng.multinomial(n,np.full(n,1/n),size=2000)
    rows = []
    for name in names:
        cm = np.zeros((n,5,5),dtype=int)
        np.add.at(cm,(index,points.class_id.to_numpy(),points[name].to_numpy()),1)
        draws = (weights @ cm.reshape(n,25)).reshape(-1,5,5)
        tp = draws.diagonal(axis1=1,axis2=2)
        acc = tp.sum(1)/draws.sum((1,2))
        denom = draws.sum(1)+draws.sum(2)
        f1 = np.divide(2*tp,denom,out=np.zeros_like(tp,dtype=float),where=denom>0).mean(1)
        rows.append(dict(year=year,model=name,blocks=n,draws=len(draws),
                         accuracy_low=np.quantile(acc,.025),accuracy_high=np.quantile(acc,.975),
                         f1_low=np.quantile(f1,.025),f1_high=np.quantile(f1,.975)))
    return rows


def main():
    out = folder(6)
    validation, selected, labels = freeze()
    all_scores = pd.read_csv(out/"comparison.csv")
    check(len(all_scores)==15, "Expected 15 comparisons")
    blocks = {s:set() for s in ("train","validation","test")}
    intervals = []
    total = 0
    files = ["selection.json","comparison.csv","intervals.csv"]
    for year in years:
        test = samples(year,"test")
        total += len(test)
        for split in blocks:
            blocks[split].update(samples(year,split).block)
        points = pd.read_csv(out/f"{year}_predictions.csv")
        pd.testing.assert_frame_equal(points[test.columns.intersection(points.columns)],test[test.columns.intersection(points.columns)])
        check(list(points)==["sample_id","row","col","block","class_id",*names], "Prediction schema")
        annual = pd.read_csv(out/f"{year}_comparison.csv")
        pd.testing.assert_frame_equal(annual,all_scores[all_scores.year==year].reset_index(drop=True))
        chosen = selected[str(year)]
        check(annual.loc[annual.selected,"model"].tolist()==[chosen], "Selection")
        check(digest(out/f"{year}.tif")==digest(verified_input(5,f"{year}_{chosen}.tif")), "Wrong copied map")
        files.extend([f"{year}.tif",f"{year}_predictions.csv",f"{year}_comparison.csv"])
        for name in names:
            stem = f"{year}_{name}"
            with rio.open(verified_input(5,stem+".tif")) as src:
                pred = src.read(1)[test.row,test.col]
            check(np.array_equal(pred,points[name]),stem+" predictions")
            cm = np.zeros((5,5),dtype=int)
            np.add.at(cm,(test.class_id.to_numpy(),pred),1)
            saved = pd.read_csv(out/f"{stem}_matrix.csv",index_col=0)
            check(list(saved.index)==labels and list(saved)==labels and np.array_equal(saved,cm),stem+" matrix")
            support, predicted, tp = cm.sum(1),cm.sum(0),cm.diagonal()
            p = tp/np.maximum(1,predicted)
            r = tp/support
            f = 2*tp/(support+predicted)
            classes = pd.read_csv(out/f"{stem}_classes.csv")
            check(list(classes.label)==labels and list(classes.class_id)==list(range(5)),stem+" class order")
            check(np.allclose(classes[["support","predicted","precision","recall","f1"]],
                              np.column_stack([support,predicted,p,r,f]),atol=1e-12,rtol=0),stem+" classes")
            n = cm.sum()
            acc = tp.sum()/n
            chance = support @ predicted / n**2
            expected = [validation.loc[year,name],n,tp.sum(),acc,p.mean(),r.mean(),f.mean(),(acc-chance)/(1-chance)]
            actual = annual.set_index("model").loc[name,"validation_macro_f1":].to_numpy(float)
            check(np.allclose(actual,expected,atol=1e-12,rtol=0),stem+" metrics")
            files.extend([stem+"_matrix.csv",stem+"_classes.csv"])
        intervals.extend(block_intervals(points,year))
        print(year,chosen,len(test),"passed",flush=True)
    check(all(blocks[a].isdisjoint(blocks[b]) for a in blocks for b in blocks if a!=b),"Spatial overlap")
    check(total==2881, "Test count")
    pd.DataFrame(intervals).to_csv(out/"intervals.csv",index=False)
    report = dict(test_rows=total,predictions=total*len(names),shared_blocks=0,matrices=15,
                  class_reports=15,selected=selected,selected_maps_identical=True,
                  checks="Reconstructed every score and confusion matrix from raster values and held-out reference labels",
                  sha256={f:digest(out/f) for f in files})
    (out/"verified.json").write_text(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
