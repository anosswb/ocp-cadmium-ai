"""Optimisation benchmark: how many plant experiments to find the cheapest compliant point?

Scenario A (static): Khouribga rock, sludge segregated, target Cd <= 20 mg/kg P2O5.
  random / rsm (30-run DoE + quadratic surfaces) / gp_bo / hybrid, 40 experiments, 30 seeds.
Scenario B (ore drift): rock switches to a high-Cd, silica-poor blend.
  hybrid_warm reuses the 20 experiments from the old rock; the others start cold. 15 experiments.
Score: true cost of the recommended point minus the true optimum ($ / t P2O5).
"""
import json, sys, time
from pathlib import Path
from multiprocessing import Pool
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ocpcd.simulator import REAL_PLANT, Rock
from ocpcd.bo import run_strategy, true_optimum

OUT = Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)
ROCK_A = Rock()
ROCK_B = Rock(cd=28.0, sio2_reactive=0.95)       # illustrative high-Cd, silica-poor blend
SEEDS = list(range(30))


def job_static(args):
    name, seed = args
    curve, _ = run_strategy(name, ROCK_A, REAL_PLANT, budget=40, seed=seed)
    return dict(scenario="static", method=name, seed=seed, curve=curve)


def job_drift(args):
    name, seed = args
    prior = None
    if name == "hybrid_warm":
        _, camp = run_strategy("hybrid", ROCK_A, REAL_PLANT, budget=20, seed=seed)
        prior = (camp.X, camp.R, camp.Y, np.full(len(camp.X), ROCK_A.sio2_reactive))
    base = "hybrid" if name.startswith("hybrid") else name
    curve, _ = run_strategy(base, ROCK_B, REAL_PLANT, budget=15, seed=100 + seed, prior=prior)
    return dict(scenario="drift", method=name, seed=seed, curve=curve)


def main():
    t0 = time.time()
    opt_a = true_optimum(ROCK_A, REAL_PLANT, "segregate", 20.0)[1]
    opt_b = true_optimum(ROCK_B, REAL_PLANT, "segregate", 20.0)[1]
    print(f"true optimum A {opt_a:.2f}  B {opt_b:.2f} $/t P2O5", flush=True)
    jobs_s = [(m, s) for s in SEEDS for m in ("random", "rsm", "gp_bo", "hybrid")]
    jobs_d = [(m, s) for s in SEEDS for m in ("random", "gp_bo", "hybrid_cold", "hybrid_warm")]
    with Pool() as pool:
        res = []
        for i, r in enumerate(pool.imap_unordered(job_static, jobs_s)):
            res.append(r)
            if i % 10 == 0:
                print(f"static {i}/{len(jobs_s)}  {time.time() - t0:.0f}s", flush=True)
        for i, r in enumerate(pool.imap_unordered(job_drift, jobs_d)):
            res.append(r)
            if i % 10 == 0:
                print(f"drift {i}/{len(jobs_d)}  {time.time() - t0:.0f}s", flush=True)
    for r in res:
        opt = opt_a if r["scenario"] == "static" else opt_b
        r["regret"] = [(n, (c - opt) if c == c else None, ok) for n, c, ok in r["curve"]]
    (OUT / "bo_raw.json").write_text(json.dumps(dict(opt_a=opt_a, opt_b=opt_b, runs=res)))
    print(f"done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
