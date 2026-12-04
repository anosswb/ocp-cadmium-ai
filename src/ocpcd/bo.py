"""Experiment-design strategies for finding the cheapest compliant operating point.

Problem (per tonne P2O5):   minimise  cost(x)
                            s.t.      Cd in product acid <= target  (mg/kg P2O5)
x = (T_dec, solids, sulfate, P2O5_dec, silica, fly ash). Rock and sludge route are fixed.
Each "experiment" measures removal R and yield y on the plant (noisy).

Strategies:
  random   - uniform random experiments
  rsm      - classic DoE: space-filling design, then quadratic response surface,
             then sequential refits (what the 1996 and 2026 papers do)
  gp_bo    - black-box BO: GPs on cost and Cd, constrained expected improvement
  hybrid   - composite BO: hybrid surrogates for R and y, propagated through the known
             mass balance (Monte Carlo) to cost and Cd, constrained EI
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm, qmc
from scipy.optimize import differential_evolution
from sklearn.preprocessing import PolynomialFeatures
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline

from .simulator import BOUNDS, VARS, Rock, PlantParams, line_balance, measure, cd_removal, chemical_yield
from .models import HybridR, HybridY, _gp, _scale

B = np.array([BOUNDS[k] for k in VARS], float)
DIM = len(VARS)


def unscale(U):
    return B[:, 0] + np.asarray(U) * (B[:, 1] - B[:, 0])


def true_outcome(rock, X, plant: PlantParams, route):
    """Noise-free truth, used only for scoring."""
    X = np.atleast_2d(X)
    R = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], plant)
    y = np.array([chemical_yield(a, rock.sio2_reactive, plant) for a in X[:, 4]])
    return line_balance(rock, X, R, y, route, plant)


def true_optimum(rock, plant, route, target, seed=0):
    def f(x):
        o = true_outcome(rock, x, plant, route)
        return float(o["cost_usd"][0] + 1e3 * max(0.0, o["cd_acid"][0] - target))
    res = differential_evolution(f, B, seed=seed, tol=1e-8, maxiter=400, popsize=30, polish=True)
    return res.x, res.fun


class Campaign:
    """Holds the data of one optimisation campaign and scores recommendations."""

    def __init__(self, rock: Rock, plant: PlantParams, route="segregate", target=20.0,
                 book: PlantParams | None = None, seed=0):
        self.rock, self.plant, self.route, self.target = rock, plant, route, target
        self.book = book or plant          # bookkeeping constants (measurable streams)
        self.rng = np.random.default_rng(seed)
        self.X = np.empty((0, DIM)); self.R = np.empty(0); self.Y = np.empty(0)
        # data from a previous rock: used to train models, never as a recommendation
        self.prior = (np.empty((0, DIM)), np.empty(0), np.empty(0), np.empty(0))

    def run(self, X):
        R, y = measure(self.rock, X, self.plant, self.route, self.rng)
        self.X = np.vstack([self.X, X]); self.R = np.concatenate([self.R, R]); self.Y = np.concatenate([self.Y, y])

    def observed(self):
        o = line_balance(self.rock, self.X, self.R, self.Y, self.route, self.book)
        return o["cost_usd"], o["cd_acid"]

    def recommend(self):
        """Best observed point that looks feasible (on measured data)."""
        cost, cd = self.observed()
        ok = cd <= self.target
        if not ok.any():
            return None
        return self.X[np.flatnonzero(ok)[np.argmin(cost[ok])]]

    def true_value(self, x):
        if x is None:
            return np.nan, False
        o = true_outcome(self.rock, x, self.plant, self.route)
        return float(o["cost_usd"][0]), bool(o["cd_acid"][0] <= self.target * 1.02)


# ------------------------------------------------------------------ candidates
def _candidates(camp, rng, n_global=3000, n_local=1000):
    U = rng.random((n_global, DIM))
    x_best = camp.recommend()
    if x_best is not None:
        u0 = (x_best - B[:, 0]) / (B[:, 1] - B[:, 0])
        L = np.clip(u0 + 0.08 * rng.standard_normal((n_local, DIM)), 0, 1)
        U = np.vstack([U, L])
    return unscale(U)


def _incumbent(camp):
    cost, cd = camp.observed()
    ok = cd <= camp.target
    return cost[ok].min() if ok.any() else cost.max() + 50.0


# ------------------------------------------------------------------ strategies
def step_random(camp, rng):
    return unscale(rng.random((1, DIM)))


def step_gp_bo(camp, rng):
    cost, cd = camp.observed()
    Xs = _scale(camp.X, B)
    g_cost = _gp(DIM).fit(Xs, cost)
    g_cd = _gp(DIM).fit(Xs, np.log(np.maximum(cd, 0.1)))
    C = _candidates(camp, rng)
    Cs = _scale(C, B)
    mu, sd = g_cost.predict(Cs, return_std=True)
    mc, sc = g_cd.predict(Cs, return_std=True)
    best = _incumbent(camp)
    z = (best - mu) / np.maximum(sd, 1e-9)
    ei = (best - mu) * norm.cdf(z) + sd * norm.pdf(z)
    pf = norm.cdf((np.log(camp.target) - mc) / np.maximum(sc, 1e-9))
    return C[[np.argmax(ei * pf)]]


def hybrid_proposal(camp, rng, n_mc=64):
    """Composite BO step with its reasoning exposed (used by the demo and by step_hybrid).

    Returns dict: x (1, DIM) next experiment, expected_saving ($/t), p_feasible,
    cost_mu (mean predicted cost at x), cd_mu (mean predicted acid Cd at x),
    incumbent ($/t), models (mR, mY), n_candidates.
    """
    pX, pR, pY, pS = camp.prior
    X = np.vstack([pX, camp.X]); Rm = np.concatenate([pR, camp.R]); Ym = np.concatenate([pY, camp.Y])
    sio2 = np.concatenate([pS, np.full(len(camp.X), camp.rock.sio2_reactive)])
    mR = HybridR().fit(X[:, :4], Rm)
    mY = HybridY().fit(np.c_[X[:, 4], sio2], Ym)
    C = _candidates(camp, rng)
    muR, sdR = mR._latent(C[:, :4])
    muY, sdY = mY.predict(np.c_[C[:, 4], np.full(len(C), camp.rock.sio2_reactive)], return_std=True)
    best = _incumbent(camp)
    eps = rng.standard_normal((n_mc, 2))
    acq = np.zeros(len(C)); feas = np.zeros(len(C)); csum = np.zeros(len(C)); cdsum = np.zeros(len(C))
    for e1, e2 in eps:                     # Monte Carlo through the mass balance
        R = 1 / (1 + np.exp(-(muR + e1 * sdR)))
        y = muY + e2 * sdY
        o = line_balance(camp.rock, C, R, y, camp.route, camp.book)
        ok = o["cd_acid"] <= camp.target
        acq += np.maximum(best - o["cost_usd"], 0) * ok
        feas += ok; csum += o["cost_usd"]; cdsum += o["cd_acid"]
    k = int(np.argmax(acq))
    return dict(x=C[[k]], expected_saving=float(acq[k] / n_mc), p_feasible=float(feas[k] / n_mc),
                cost_mu=float(csum[k] / n_mc), cd_mu=float(cdsum[k] / n_mc), incumbent=float(best),
                models=(mR, mY), n_candidates=len(C))


def step_hybrid(camp, rng, n_mc=64):
    return hybrid_proposal(camp, rng, n_mc)["x"]


def rsm_recommend(camp):
    """Fit quadratic response surfaces (ridge) to cost and Cd; optimise the surrogate."""
    cost, cd = camp.observed()
    Xs = _scale(camp.X, B)
    q = lambda: make_pipeline(PolynomialFeatures(2), RidgeCV(alphas=np.logspace(-4, 2, 20)))
    m_cost, m_cd = q().fit(Xs, cost), q().fit(Xs, cd)

    def f(u):
        u = u[None]
        return float(m_cost.predict(u)[0] + 1e3 * max(0.0, m_cd.predict(u)[0] - camp.target))
    res = differential_evolution(f, [(0, 1)] * DIM, seed=0, maxiter=150, popsize=20, tol=1e-7)
    return unscale(res.x[None])


def run_strategy(name, rock, plant, budget=40, n_init=6, route="segregate", target=20.0, seed=0,
                 rsm_init=30, prior=None):
    """Return (curve, campaign). curve = [(n_experiments, true cost of recommendation, feasible)].

    prior: (X, R, Y, sio2) from an earlier rock. Only the hybrid can use it, because only
    the hybrid knows how rock composition enters the balance (the black boxes have no rock input).
    """
    rng = np.random.default_rng(1000 + seed)
    camp = Campaign(rock, plant, route, target, seed=seed)
    sob = qmc.Sobol(DIM, scramble=True, seed=seed)
    if name == "random":
        init = unscale(rng.random((1, DIM)))
    elif name == "rsm":
        init = unscale(sob.random(rsm_init))
    elif name == "hybrid" and prior is not None:
        camp.prior = prior
        init = unscale(sob.random(2))
    else:
        init = unscale(sob.random(n_init))
    step = {"random": step_random, "gp_bo": step_gp_bo, "hybrid": step_hybrid}.get(name)
    curve = []
    for x in init[:budget]:
        camp.run(x[None])
        curve.append((len(camp.X), *camp.true_value(camp.recommend())))
    while len(camp.X) < budget:
        x = rsm_recommend(camp) if name == "rsm" else step(camp, rng)
        camp.run(x)
        curve.append((len(camp.X), *camp.true_value(camp.recommend())))
    return curve, camp
