"""Validation against REAL published data (no simulator in the loop except where stated).

V1  Mahloub 2026: physics law with 1 constant, calibrated on the optimised point,
    predicts the second published point (true out-of-sample test, n=1).
V2  Bounou 2013 (9 runs, 5 impurities): leave-one-out, paper's own model form vs ML.
V3  Anouar 2024 (6 runs): yield vs silica dose, leave-one-out.
V4  Arhouni 2026: calibration check of the twin (NOT a validation: same data used to set it).
"""
import json, sys, warnings
from pathlib import Path
import numpy as np
from scipy.optimize import least_squares
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern, WhiteKernel, ConstantKernel as C
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ocpcd.literature import BOUNOU_2013, ANOUAR_2024, ARHOUNI_2026
from ocpcd.simulator import cd_removal, simulate, Rock, Controls, DEFAULT

warnings.filterwarnings("ignore")
OUT = Path(__file__).resolve().parents[1] / "results"; OUT.mkdir(exist_ok=True)
rep = {}

# ---------------------------------------------------------------- V1
pred_opt = 100 * float(cd_removal(80, 1.14, 6, 53.31, DEFAULT))
preds = {s: 100 * float(cd_removal(80, s, 6, 53.31, DEFAULT)) for s in (5.7, 6.0, 7.0)}
rep["V1_mahloub"] = dict(calibrated_point=dict(published=64.92, model=round(pred_opt, 2)),
                         held_out_point=dict(published=94.67, solids_assumed=">6 wt% (5.7-7)",
                                             model={str(k): round(v, 2) for k, v in preds.items()},
                                             abs_error_pts_at_6wt=round(abs(preds[6.0] - 94.67), 2)))


# ---------------------------------------------------------------- helpers
def loo(fit_predict, X, y):
    e = []
    for i in range(len(y)):
        k = np.arange(len(y)) != i
        e.append(fit_predict(X[k], y[k], X[i:i + 1])[0] - y[i])
    e = np.array(e)
    return float(np.sqrt(np.mean(e ** 2))), float(np.mean(np.abs(e)))


def scale(X, ref):
    lo, hi = ref.min(0), ref.max(0)
    return (X - lo) / np.where(hi > lo, hi - lo, 1)


def m_mean(Xt, yt, Xq):
    return np.full(len(Xq), yt.mean())


def m_lin(Xt, yt, Xq):
    return LinearRegression().fit(Xt, yt).predict(Xq)


def m_interact(Xt, yt, Xq):        # the papers' model: main effects + all interactions
    pf = PolynomialFeatures(len(Xt[0]), interaction_only=True, include_bias=False)
    return LinearRegression().fit(pf.fit_transform(Xt), yt).predict(pf.transform(Xq))


def m_gp(Xt, yt, Xq):
    ref = np.vstack([Xt, Xq])
    k = C(1.0, (1e-2, 1e2)) * Matern(np.ones(Xt.shape[1]), (0.1, 50), nu=2.5) + WhiteKernel(0.1, (1e-4, 10))
    g = GaussianProcessRegressor(k, normalize_y=True, n_restarts_optimizer=5, random_state=0)
    return g.fit(scale(Xt, ref), yt).predict(scale(Xq, ref))


# ---------------------------------------------------------------- V2
X = BOUNOU_2013[["dose", "T", "time"]].to_numpy(float)
v2 = {}
for resp in ["Cd", "SO4", "F", "Cr", "OM"]:
    y = BOUNOU_2013[resp].to_numpy(float)
    row = {}
    for name, f in [("mean (no model)", m_mean), ("linear", m_lin),
                    ("paper model: full interactions", m_interact), ("GP (ML)", m_gp)]:
        rmse, mae = loo(f, X, y)
        row[name] = dict(rmse=round(rmse, 2), nrmse=round(rmse / y.std(), 2))
    v2[resp] = row
rep["V2_bounou_LOO"] = v2

# ---------------------------------------------------------------- V3
Xa = ANOUAR_2024[["silica_kg"]].to_numpy(float)
ya = ANOUAR_2024["chem_yield"].to_numpy(float)


def m_quad(Xt, yt, Xq):
    pf = PolynomialFeatures(2)
    return LinearRegression().fit(pf.fit_transform(Xt), yt).predict(pf.transform(Xq))


def m_bump(Xt, yt, Xq):            # physics-shaped: baseline + Gaussian optimum + overdose penalty
    def f(th, x):
        y0, opt, amp = th
        return y0 + amp * np.exp(-((x - opt) / 0.67) ** 2) - 4.0 * np.maximum(0, x - opt - 0.7)
    th0 = np.array([88.5, 3.6, 4.3])
    sol = least_squares(lambda th: np.r_[f(th, Xt[:, 0]) - yt, 0.5 * (th - th0) / np.array([5, 2, 4])],
                        th0, bounds=([80, 1, 0], [95, 6, 10]))
    return f(sol.x, Xq[:, 0])


v3 = {}
for name, f in [("mean (no model)", m_mean), ("quadratic (RSM)", m_quad), ("GP (ML)", m_gp),
                ("physics-shaped (hybrid prior)", m_bump)]:
    rmse, mae = loo(f, Xa, ya)
    v3[name] = dict(rmse_pts=round(rmse, 2), mae_pts=round(mae, 2))
rep["V3_anouar_yield_LOO"] = v3

# ---------------------------------------------------------------- V4
r = Rock()
o0 = simulate(r, Controls(solids_dec=1e-6))
o1 = simulate(r, Controls(solids_dec=1e-6, flyash_kg=120))
rep["V4_arhouni_calibration"] = {
    "no additive": dict(pg_cd=(1.32, round(o0["cd_pg"], 2)), pg_ra=(879, round(o0["ra_pg"])), pg_u=(224, round(o0["u_pg"]))),
    "fly ash + silica": dict(pg_cd=(1.00, round(o1["cd_pg"], 2)), pg_ra=(617, round(o1["ra_pg"])), pg_u=(89, round(o1["u_pg"]))),
    "note": "(published, model). Calibration, not validation.",
}

(OUT / "real_validation.json").write_text(json.dumps(rep, indent=2))
print(json.dumps(rep, indent=2))
