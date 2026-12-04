"""Accuracy benchmark: which model learns the real plant's Cd removal fastest?

Truth  = REAL_PLANT: hidden constants differ from the literature, plus 3 % noise.
Train  = n random experiments. Test = 1000 fresh noiseless points.
Tests  = (a) in-domain; (b) extrapolation: train at T<=80 °C & solids<=4 %,
         test at T>80 °C & solids>4 %, i.e. conditions never tried.
Metrics in percentage points of Cd removal. 30 seeds.
"""
import json, sys, time, warnings
from multiprocessing import Pool
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ocpcd.simulator import REAL_PLANT, cd_removal
from ocpcd.models import R_MODELS, R_BOUNDS, logit_interval

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)
SEEDS = range(30)
NS = [6, 10, 15, 20, 30, 40]


def sample(rng, n, box):
    return box[:, 0] + rng.random((n, len(box))) * (box[:, 1] - box[:, 0])


def truth(X, rng=None, noise=0.0):
    r = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], REAL_PLANT)
    if noise:
        r = r * (1 + noise * rng.standard_normal(len(r)))
    return np.clip(r, 1e-3, 1 - 1e-3)


def metrics(y, yhat, lo=None, hi=None):
    y, yhat = 100 * y, 100 * yhat
    err = yhat - y
    out = dict(mae=float(np.mean(np.abs(err))), rmse=float(np.sqrt(np.mean(err ** 2))),
               r2=float(1 - np.sum(err ** 2) / np.sum((y - y.mean()) ** 2)))
    if lo is not None and np.any(hi > lo):
        out["cov90"] = float(np.mean((100 * lo <= y) & (y <= 100 * hi)))
    return out


box_in = R_BOUNDS.copy()
box_tr = R_BOUNDS.copy(); box_tr[0, 1] = 80; box_tr[1, 1] = 4.0
box_te = R_BOUNDS.copy(); box_te[0, 0] = 80; box_te[1, 0] = 4.0


def one_seed(seed):
    warnings.filterwarnings("ignore")
    rows = []
    if True:
        rng = np.random.default_rng(seed)
        X_in = sample(rng, 1000, box_in); y_in = truth(X_in)
        X_ex = sample(rng, 1000, box_te); y_ex = truth(X_ex)
        for n in NS:
            for test, (Xtr_box, Xte, yte) in {"in_domain": (box_in, X_in, y_in),
                                              "extrapolation": (box_tr, X_ex, y_ex)}.items():
                Xtr = sample(rng, n, Xtr_box)
                ytr = truth(Xtr, rng, REAL_PLANT.noise)
                for name, make in R_MODELS.items():
                    m = make().fit(Xtr, ytr)
                    lo, hi = logit_interval(m, Xte)
                    rows.append(dict(seed=seed, n=n, test=test, model=name,
                                     **metrics(yte, m.predict(Xte), lo, hi)))
    print(f"seed {seed} done", flush=True)
    return rows


def main():
    t0 = time.time()
    with Pool(4) as pool:
        rows = [r for rs in pool.map(one_seed, SEEDS) for r in rs]
    print(f"total {time.time() - t0:.0f}s")
    (OUT / "accuracy_raw.json").write_text(json.dumps(rows))

    import pandas as pd
    df = pd.DataFrame(rows)
    agg = df.groupby(["test", "n", "model"]).agg(
        mae=("mae", "mean"), mae_sd=("mae", "std"), rmse=("rmse", "mean"),
        r2=("r2", "median"), cov90=("cov90", "mean")).reset_index()
    agg.to_csv(OUT / "accuracy_summary.csv", index=False)
    print(agg.to_string(index=False, float_format=lambda v: f"{v:.3f}"))


if __name__ == "__main__":
    main()
