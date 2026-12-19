"""Surrogate models for the two uncertain sub-processes of the line.

  R(T, solids, sulfate, P2O5)   Cd removal in decadmiation (fraction)
  Y(silica dose, rock SiO2r)    chemical yield of the reactor (%)

Everything else in the line (mass balance, PG composition, cost, compliance)
is deterministic bookkeeping in `simulator.simulate`. So a model only has to
learn these two maps. That is the hybrid idea: physics for what we know, ML
for what we don't.

Models compared:
  physics  - literature priors, no learning
  physfit  - same equations, constants refitted on the data (grey box)
  gp       - Gaussian process on raw inputs (black box)
  xgb      - gradient-boosted trees on raw inputs (black box)
  nn       - neural network: ensemble of 5 small MLPs (black box, CPU)
  hybrid   - physfit + GP on the residual (logit space for R)
"""
from __future__ import annotations

import warnings
from dataclasses import replace
import numpy as np
from scipy.optimize import least_squares
from scipy.special import logit, expit
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import Matern, WhiteKernel, ConstantKernel as C
from sklearn.exceptions import ConvergenceWarning

from .simulator import DEFAULT, PlantParams, cd_removal, chemical_yield

warnings.filterwarnings("ignore", category=ConvergenceWarning)

R_BOUNDS = np.array([[60, 95], [0.3, 7.0], [2.0, 7.0], [48.0, 54.0]], float)   # T, s, SO4, P2O5
Y_BOUNDS = np.array([[0.0, 6.0], [0.4, 1.4]], float)                          # silica, SiO2r
EPS = 1e-4


def _scale(X, B):
    return (np.asarray(X, float) - B[:, 0]) / (B[:, 1] - B[:, 0])


def _gp(dim, noise=1e-2, normalize=True):
    k = C(1.0, (1e-3, 1e2)) * Matern(length_scale=np.full(dim, 0.5), length_scale_bounds=(0.05, 20.0), nu=2.5) \
        + WhiteKernel(noise, (1e-6, 1e0))
    return GaussianProcessRegressor(k, normalize_y=normalize, n_restarts_optimizer=2, random_state=0)


# ------------------------------------------------------------------ R models
class PhysicsR:
    """Henderson-Kracek equilibrium with priors. `fit` refits the constants."""
    names = ("K0", "T_opt", "qT", "bS", "bP")
    lo = np.array([0.2, 65.0, 0.0, 0.0, -0.3])
    hi = np.array([6.0, 95.0, 2.0, 2.5, 0.6])

    def __init__(self, params: PlantParams = DEFAULT, learn=False):
        self.p, self.learn = params, learn

    def fit(self, X, r):
        if not self.learn:
            return self
        X, r = np.asarray(X, float), np.clip(np.asarray(r, float), EPS, 1 - EPS)
        x0 = np.array([getattr(self.p, n) for n in self.names])

        def res(th):
            q = replace(self.p, **dict(zip(self.names, th)))
            rp = np.clip(cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], q), EPS, 1 - EPS)
            prior = 0.5 * (th - x0) / (self.hi - self.lo)        # pull to literature priors: keeps unseen zones sane
            return np.concatenate([logit(rp) - logit(r), prior])

        sol = least_squares(res, x0, bounds=(self.lo, self.hi))
        self.p = replace(self.p, **dict(zip(self.names, sol.x)))
        return self

    def predict(self, X, return_std=False):
        X = np.asarray(X, float)
        m = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], self.p)
        return (m, np.zeros_like(m)) if return_std else m


class GPR:
    """Black-box GP in logit space."""
    def fit(self, X, r):
        self.gp = _gp(4).fit(_scale(X, R_BOUNDS), logit(np.clip(r, EPS, 1 - EPS)))
        return self

    def predict(self, X, return_std=False):
        mu, sd = self.gp.predict(_scale(X, R_BOUNDS), return_std=True)
        return _logit_out(mu, sd, return_std)


class XGBR:
    def fit(self, X, r):
        try:
            from xgboost import XGBRegressor
            self.m = XGBRegressor(n_estimators=300, max_depth=3, learning_rate=0.05, subsample=0.9,
                                  min_child_weight=1, verbosity=0)
        except Exception:
            # macOS without libomp (brew install libomp): use scikit-learn's equivalent
            # gradient-boosted trees so nothing crashes. Same settings, same behaviour.
            from sklearn.ensemble import HistGradientBoostingRegressor
            self.m = HistGradientBoostingRegressor(max_iter=300, max_depth=3, learning_rate=0.05,
                                                   min_samples_leaf=1)
        self.m.fit(_scale(X, R_BOUNDS), logit(np.clip(r, EPS, 1 - EPS)))
        return self

    def predict(self, X, return_std=False):
        m = expit(self.m.predict(_scale(X, R_BOUNDS)))
        return (m, np.full_like(m, np.nan)) if return_std else m


class NNR:
    """Neural-network baseline: 5 small MLPs (2 x 32 neurons) in logit space.

    Each net starts from different random weights; the spread of the 5 answers
    is the uncertainty ("deep ensemble"). Runs on CPU in well under a second.
    """
    n_members = 5

    def fit(self, X, r):
        from sklearn.neural_network import MLPRegressor
        Xs, z = _scale(X, R_BOUNDS), logit(np.clip(r, EPS, 1 - EPS))
        self.mu_z, self.sd_z = z.mean(), z.std() + 1e-6
        self.nets = [MLPRegressor(hidden_layer_sizes=(32, 32), activation="tanh", alpha=1e-3, solver="lbfgs",
                                  max_iter=500, random_state=k).fit(Xs, (z - self.mu_z) / self.sd_z)
                     for k in range(self.n_members)]
        return self

    def _latent(self, X):
        Xs = _scale(X, R_BOUNDS)
        P = np.array([n.predict(Xs) for n in self.nets]) * self.sd_z + self.mu_z
        return P.mean(0), P.std(0)

    def predict(self, X, return_std=False):
        mu, sd = self._latent(X)
        return _logit_out(mu, sd, return_std)


class HybridR:
    """Refitted physics + zero-mean GP on the logit residual.

    The GP has prior mean 0, so far from data it falls back to the physics.
    Uncertainty = GP variance + leave-one-out variance of the refitted physics
    + jackknife variance of the physics prediction at the query point.
    In-sample residuals of a refitted model are too small; LOO residuals have the
    size of the real out-of-sample error. The jackknife term (how much the refitted
    physics moves when one experiment is dropped) is small near the data and grows
    when extrapolating, which fixes over-confidence outside the explored region.
    """
    def __init__(self, params: PlantParams = DEFAULT, jackknife=True):
        self.phys = PhysicsR(params, learn=True)
        self.jackknife = jackknife

    def fit(self, X, r):
        X, r = np.asarray(X, float), np.asarray(r, float)
        self.phys.fit(X, r)
        lr = logit(np.clip(r, EPS, 1 - EPS))
        resid = lr - logit(np.clip(self.phys.predict(X), EPS, 1 - EPS))
        loo = np.empty(len(r))
        self.jack = []
        for i in range(len(r)):
            keep = np.arange(len(r)) != i
            ph = PhysicsR(self.phys.p, learn=True).fit(X[keep], r[keep])
            loo[i] = lr[i] - logit(np.clip(ph.predict(X[i:i + 1]), EPS, 1 - EPS))[0]
            self.jack.append(ph)
        self.s_loo = float(np.sqrt(np.mean(loo ** 2)))
        self.gp = _gp(4, normalize=False).fit(_scale(X, R_BOUNDS), resid)
        return self

    def _latent(self, X):
        X = np.asarray(X, float)
        base = logit(np.clip(self.phys.predict(X), EPS, 1 - EPS))
        mu, sd = self.gp.predict(_scale(X, R_BOUNDS), return_std=True)
        var = sd ** 2 + self.s_loo ** 2
        if self.jackknife and self.jack:
            # jackknife spread of the refitted physics: small near data, grows when extrapolating
            J = np.array([logit(np.clip(ph.predict(X), EPS, 1 - EPS)) for ph in self.jack])
            n = len(J)
            var = var + (n - 1) / n * np.sum((J - J.mean(0)) ** 2, 0)
        return base + mu, np.sqrt(var)

    def predict(self, X, return_std=False):
        mu, sd = self._latent(X)
        return _logit_out(mu, sd, return_std)


def _logit_out(mu, sd, return_std):
    """Back-transform a Gaussian in logit space: median and a 1-sigma-equivalent std."""
    m = expit(mu)
    if not return_std:
        return m
    lo, hi = expit(mu - 1.645 * sd), expit(mu + 1.645 * sd)
    return m, (hi - lo) / (2 * 1.645)


def logit_interval(model, X, z=1.645):
    """90 % interval in original units (asymmetric, exact through the logit)."""
    if isinstance(model, (HybridR, NNR)):
        mu, sd = model._latent(X)
    elif isinstance(model, GPR):
        mu, sd = model.gp.predict(_scale(X, R_BOUNDS), return_std=True)
    else:
        m = model.predict(X)
        return m, m
    return expit(mu - z * sd), expit(mu + z * sd)


R_MODELS = {
    "physics": lambda: PhysicsR(learn=False),
    "physfit": lambda: PhysicsR(learn=True),
    "gp": GPR,
    "xgb": XGBR,
    "nn": NNR,
    "hybrid_v1": lambda: HybridR(jackknife=False),
    "hybrid": HybridR,
}


# ------------------------------------------------------------------ yield models
class PhysicsY:
    names = ("y0", "silica_opt_nominal", "y_bump")
    lo = np.array([80.0, 1.0, 0.0])
    hi = np.array([95.0, 6.0, 10.0])

    def __init__(self, params: PlantParams = DEFAULT, learn=False):
        self.p, self.learn = params, learn

    def _pred(self, X, p):
        return np.array([chemical_yield(a, b, p) for a, b in np.asarray(X, float)])

    def fit(self, X, y):
        if not self.learn:
            return self
        x0 = np.array([getattr(self.p, n) for n in self.names])

        def res(th):
            q = replace(self.p, **dict(zip(self.names, th)))
            return np.concatenate([self._pred(X, q) - y, 0.5 * (th - x0) / (self.hi - self.lo)])

        sol = least_squares(res, x0, bounds=(self.lo, self.hi))
        self.p = replace(self.p, **dict(zip(self.names, sol.x)))
        return self

    def predict(self, X, return_std=False):
        m = self._pred(X, self.p)
        return (m, np.zeros_like(m)) if return_std else m


class GPY:
    def fit(self, X, y):
        self.gp = _gp(2).fit(_scale(X, Y_BOUNDS), y)
        return self

    def predict(self, X, return_std=False):
        return self.gp.predict(_scale(X, Y_BOUNDS), return_std=return_std)


class HybridY:
    def __init__(self, params: PlantParams = DEFAULT):
        self.phys = PhysicsY(params, learn=True)

    def fit(self, X, y):
        self.phys.fit(X, y)
        self.gp = _gp(2).fit(_scale(X, Y_BOUNDS), np.asarray(y) - self.phys.predict(X))
        return self

    def predict(self, X, return_std=False):
        mu, sd = self.gp.predict(_scale(X, Y_BOUNDS), return_std=True)
        m = self.phys.predict(X) + mu
        return (m, sd) if return_std else m


Y_MODELS = {
    "physics": lambda: PhysicsY(learn=False),
    "physfit": lambda: PhysicsY(learn=True),
    "gp": GPY,
    "hybrid": HybridY,
}
