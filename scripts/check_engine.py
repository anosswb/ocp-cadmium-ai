"""Engine health check: is the AI still doing its job?

Run:  python scripts/check_engine.py        (about 1-2 minutes on a laptop CPU)

Checks, each with PASS / FAIL:
  1. Plant twin   - the mass balance gives the same numbers as the report (UM6P optimum, Khouribga rock).
  2. Models       - with 10 experiments the hybrid is among the most accurate and its error bars are honest.
  3. AI optimiser - live campaigns on the hidden real plant get within 5 $/t of the true best in 20 tests.
"""
import os
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import sys, time, warnings
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
warnings.filterwarnings("ignore")
from ocpcd.simulator import Rock, Controls, simulate, cd_removal, DEFAULT, REAL_PLANT
from ocpcd.models import R_MODELS, R_BOUNDS, logit_interval, XGBR
from ocpcd.bo import run_strategy, true_optimum

fails = 0


def check(name, ok, detail):
    global fails
    fails += not ok
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")


t0 = time.time()
backend = XGBR().fit(np.random.rand(8, 4) * (R_BOUNDS[:, 1] - R_BOUNDS[:, 0]) + R_BOUNDS[:, 0], np.full(8, .5)).m
print(f"Gradient-boosting baseline backend: {type(backend).__name__}  (only used by one comparison model, not by the AI)\n")

print("1. Plant twin (mass balance)")
o = simulate(Rock(), Controls(), DEFAULT)
for key, ref, tol in (("cd_acid", 17.7, .15), ("cd_pg", 7.51, .05), ("ra_pg", 877, 3), ("cost_usd", 136.5, .2)):
    check(key, abs(o[key] - ref) <= tol, f"{o[key]:.2f} (report: {ref})")

print("\n2. Models, 10 experiments, 600 unseen test points (hidden real plant)")
rng = np.random.default_rng(3)
smp = lambda m: R_BOUNDS[:, 0] + rng.random((m, 4)) * (R_BOUNDS[:, 1] - R_BOUNDS[:, 0])
tru = lambda X: cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], REAL_PLANT)
Xtr = smp(10); ytr = np.clip(tru(Xtr) * (1 + .03 * rng.standard_normal(10)), 1e-3, .999)
Xte = smp(600); yte = tru(Xte)
mae, cov = {}, {}
for k in ("physics", "physfit", "gp", "xgb", "nn", "hybrid"):
    m = R_MODELS[k]().fit(Xtr, ytr)
    mae[k] = 100 * np.mean(np.abs(m.predict(Xte) - yte))
    lo, hi = logit_interval(m, Xte)
    cov[k] = np.mean((lo <= yte) & (yte <= hi)) if np.any(hi > lo) else None
    print(f"      {k:8s} error {mae[k]:5.1f} points" + (f" · error bar holds the truth {100 * cov[k]:.0f} % of the time" if cov[k] is not None else ""))
best = min(mae.values())
check("hybrid accuracy", mae["hybrid"] <= best + 1.0, f"{mae['hybrid']:.1f} points (best model: {best:.1f})")
check("hybrid beats black boxes", mae["hybrid"] < min(mae["gp"], mae["nn"], mae["xgb"]),
      f"hybrid {mae['hybrid']:.1f} vs GP {mae['gp']:.1f}, NN {mae['nn']:.1f}, trees {mae['xgb']:.1f}")
check("hybrid error bars honest", cov["hybrid"] >= .8, f"{100 * cov['hybrid']:.0f} % (target about 90 %)")

print("\n3. AI optimiser, live campaigns on the hidden real plant (Khouribga, target 20, sludge kept separate)")
_, opt = true_optimum(Rock(), REAL_PLANT, "segregate", 20.0)
print(f"      true best (hidden from the AI): {opt:.1f} $/t P2O5")
gaps = []
for seed in range(5):
    curve, _ = run_strategy("hybrid", Rock(), REAL_PLANT, budget=20, seed=seed)
    n, v, ok = curve[-1]
    gaps.append(v - opt if ok else np.inf)
    first = next((n for n, v, ok in curve if ok and v - opt <= 5), None)
    print(f"      campaign {seed}: gap after 20 tests {gaps[-1]:.1f} $/t" + (f" · within 5 $ after {first} tests" if first else ""))
med = float(np.median(gaps))
check("median gap after 20 tests", med <= 5.0, f"{med:.1f} $/t (30-campaign benchmark in the report: 3.8)")

print(f"\n{'ALL CHECKS PASS' if not fails else f'{fails} CHECK(S) FAILED'}  ·  {time.time() - t0:.0f} s")
sys.exit(1 if fails else 0)
