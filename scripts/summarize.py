"""Turn raw benchmark JSON into tables (CSV/Markdown) and report figures (PNG)."""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "report" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
COL = {"random": "#95a5a6", "rsm": "#e67e22", "gp_bo": "#3498db", "hybrid": "#1a9850",
       "hybrid_cold": "#82c99a", "hybrid_warm": "#1a9850"}
NAME = {"random": "Random", "rsm": "Classic DoE + RSM (1996/2026 method)", "gp_bo": "Black-box GP-BO",
        "hybrid": "Hybrid BO (ours)", "hybrid_cold": "Hybrid BO, cold start", "hybrid_warm": "Hybrid BO, reuses old-rock data"}


def regret_matrix(runs, budget):
    M = np.full((len(runs), budget), np.nan)
    for i, r in enumerate(runs):
        for n, reg, ok in r["regret"]:
            if n <= budget and reg is not None:
                M[i, n - 1] = reg if ok else np.nan
    return M


def bo():
    d = json.loads((RES / "bo_raw.json").read_text())
    rows, figs = [], {}
    for scen, budget, marks in (("static", 40, (6, 10, 15, 20, 30, 40)), ("drift", 15, (3, 5, 10, 15))):
        fig, ax = plt.subplots(figsize=(7, 4.2))
        methods = sorted({r["method"] for r in d["runs"] if r["scenario"] == scen},
                         key=lambda m: list(NAME).index(m))
        for m in methods:
            runs = [r for r in d["runs"] if r["scenario"] == scen and r["method"] == m]
            M = regret_matrix(runs, budget)
            Mf = np.where(np.isnan(M), 200.0, M)            # no compliant point yet = large regret
            med = np.median(Mf, 0); q1, q3 = np.percentile(Mf, [25, 75], 0)
            x = np.arange(1, budget + 1)
            ax.plot(x, med, color=COL[m], lw=3 if "hybrid" in m and "cold" not in m else 2, label=NAME[m])
            ax.fill_between(x, q1, q3, color=COL[m], alpha=.15)
            hit = [(np.argmax(row <= 5.0) + 1) if (row <= 5.0).any() else np.nan for row in Mf]
            row = dict(scenario=scen, method=NAME[m], seeds=len(runs),
                       **{f"gap@{k}": round(float(med[k - 1]), 1) for k in marks},
                       **{"runs to gap<=5$ (median)": float(np.nanmedian(hit)) if np.isfinite(hit).any() else None,
                          "share reaching gap<=5$": round(float(np.mean(np.isfinite(hit))), 2)})
            rows.append(row)
        ax.set_yscale("symlog", linthresh=5); ax.set_ylim(0, 220)
        ax.axhline(5, color="k", ls=":", lw=1); ax.text(budget, 5.5, "within 5 $/t", ha="right", fontsize=9)
        ax.set_xlabel("plant experiments" + (" on the new rock" if scen == "drift" else ""))
        ax.set_ylabel("gap to true optimum ($/t P2O5)\nmedian of 30 runs, band = IQR")
        ax.legend(frameon=False, fontsize=9)
        fig.tight_layout(); fig.savefig(FIG / f"bo_{scen}.png", dpi=200); plt.close(fig)
    df = pd.DataFrame(rows)
    df.to_csv(RES / "bo_summary.csv", index=False)
    (RES / "bo_summary.md").write_text(df.to_markdown(index=False))
    print(df.to_string(index=False))


def accuracy():
    a = pd.read_csv(RES / "accuracy_summary.csv")
    names = {"physics": "Literature physics (no learning)", "physfit": "Physics, refitted", "gp": "Gaussian process",
             "xgb": "XGBoost", "nn": "Neural network (5-net ensemble)", "hybrid": "Hybrid (ours)"}
    cols = {"physics": "#95a5a6", "physfit": "#7fb3d5", "gp": "#f39c12", "xgb": "#bdc3c7", "nn": "#8e44ad", "hybrid": "#1a9850"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, test, title in zip(axes, ["in_domain", "extrapolation"], ["Inside explored region", "Conditions never tried"]):
        for m in names:
            d = a[(a.test == test) & (a.model == m)]
            ax.plot(d.n, d.mae, "o-", color=cols[m], lw=3 if m == "hybrid" else 1.8, label=names[m])
        ax.set_title(title); ax.set_xlabel("training experiments"); ax.set_yscale("log")
    axes[0].set_ylabel("MAE of Cd removal (% points), 30 seeds")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=6, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(FIG / "accuracy.png", dpi=200); plt.close(fig)
    tab = a.pivot_table(index=["test", "model"], columns="n", values="mae").round(2)
    (RES / "accuracy_table.md").write_text(tab.to_markdown())
    cov = a[a.model.isin(["gp", "nn", "hybrid_v1", "hybrid"])].pivot_table(index=["test", "model"], columns="n", values="cov90").round(2)
    (RES / "coverage_table.md").write_text(cov.to_markdown())
    r2 = a.pivot_table(index=["test", "model"], columns="n", values="r2").round(3)
    (RES / "r2_table.md").write_text(r2.to_markdown())
    print(tab.to_string()); print(cov.to_string())


if __name__ == "__main__":
    accuracy()
    if "--acc-only" in sys.argv:
        sys.exit()
    if (RES / "bo_raw.json").exists():
        bo()
