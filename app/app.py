"""Cadmium-Fate AI — live demo.

Run:  streamlit run app/app.py
"""
import json, sys, time
from pathlib import Path
from dataclasses import replace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ocpcd.simulator import (Rock, Controls, simulate, compliance, line_balance, cd_removal,
                             chemical_yield, BOUNDS, VARS, DEFAULT, REAL_PLANT)
from ocpcd.constants import (DESTINATIONS, EU_CD_LIMIT_FERT, EU_CD_TARGET_LOW,
                             EU_SOIL_IMPROVER_CD, EPA_AG_RA226)
from ocpcd.bo import run_strategy, Campaign, step_hybrid, unscale, DIM, true_optimum

st.set_page_config(page_title="Cadmium-Fate AI", layout="wide")

GREEN, RED, AMBER, INK = "#1a9850", "#d73027", "#f39c12", "#2c3e50"
LABELS = {"T_dec": "Decadmiation T (°C)", "solids_dec": "Crystallised solids (wt %)",
          "sulfate_dec": "Free sulfate (wt %)", "p2o5_dec": "CPA strength (wt % P2O5)",
          "silica_kg": "Silica conditioner (kg/t P2O5)", "flyash_kg": "Fly-ash additive (kg/t P2O5)"}

# ------------------------------------------------------------------ sidebar: rock
st.sidebar.title("Phosphate rock")
st.sidebar.caption("Defaults: Khouribga (Anouar 2024; Arhouni 2026)")
rock = Rock(
    cd=st.sidebar.slider("Cd in rock (mg/kg)", 5.0, 45.0, 15.5, 0.5),
    sio2_reactive=st.sidebar.slider("Reactive SiO2 (wt %)", 0.5, 1.4, 1.1, 0.05),
    ra226=st.sidebar.slider("Ra-226 in rock (Bq/kg)", 300.0, 1600.0, 1032.0, 10.0),
    p2o5=st.sidebar.slider("P2O5 in rock (wt %)", 27.0, 33.0, 30.5, 0.1),
)
target = st.sidebar.radio("Acid Cd target (mg/kg P2O5)", [EU_CD_TARGET_LOW, 40.0, EU_CD_LIMIT_FERT], index=0,
                          format_func=lambda v: f"{v:.0f}" + ("  (low-Cd grade)" if v == 20 else "  (EU limit)" if v == 60 else ""))

st.title("Cadmium-Fate AI")
st.markdown("**Clean acid, and where does the cadmium go?** A hybrid physics + ML twin of the "
            "decadmiation step, with Bayesian optimisation of the plant experiments.")

tab_twin, tab_ai, tab_pareto, tab_proof = st.tabs(
    ["1 · Line twin", "2 · AI optimiser (live)", "3 · Trade-off map", "4 · Evidence"])


# ------------------------------------------------------------------ helpers
def sankey(o, route):
    to_acid, to_pg, to_sl = o["cd_to_acid_g"], o["cd_to_pg_g"], o["cd_to_sludge_g"]
    total = to_acid + to_pg + to_sl
    nodes = ["Rock Cd", "Product acid", "Phosphogypsum", "Cd sludge (segregated)"]
    src, dst, val, col = [0, 0], [1, 2], [to_acid, to_pg], ["rgba(52,152,219,.55)", "rgba(231,76,60,.55)"]
    if route != "mix":
        src.append(0); dst.append(3); val.append(to_sl); col.append("rgba(142,68,173,.6)")
    fig = go.Figure(go.Sankey(
        node=dict(label=[f"{n}" for n in nodes[:len(set(dst)) + 1]], pad=18, thickness=18,
                  color=[INK, "#3498db", "#e74c3c", "#8e44ad"][:len(set(dst)) + 1]),
        link=dict(source=src, target=dst, value=val, color=col,
                  label=[f"{v:.1f} g/t P2O5 ({100 * v / total:.0f} %)" for v in val])))
    fig.update_layout(height=300, margin=dict(l=10, r=10, t=10, b=10), font_size=13)
    return fig


def kpi(col, label, value, limit, unit, lower_is_better=True, fmt="{:.2f}"):
    ok = value <= limit if lower_is_better else value >= limit
    col.metric(f"{label} ({unit})", fmt.format(value), f"limit {fmt.format(limit)}", delta_color="off")
    col.markdown(f"<span style='color:{GREEN if ok else RED};font-weight:700'>{'✔ compliant' if ok else '✘ exceeds'}</span>",
                 unsafe_allow_html=True)


# ------------------------------------------------------------------ tab 1
with tab_twin:
    c1, c2 = st.columns([1, 2])
    with c1:
        st.subheader("Operating point")
        ctl = {k: st.slider(LABELS[k], *BOUNDS[k], value=float(getattr(Controls(), k)),
                            step=(BOUNDS[k][1] - BOUNDS[k][0]) / 100, key=f"t_{k}") for k in VARS}
        route = st.radio("Where does the Cd-rich sludge go?", ["mix", "segregate"],
                         format_func=lambda r: "Mixed into phosphogypsum (today)" if r == "mix" else "Segregated small hazardous stream",
                         key="route_twin")
        st.caption("Defaults = Mahloub et al. 2026 (UM6P) optimum: 80 °C, 1.14 % solids, 6 % sulfate.")
    o = simulate(rock, Controls(**ctl, route=route), DEFAULT)
    with c2:
        k1, k2, k3, k4 = st.columns(4)
        kpi(k1, "Cd in acid", o["cd_acid"], target, "mg/kg P2O5", fmt="{:.1f}")
        kpi(k2, "Cd in gypsum", o["cd_pg"], EU_SOIL_IMPROVER_CD, "mg/kg")
        kpi(k3, "Ra-226 in gypsum", o["ra_pg"], EPA_AG_RA226, "Bq/kg", fmt="{:.0f}")
        k4.metric("Cost ($/t P2O5)", f"{o['cost_usd']:.1f}", f"Cd removal {o['cd_removal_pct']:.1f} %", delta_color="off")
        st.plotly_chart(sankey(o, route), width='stretch')
        a, b, c = st.columns(3)
        a.metric("Chemical yield", f"{o['yield_pct']:.1f} %")
        b.metric("Wet sludge", f"{o['sludge_wet_kg']:.0f} kg/t P2O5")
        c.metric("Cd in segregated sludge", f"{o['cd_sludge_mgkg']:.0f} mg/kg" if route != "mix" else "—")
        if route == "mix" and o["cd_pg"] > EU_SOIL_IMPROVER_CD:
            st.error(f"The acid gets cleaner, but the phosphogypsum now holds {o['cd_pg']:.1f} mg Cd/kg: "
                     f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the EU soil-improver limit (Reg. 2019/1009 PFC 3(B)). "
                     "The cadmium has been moved, not removed.")
        if o["ra_pg"] > EPA_AG_RA226:
            st.warning(f"Radium-226 ({o['ra_pg']:.0f} Bq/kg) is above the US EPA agricultural limit (370 Bq/kg) "
                       "regardless of Cd. Fly-ash additive lowers it about 30 % (Arhouni 2026); blending is needed beyond that.")

# ------------------------------------------------------------------ tab 2
with tab_ai:
    st.subheader("Find the cheapest compliant operating point with as few plant trials as possible")
    st.markdown("The plant below is a **hidden 'real plant'**: its constants differ from the literature, and it has "
                "kinetics, a phase change and noise that the physics model does not know. The AI only sees the "
                "results of the experiments it asks for.")
    cc1, cc2, cc3 = st.columns(3)
    budget = cc1.slider("Experiment budget", 8, 30, 15)
    route_ai = cc2.radio("Sludge route", ["segregate", "mix"], key="route_ai")
    seed = cc3.number_input("Random seed", 0, 999, 7)
    if st.button("▶ Run AI campaign", type="primary"):
        rng = np.random.default_rng(seed)
        camp = Campaign(rock, REAL_PLANT, route_ai, target, seed=int(seed))
        from scipy.stats import qmc
        init = unscale(qmc.Sobol(DIM, scramble=True, seed=int(seed)).random(6))
        opt_x, opt_cost = true_optimum(rock, REAL_PLANT, route_ai, target)
        chart, table, prog = st.empty(), st.empty(), st.progress(0.0)
        hist = []
        for i in range(budget):
            x = init[[i]] if i < len(init) else step_hybrid(camp, rng)
            camp.run(x)
            rec = camp.recommend()
            tv, ok = camp.true_value(rec)
            hist.append(dict(experiment=i + 1, best_true_cost=tv if ok else np.nan,
                             kind="space-filling start" if i < len(init) else "AI-chosen"))
            df = pd.DataFrame(hist)
            fig = go.Figure()
            fig.add_hline(y=opt_cost, line_dash="dot", annotation_text=f"true optimum {opt_cost:.1f} $/t")
            fig.add_scatter(x=df.experiment, y=df.best_true_cost, mode="lines+markers", name="AI best so far",
                            line=dict(color=GREEN, width=3))
            fig.update_layout(height=340, xaxis_title="plant experiments", yaxis_title="true cost of recommended point ($/t P2O5)",
                              margin=dict(l=10, r=10, t=30, b=10))
            chart.plotly_chart(fig, width='stretch')
            prog.progress((i + 1) / budget)
        if rec is not None:
            o_rec = simulate(rock, Controls(*rec, route=route_ai), replace(REAL_PLANT, noise=0))
            st.success(f"Recommended after {budget} experiments: {tv:.1f} $/t P2O5 "
                       f"(true optimum {opt_cost:.1f}, gap {tv - opt_cost:.1f}).  Acid Cd {o_rec['cd_acid']:.1f}, "
                       f"PG Cd {o_rec['cd_pg']:.2f} mg/kg.")
            st.dataframe(pd.DataFrame([dict(zip([LABELS[k] for k in VARS], np.round(rec, 2)))]), hide_index=True)
        else:
            st.warning("No compliant point found yet. Raise the budget.")
    bo_file = ROOT / "results" / "bo_summary.csv"
    if bo_file.exists():
        st.caption("Benchmark (30 seeds) — median gap to the true optimum:")
        st.dataframe(pd.read_csv(bo_file), hide_index=True)

# ------------------------------------------------------------------ tab 3
with tab_pareto:
    st.subheader("Clean acid vs cost vs clean gypsum: the whole trade-off at once")


    @st.cache_data
    def cloud(rock_tuple, n=12000, seed=0):
        rk = Rock(*rock_tuple)
        rng = np.random.default_rng(seed)
        lo = np.array([BOUNDS[k][0] for k in VARS]); hi = np.array([BOUNDS[k][1] for k in VARS])
        X = lo + rng.random((n, len(VARS))) * (hi - lo)
        R = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], DEFAULT)
        y = np.array([chemical_yield(a, rk.sio2_reactive, DEFAULT) for a in X[:, 4]])
        out = []
        for route in ("mix", "segregate"):
            o = line_balance(rk, X, R, y, route, DEFAULT)
            out.append(pd.DataFrame(dict(route=route, cd_acid=o["cd_acid"], cost=o["cost_usd"], cd_pg=o["cd_pg"])))
        return pd.concat(out)


    def pareto(df):
        d = df.sort_values("cd_acid")
        best, keep = np.inf, []
        for i, c in zip(d.index, d.cost):
            keep.append(c < best); best = min(best, c)
        return d[np.array(keep)]


    df = cloud((rock.p2o5, rock.cd, rock.ra226, rock.u238, rock.tree, rock.sio2_reactive))
    fig = go.Figure()
    for route, color, name in (("mix", RED, "sludge mixed into PG"), ("segregate", "#8e44ad", "sludge segregated")):
        d = df[df.route == route]
        fig.add_scattergl(x=d.cd_acid, y=d.cost, mode="markers", marker=dict(size=3, color=color, opacity=.08),
                          name=f"{name} (all)", hoverinfo="skip")
        p = pareto(d)
        fig.add_scatter(x=p.cd_acid, y=p.cost, mode="lines", line=dict(color=color, width=3), name=f"Pareto front: {name}",
                        customdata=p.cd_pg, hovertemplate="acid Cd %{x:.1f}<br>cost %{y:.1f} $/t<br>PG Cd %{customdata:.2f} mg/kg")
    fig.add_vline(x=target, line_dash="dash", annotation_text=f"target {target:.0f}")
    fig.update_layout(height=480, xaxis_title="Cd in product acid (mg/kg P2O5)", yaxis_title="cost of the step ($/t P2O5)",
                      xaxis_range=[0, max(70, target + 10)], margin=dict(l=10, r=10, t=30, b=10))
    st.plotly_chart(fig, width='stretch')
    st.caption("Each dot is one operating point of the twin. Hover the front to see the Cd it pushes into the gypsum. "
               "Segregating costs a little more, but it keeps the gypsum at its natural Cd level.")

# ------------------------------------------------------------------ tab 4
with tab_proof:
    st.subheader("How accurate is it?")
    acc = ROOT / "results" / "accuracy_summary.csv"
    if acc.exists():
        a = pd.read_csv(acc)
        test = st.radio("Test", ["in_domain", "extrapolation"], horizontal=True,
                        format_func=lambda t: "Inside the explored region" if t == "in_domain" else "Conditions never tried")
        fig = go.Figure()
        names = {"physics": "literature physics (no learning)", "physfit": "physics refitted", "gp": "Gaussian process",
                 "xgb": "XGBoost", "nn": "neural network (5-net ensemble)", "hybrid": "HYBRID (ours)"}
        for m, col in zip(names, ["#95a5a6", "#7fb3d5", AMBER, "#bdc3c7", "#8e44ad", GREEN]):
            d = a[(a.test == test) & (a.model == m)]
            fig.add_scatter(x=d.n, y=d.mae, mode="lines+markers", name=names[m],
                            line=dict(color=col, width=4 if m == "hybrid" else 2))
        fig.update_layout(height=380, xaxis_title="plant experiments used for training",
                          yaxis_title="mean abs. error, Cd removal (% points)", yaxis_type="log",
                          margin=dict(l=10, r=10, t=30, b=10))
        st.plotly_chart(fig, width='stretch')
    rv = ROOT / "results" / "real_validation.json"
    if rv.exists():
        v = json.loads(rv.read_text())
        st.markdown("**Against real published data**")
        m = v["V1_mahloub"]
        st.write(f"- UM6P 2026 (Mahloub): one physics constant calibrated on the optimised point predicts the other "
                 f"published point at **{m['held_out_point']['model']['6.0']} %** vs **94.67 %** published "
                 f"(error {m['held_out_point']['abs_error_pts_at_6wt']} pts).")
        b = v["V2_bounou_LOO"]["Cd"]
        st.write(f"- Bounou 2013 (9 runs): the paper's Cd model (in-sample R² = 0.86) has leave-one-out error "
                 f"**{b['paper model: full interactions']['nrmse']}×** the spread of the data. A small DoE alone cannot "
                 f"predict Cd, which is why we combine physics priors with active learning.")
        for key, label in (("V5_bchitou_LOO", "Bchitou 1996 (31 runs, Cd left in the acid)"),
                           ("V6_hajem_LOO", "Hajem 2010 (32 runs, Cd released from phosphogypsum)")):
            if key in v:
                r = {k: x for k, x in v[key].items() if not k.startswith("_")}
                full = r["paper RSM: full quadratic (15 terms)"]["nrmse"]
                best = min(r, key=lambda k: r[k]["nrmse"])
                st.write(f"- {label}: hide one run, predict it, repeat. The paper's 15-term RSM: error "
                         f"**{full}×** the data spread. Best: *{best}* at **{r[best]['nrmse']}×**. "
                         f"GP {r['GP (ML)']['nrmse']}×, neural network {r['neural network (ML)']['nrmse']}×.")
        st.caption("Lesson from 4 published studies: with 10–30 experiments, few physically meaningful terms "
                   "beat flexible models. That is why the AI is built on a physics backbone.")
