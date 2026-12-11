"""French figures for the slide deck (same data as summarize.py, deck colours, larger text).

Writes report/figures/fr/{bo_static,bo_drift,accuracy}.png
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from summarize import regret_matrix

ROOT = Path(__file__).resolve().parents[1]
RES, FIG = ROOT / "results", ROOT / "report" / "figures" / "fr"
FIG.mkdir(parents=True, exist_ok=True)
INK, SOFT, LINE = "#0F1424", "#4A5268", "#D3DAEA"
plt.rcParams.update({"font.size": 15, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": SOFT, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": SOFT,
                     "font.family": "DejaVu Sans"})
COL = {"random": "#B8BECD", "rsm": "#C8641E", "gp_bo": "#7A8197", "hybrid": "#1240E0",
       "hybrid_cold": "#8FA6FF", "hybrid_warm": "#1240E0"}
NAME = {"random": "Au hasard", "rsm": "Plan d’expériences + RSM", "gp_bo": "BO boîte noire (GP)",
        "hybrid": "BO hybride (nous)", "hybrid_cold": "Hybride, départ à zéro",
        "hybrid_warm": "Hybride, réutilise l’ancien minerai"}


def bo():
    d = json.loads((RES / "bo_raw.json").read_text())
    for scen, budget in (("static", 40), ("drift", 15)):
        fig, ax = plt.subplots(figsize=(10, 5.8))
        methods = sorted({r["method"] for r in d["runs"] if r["scenario"] == scen}, key=lambda m: list(NAME).index(m))
        for m in methods:
            runs = [r for r in d["runs"] if r["scenario"] == scen and r["method"] == m]
            Mf = np.where(np.isnan(M := regret_matrix(runs, budget)), 200.0, M)
            med = np.median(Mf, 0); q1, q3 = np.percentile(Mf, [25, 75], 0)
            x = np.arange(1, budget + 1)
            ours = m in ("hybrid", "hybrid_warm")
            ax.plot(x, med, color=COL[m], lw=4 if ours else 2.2, label=NAME[m], zorder=3 if ours else 2)
            ax.fill_between(x, q1, q3, color=COL[m], alpha=.12, lw=0)
        ax.set_yscale("symlog", linthresh=5); ax.set_ylim(0, 220); ax.set_xlim(1, budget)
        ax.axhline(5, color=INK, ls=":", lw=1.2)
        ax.text(budget, 5.6, "à moins de 5 $/t du meilleur", ha="right", fontsize=13, color=INK)
        ax.set_xlabel("essais à l’usine" + (" sur le nouveau minerai" if scen == "drift" else ""))
        ax.set_ylabel("surcoût vs le vrai optimum ($/t P₂O₅)")
        ax.grid(axis="y", color=LINE, lw=.8)
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_yticks([0, 1, 2, 5, 10, 20, 50, 100, 200])
        fig.legend(*ax.get_legend_handles_labels(), loc="upper center", ncol=2, frameon=False, fontsize=13)
        fig.tight_layout(rect=(0, 0, 1, 0.86)); fig.savefig(FIG / f"bo_{scen}.png", dpi=200); plt.close(fig)


def accuracy():
    a = pd.read_csv(RES / "accuracy_summary.csv")
    names = {"physics": "Formule des manuels", "gp": "Processus gaussien", "xgb": "XGBoost (arbres)",
             "nn": "Réseau de neurones", "hybrid": "Hybride (nous)"}
    cols = {"physics": "#B8BECD", "gp": "#7A8197", "xgb": "#C8641E", "nn": "#5B3FA0", "hybrid": "#1240E0"}
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.8), sharey=True)
    for ax, test, title in zip(axes, ["in_domain", "extrapolation"],
                               ["Dans la zone déjà explorée", "Conditions jamais essayées"]):
        for m in names:
            dd = a[(a.test == test) & (a.model == m)]
            ax.plot(dd.n, dd.mae, "o-", color=cols[m], lw=4 if m == "hybrid" else 2, ms=7 if m == "hybrid" else 5,
                    label=names[m], zorder=3 if m == "hybrid" else 2)
        ax.set_title(title, color=INK, fontsize=16); ax.set_xlabel("essais d’entraînement"); ax.set_yscale("log")
        ax.grid(axis="y", color=LINE, lw=.8)
        ax.set_yticks([1, 2, 5, 10, 20, 40]); ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
    axes[0].set_ylabel("erreur moyenne sur le % de Cd retiré (points)")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=13)
    fig.tight_layout(rect=(0, 0.09, 1, 1)); fig.savefig(FIG / "accuracy.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    accuracy(); bo(); print("ok", sorted(p.name for p in FIG.iterdir()))
