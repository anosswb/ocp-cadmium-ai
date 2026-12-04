"""Cadmium-Fate AI: decision dashboard.

Run:  streamlit run app/app.py      (works offline, CPU only)
"""
import os
# macOS: avoid a hang/crash when two OpenMP copies get loaded (conda + pip wheels)
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
import json, sys, warnings
from pathlib import Path
from dataclasses import replace

import streamlit as st
st.set_page_config(page_title="Cadmium-Fate AI", layout="wide", initial_sidebar_state="expanded")
_boot = st.empty()
_boot.info("Loading the models... (the first launch on a new laptop can take up to a minute)")

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ocpcd.simulator import (Rock, Controls, simulate, line_balance, cd_removal, chemical_yield,
                             BOUNDS, VARS, DEFAULT, REAL_PLANT)
from ocpcd.constants import DESTINATIONS, EU_SOIL_IMPROVER_CD, EPA_AG_RA226
from ocpcd.bo import Campaign, hybrid_proposal, unscale, DIM, true_optimum, run_strategy, true_outcome
from ocpcd.models import R_MODELS, R_BOUNDS, logit_interval

warnings.filterwarnings("ignore")
_boot.empty()

# ------------------------------------------------------------------ look
CO, INK, SOFT, RED, OK, LINE = "#1240E0", "#0F1424", "#4A5268", "#C62E25", "#0E7A4F", "#D3DAEA"
MODEL_STYLE = {  # key: (name, colour, dash)
    "physics": ("Textbook formula", "#5D6577", "dash"), "physfit": ("Formula refitted", "#8FA6E8", "solid"),
    "gp": ("Gaussian process", "#E8871E", "solid"), "xgb": ("XGBoost", "#9AA2B8", "solid"),
    "nn": ("Neural network", "#7B4FD6", "solid"), "hybrid": ("Hybrid (ours)", CO, "solid")}
LABELS = {"T_dec": "Temperature (°C)", "solids_dec": "Crystals grown (wt %)", "sulfate_dec": "Free sulfate (wt %)",
          "p2o5_dec": "Acid strength (wt % P2O5)", "silica_kg": "Silica added (kg/t P2O5)",
          "flyash_kg": "Fly ash added (kg/t P2O5)"}
SHORT = {"T_dec": "T °C", "solids_dec": "crystals %", "sulfate_dec": "sulfate %", "p2o5_dec": "P2O5 %",
         "silica_kg": "silica kg/t", "flyash_kg": "fly ash kg/t"}

st.markdown(f"""
<style>
.block-container {{padding-top:1.6rem;padding-bottom:3rem;max-width:1500px}}
h1,h2,h3,h4 {{letter-spacing:-0.01em}}
.hero {{background:{CO};color:#F7F8FB;padding:22px 28px;border-radius:4px;margin-bottom:14px}}
.hero h1 {{color:#F7F8FB;font-size:2.1rem;margin:0 0 4px 0;padding:0}}
.hero p {{color:#DDE5FF;margin:0;font-size:1.05rem}}
.kpi {{background:#FFFFFF;border:1px solid {LINE};border-left:6px solid {CO};padding:14px 16px;border-radius:3px;min-height:196px}}
.kpi.bad {{border-left-color:{RED}}} .kpi.good {{border-left-color:{OK}}} .kpi.neutral {{border-left-color:#9AA2B8}}
.kpi .lab {{font-size:.8rem;color:{SOFT};text-transform:uppercase;letter-spacing:.04em;font-weight:600}}
.kpi .val {{font-size:2.0rem;font-weight:700;color:{INK};line-height:1.15;margin:2px 0}}
.kpi .unit {{font-size:.85rem;font-weight:500;color:{SOFT};margin:-2px 0 6px 0}}
.kpi .sub {{font-size:.88rem;color:{SOFT}}}
.badge {{display:inline-block;font-size:.78rem;font-weight:700;padding:1px 8px;border-radius:2px;margin-top:4px}}
.badge.good {{background:#DDF3E8;color:{OK}}} .badge.bad {{background:#FBE1DF;color:{RED}}} .badge.neutral {{background:#E8EBF2;color:{SOFT}}}
.why {{background:#EAEFFD;border-left:5px solid {CO};padding:12px 16px;border-radius:2px;font-size:.97rem}}
.note {{font-size:.88rem;color:{SOFT}}}
div[data-testid="stTabs"] button p {{font-size:1.02rem;font-weight:600}}
</style>""", unsafe_allow_html=True)


def kpi(col, label, value, unit="", sub="", status="neutral", badge=None):
    b = f'<div class="badge {status}">{badge}</div>' if badge else ""
    col.markdown(f'<div class="kpi {status}"><div class="lab">{label}</div><div class="val">{value}</div><div class="unit">{unit}</div>'
                 f'<div class="sub">{sub}</div>{b}</div>', unsafe_allow_html=True)


def style(fig, h=380, **kw):
    fig.update_layout(height=h, template="plotly_white", font=dict(family="Inter, Arial, sans-serif", size=13, color=INK),
                      margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=-0.2, x=0),
                      paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", **kw)
    fig.update_xaxes(gridcolor="#E6EAF3", zeroline=False)
    fig.update_yaxes(gridcolor="#E6EAF3", zeroline=False)
    return fig


# ------------------------------------------------------------------ sidebar: scenario
with st.sidebar:
    st.markdown("### Scenario")
    preset = st.selectbox("Phosphate rock", ["Khouribga (published data)", "New ore: high Cd, low silica", "Custom"])
    rock = Rock() if preset != "New ore: high Cd, low silica" else Rock(cd=28.0, sio2_reactive=0.95)
    if preset == "Custom":
        rock = Rock(cd=st.slider("Cd in rock (mg/kg)", 5.0, 45.0, 15.5, 0.5),
                    sio2_reactive=st.slider("Reactive silica (wt %)", 0.5, 1.4, 1.1, 0.05),
                    ra226=st.slider("Radium-226 (Bq/kg)", 300.0, 1600.0, 1032.0, 10.0),
                    p2o5=st.slider("P2O5 in rock (wt %)", 27.0, 33.0, 30.5, 0.1))
    st.caption(f"Cd {rock.cd:g} mg/kg · reactive SiO2 {rock.sio2_reactive:g} % · Ra-226 {rock.ra226:g} Bq/kg")
    target = st.select_slider("Acid Cd target (mg Cd per kg P2O5)", options=[20.0, 30.0, 40.0, 60.0], value=20.0,
                              help="EU limit today: 60. Proposed path: 40, then 20 (OCP low-Cd grade).")
    with st.expander("Prices (example values, editable)"):
        econ = dict(price_p2o5=st.number_input("Value of P2O5 ($/t)", 300.0, 2000.0, 1000.0, 50.0),
                    hazwaste_cost=st.number_input("Separate sludge disposal ($/t wet)", 0.0, 1000.0, 250.0, 25.0),
                    heat_cost=st.number_input("Heating ($/t P2O5 per °C above 60)", 0.0, 3.0, 0.6, 0.1),
                    price_silica=st.number_input("Silica ($/t)", 0.0, 500.0, 150.0, 10.0),
                    price_flyash=st.number_input("Fly ash ($/t)", 0.0, 200.0, 20.0, 5.0))
    st.divider()
    st.caption("Runs offline on a laptop CPU. No GPU, no cloud.")

BOOK = replace(DEFAULT, **econ)            # what the AI knows: literature model + prices
PLANT = replace(REAL_PLANT, **econ)        # hidden "real plant" for the live campaign
ROCK_KEY = (rock.p2o5, rock.cd, rock.ra226, rock.u238, rock.tree, rock.sio2_reactive)
ECON_KEY = tuple(sorted(econ.items()))
CD_IN = simulate(rock, Controls(), BOOK)["cd_acid_in"]

st.markdown('<div class="hero"><h1>Cadmium-Fate AI</h1><p>Clean phosphoric acid with the fewest plant experiments, '
            'and see where the cadmium ends up: acid, gypsum or sludge.</p></div>', unsafe_allow_html=True)

tab_twin, tab_ai, tab_map, tab_lab, tab_proof = st.tabs(
    ["Plant twin", "AI optimiser · live", "Trade-off map", "Model lab", "Evidence"])


def cost_parts(o, ctl, p):
    return {"P2O5 lost in reactor": p.price_p2o5 * (100 - o["yield_pct"]) / 100,
            "P2O5 lost with Cd sludge": p.price_p2o5 * o["p2o5_loss_dec_pct"] / 100,
            "Heating": p.heat_cost * max(0.0, ctl["T_dec"] - 60),
            "Silica + fly ash": p.price_silica * ctl["silica_kg"] / 1000 + p.price_flyash * ctl["flyash_kg"] / 1000,
            "Sludge disposal": p.hazwaste_cost * o["haz_sludge_kg"] / 1000}


# ================================================================== 1 · twin
with tab_twin:
    left, right = st.columns([1, 2.3], gap="large")
    with left:
        st.markdown("#### Operating point")
        st.caption("Starts at UM6P’s published optimum (Mahloub 2026): 80 °C, 1.14 % crystals, 6 % sulfate.")
        ctl = {k: st.slider(LABELS[k], float(BOUNDS[k][0]), float(BOUNDS[k][1]), float(getattr(Controls(), k)),
                            step=round((BOUNDS[k][1] - BOUNDS[k][0]) / 100, 3), key=f"tw_{k}") for k in VARS}
        route = st.radio("Where does the Cd sludge go?", ["mix", "segregate"],
                         format_func=lambda r: "Back onto the gypsum stack" if r == "mix" else "Kept separate (small hazardous stream)")
    o = simulate(rock, Controls(**ctl, route=route), BOOK)
    o_alt = simulate(rock, Controls(**ctl, route="segregate" if route == "mix" else "mix"), BOOK)
    with right:
        k1, k2, k3, k4 = st.columns(4)
        ok_acid, ok_pg, ok_ra = o["cd_acid"] <= target, o["cd_pg"] <= EU_SOIL_IMPROVER_CD, o["ra_pg"] <= EPA_AG_RA226
        kpi(k1, "Cd in acid", f"{o['cd_acid']:.1f}", "mg/kg P2O5", f"target {target:.0f} · {o['cd_removal_pct']:.0f} % removed",
            "good" if ok_acid else "bad", "meets target" if ok_acid else "over target")
        kpi(k2, "Cd in gypsum", f"{o['cd_pg']:.2f}", "mg/kg", "EU farm limit 1.5", "good" if ok_pg else "bad",
            "under limit" if ok_pg else f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the limit")
        kpi(k3, "Radium-226 in gypsum", f"{o['ra_pg']:.0f}", "Bq/kg", "US EPA farm limit 370", "good" if ok_ra else "bad",
            "under limit" if ok_ra else "over limit")
        kpi(k4, "Cost of this setting", f"{o['cost_usd']:.1f}", "$ per t P2O5",
            f"other sludge route: {o_alt['cost_usd']:.1f}", "neutral", "costs that change with the knobs")
        st.write("")
        c1, c2 = st.columns([1.15, 1])
        with c1:
            ta, tp, ts = o["cd_to_acid_g"], o["cd_to_pg_g"], o["cd_to_sludge_g"]
            tot = ta + tp + ts
            labels = ["Cd in rock", "Product acid", "Gypsum stack"] + (["Separate sludge"] if route != "mix" else [])
            src, dst, val = [0, 0], [1, 2], [ta, tp]
            if route != "mix":
                src.append(0); dst.append(3); val.append(ts)
            fig = go.Figure(go.Sankey(
                node=dict(label=labels, pad=22, thickness=20, color=[INK, CO, RED, "#7B4FD6"][:len(labels)]),
                link=dict(source=src, target=dst, value=val,
                          color=["rgba(18,64,224,.35)", "rgba(198,46,37,.35)", "rgba(123,79,214,.35)"][:len(val)],
                          customdata=[f"{v:.1f} g per t P2O5 ({100 * v / tot:.0f} %)" for v in val],
                          hovertemplate="%{customdata}<extra></extra>")))
            st.plotly_chart(style(fig, 330, title="Where the cadmium goes (per tonne of P2O5)"), width="stretch")
        with c2:
            parts = cost_parts(o, ctl, BOOK)
            fig = go.Figure(go.Bar(y=list(parts), x=list(parts.values()), orientation="h", marker_color=CO,
                                   text=[f"{v:.1f} $" for v in parts.values()], textposition="outside", cliponaxis=False))
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(title="$ per tonne of P2O5", range=[0, max(parts.values()) * 1.3])
            st.plotly_chart(style(fig, 330, title=f"Cost breakdown: {o['cost_usd']:.1f} $ per t P2O5", showlegend=False),
                            width="stretch")
        rows = []
        for name, lim in DESTINATIONS.items():
            reasons = []
            if lim.get("cd_pg") is not None and o["cd_pg"] > lim["cd_pg"]:
                reasons.append(f"Cd {o['cd_pg']:.2f} > {lim['cd_pg']}")
            if lim.get("ra_pg") is not None and o["ra_pg"] > lim["ra_pg"]:
                reasons.append(f"Ra-226 {o['ra_pg']:.0f} > {lim['ra_pg']:.0f}")
            rows.append({"Gypsum use": name, "Allowed?": "yes" if not reasons else "no", "Why not": ", ".join(reasons) or "—"})
        st.markdown("**What can this gypsum be used for?**")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        if route == "mix" and not ok_pg:
            st.error(f"The acid is cleaner, but the gypsum now holds {o['cd_pg']:.1f} mg Cd/kg, "
                     f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the EU farm limit. The cadmium was moved, not removed. "
                     f"Keeping the sludge separate keeps the gypsum at {o_alt['cd_pg']:.2f} for "
                     f"{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ per tonne of P2O5.")
        if not ok_ra:
            st.warning("Radium-226 blocks farm use of this gypsum whatever we do with cadmium. Fly ash lowers it by "
                       "about 30 % (Arhouni 2026); try the fly-ash slider.")


# ================================================================== 2 · AI campaign
@st.cache_data(show_spinner=False)
def cached_optimum(rock_key, econ_key, route, target):
    x, f = true_optimum(Rock(*rock_key), replace(REAL_PLANT, **dict(econ_key)), route, target)
    return x, float(f)


@st.cache_data(show_spinner=False)
def cached_rsm(rock_key, econ_key, route, target, seed):
    curve, _ = run_strategy("rsm", Rock(*rock_key), replace(REAL_PLANT, **dict(econ_key)), budget=30, route=route,
                            target=target, seed=seed, rsm_init=30)
    n, v, ok = curve[-1]
    return float(v) if ok else None


def new_campaign(route, seed):
    camp = Campaign(rock, PLANT, route, target, book=BOOK, seed=seed)
    for x in unscale(qmc.Sobol(DIM, scramble=True, seed=seed).random(6)):
        camp.run(x[None])
    st.session_state.ai = dict(camp=camp, log=["start design"] * 6, rng=np.random.default_rng(1000 + seed),
                               key=(ROCK_KEY, ECON_KEY, target, route, seed), curve=[], next=None)
    _score()


def _score():
    s = st.session_state.ai
    tv, ok = s["camp"].true_value(s["camp"].recommend())
    s["curve"].append((len(s["camp"].X), tv if ok else None))


def ai_step(n=1):
    s = st.session_state.ai
    for _ in range(n):
        prop = hybrid_proposal(s["camp"], s["rng"])
        s["camp"].run(prop["x"])
        s["log"].append("AI")
        _score()
    s["next"] = hybrid_proposal(s["camp"], np.random.default_rng(len(s["camp"].X)))


with tab_ai:
    st.markdown("#### The AI runs the experiments. Can it find the cheapest setting that meets the Cd target?")
    st.markdown('<div class="note">The plant behind this tab is a <b>hidden “real plant”</b>: different constants, '
                'chemistry the AI’s formula doesn’t contain (reaction speed, a phase change, a removal ceiling) and 3 % '
                'measurement noise. The AI only sees the results of the experiments it runs. Cost is in $ per tonne of P2O5.</div>',
                unsafe_allow_html=True)
    st.write("")
    a1, a2, a3, a4, a5 = st.columns([1.3, 0.7, 1.2, 1.1, 1.1])
    route_ai = a1.radio("Sludge route", ["segregate", "mix"], horizontal=True, key="route_ai",
                        format_func=lambda r: "kept separate" if r == "segregate" else "onto the stack")
    seed = int(a2.number_input("Seed", 0, 999, 7))
    if a3.button("New campaign", type="primary", width="stretch"):
        with st.spinner("Running the 6 starting experiments..."):
            new_campaign(route_ai, seed)
            ai_step(0)
    has = "ai" in st.session_state and st.session_state.ai["key"] == (ROCK_KEY, ECON_KEY, target, route_ai, seed)
    if a4.button("AI: next experiment", disabled=not has, width="stretch"):
        with st.spinner("Learning and choosing..."):
            ai_step(1)
    if a5.button("AI: run 5 more", disabled=not has, width="stretch"):
        with st.spinner("Learning and choosing, 5 times..."):
            ai_step(5)
    if not has:
        st.info("Press **New campaign** to start. The AI then picks each next experiment itself.")
    else:
        s = st.session_state.ai
        camp = s["camp"]
        opt_x, opt_cost = cached_optimum(ROCK_KEY, ECON_KEY, route_ai, target)
        cost_m, cd_m = camp.observed()
        feas = cd_m <= target
        rec = camp.recommend()
        tv, ok = camp.true_value(rec)
        nxt = s["next"]
        gap = tv - opt_cost if ok else None
        k1, k2, k3, k4 = st.columns(4)
        kpi(k1, "Experiments run", f"{len(camp.X)}", "", f"{s['log'].count('AI')} chosen by the AI", "neutral")
        kpi(k2, "Best setting found", f"{tv:.1f}" if ok else "—", "$ per t P2O5",
            "meets the Cd target" if ok else "no setting meets the target yet", "good" if ok else "bad")
        kpi(k3, "Gap to the true best", f"{gap:.1f}" if ok else "—", "$ per t",
            f"true best {opt_cost:.1f} (hidden from the AI)", "good" if ok and gap <= 5 else "neutral",
            "within 5 $: found" if ok and gap <= 5 else None)
        if nxt:
            kpi(k4, "Next test: expected saving", f"{nxt['expected_saving']:.1f}", "$ per t",
                f"chance it meets the Cd target: {100 * nxt['p_feasible']:.0f} %", "neutral")
        st.write("")
        g1, g2 = st.columns([1.25, 1], gap="large")
        with g1:
            cv = pd.DataFrame(s["curve"], columns=["n", "cost"])
            fig = go.Figure()
            fig.add_hline(y=opt_cost, line=dict(color=OK, dash="dot"), annotation_text="true best (hidden)",
                          annotation_position="bottom right")
            fig.add_scatter(x=cv.n, y=cv.cost, mode="lines+markers", name="AI: best setting so far",
                            line=dict(color=CO, width=3), marker=dict(size=8))
            if st.checkbox("Compare with classic RSM (30 planned runs)", value=False, key="cmp_rsm"):
                with st.spinner("Running a 30-experiment RSM campaign..."):
                    r = cached_rsm(ROCK_KEY, ECON_KEY, route_ai, target, seed)
                if r is not None:
                    fig.add_scatter(x=[30], y=[r], mode="markers+text", name="RSM after 30 runs",
                                    marker=dict(size=14, color="#9AA2B8", symbol="diamond"),
                                    text=[f"RSM: {r:.0f}"], textposition="top center")
                else:
                    st.caption("RSM found no setting meeting the target in 30 runs.")
            fig.update_xaxes(title="plant experiments", range=[0, max(31, len(camp.X) + 2)])
            fig.update_yaxes(title="true cost of best setting ($ per t P2O5)")
            st.plotly_chart(style(fig, 360, title="Progress"), width="stretch")
        with g2:
            if nxt:
                st.markdown("**Next experiment the AI proposes**")
                st.dataframe(pd.DataFrame([{SHORT[k]: round(float(v), 2) for k, v in zip(VARS, nxt["x"][0])}]),
                             hide_index=True, width="stretch")
                st.markdown(
                    f'<div class="why"><b>Why this one?</b> The AI scored {nxt["n_candidates"]:,} possible settings. '
                    f'For each it imagined 64 versions of the plant that fit the {len(camp.X)} results so far, and ran '
                    f'each through the mass balance. This setting has the best expected saving: '
                    f'<b>{nxt["expected_saving"]:.1f} $/t</b> below the current best ({nxt["incumbent"]:.1f}), with a '
                    f'<b>{100 * nxt["p_feasible"]:.0f} %</b> chance of meeting the Cd target. Predicted: '
                    f'{nxt["cost_mu"]:.1f} $/t, acid Cd {nxt["cd_mu"]:.1f} mg/kg P2O5.</div>', unsafe_allow_html=True)
        st.markdown("**What the AI has learned: Cd removal vs crystal dose**")
        show_truth = st.checkbox("Reveal the hidden real plant", value=False, key="truth")
        if nxt:
            mR = nxt["models"][0]
            ref = rec if rec is not None else camp.X[np.argmin(cost_m)]
            sgrid = np.linspace(BOUNDS["solids_dec"][0], BOUNDS["solids_dec"][1], 120)
            Q = np.c_[np.full(120, ref[0]), sgrid, np.full(120, ref[2]), np.full(120, ref[3])]
            lo, hi = logit_interval(mR, Q)
            fig = go.Figure()
            fig.add_scatter(x=np.r_[sgrid, sgrid[::-1]], y=100 * np.r_[hi, lo[::-1]], fill="toself",
                            fillcolor="rgba(18,64,224,.15)", line=dict(width=0), name="AI 90 % error band", hoverinfo="skip")
            fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], DEFAULT), mode="lines",
                            line=dict(color="#5D6577", dash="dash"), name="textbook formula")
            fig.add_scatter(x=sgrid, y=100 * mR.predict(Q), mode="lines", line=dict(color=CO, width=3), name="AI prediction")
            if show_truth:
                fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], PLANT), mode="lines",
                                line=dict(color=INK, dash="dot", width=2), name="hidden real plant")
            span = R_BOUNDS[[0, 2, 3], 1] - R_BOUNDS[[0, 2, 3], 0]
            near = np.all(np.abs((camp.X[:, [0, 2, 3]] - ref[[0, 2, 3]]) / span) < 0.25, 1)
            fig.add_scatter(x=camp.X[:, 1], y=100 * camp.R, mode="markers", name="experiments (faded: other T, sulfate, acid)",
                            marker=dict(size=10, color=[INK if n else "#B9C0D3" for n in near], line=dict(color="#FFF", width=1)))
            need = 100 * (1 - target / max(CD_IN, 1e-9))
            fig.add_hline(y=need, line=dict(color=RED, width=2), annotation_text=f"removal needed for {target:.0f} mg/kg",
                          annotation_position="bottom right")
            fig.update_xaxes(title="crystals grown (wt %)")
            fig.update_yaxes(title="Cd removed (%)", range=[0, 100])
            st.plotly_chart(style(fig, 380, title=f"Slice at {ref[0]:.0f} °C, {ref[2]:.1f} % sulfate, {ref[3]:.1f} % P2O5"),
                            width="stretch")
        log = pd.DataFrame({"#": np.arange(1, len(camp.X) + 1), "chosen by": s["log"],
                            **{SHORT[k]: np.round(camp.X[:, i], 2) for i, k in enumerate(VARS)},
                            "Cd removed %": np.round(100 * camp.R, 1), "yield %": np.round(camp.Y, 1),
                            "acid Cd": np.round(cd_m, 1), "cost $/t": np.round(cost_m, 1),
                            "meets target": np.where(feas, "yes", "no")})
        with st.expander(f"Experiment log ({len(camp.X)} runs, as the lab measured them)"):
            st.dataframe(log.iloc[::-1], hide_index=True, width="stretch")
        if ok:
            o_rec = true_outcome(rock, rec, PLANT, route_ai)
            st.success(f"**Current recommendation:** {', '.join(f'{SHORT[k]} {v:.2f}' for k, v in zip(VARS, rec))}. "
                       f"True cost {tv:.1f} $ per t P2O5 (gap {gap:.1f}); acid Cd {o_rec['cd_acid'][0]:.1f} mg/kg P2O5; "
                       f"gypsum Cd {o_rec['cd_pg'][0]:.2f} mg/kg.")


# ================================================================== 3 · trade-off map
@st.cache_data(show_spinner=False)
def cloud(rock_key, econ_key, n=12000, seed=0):
    rk, p = Rock(*rock_key), replace(DEFAULT, **dict(econ_key))
    rng = np.random.default_rng(seed)
    lo = np.array([BOUNDS[k][0] for k in VARS]); hi = np.array([BOUNDS[k][1] for k in VARS])
    X = lo + rng.random((n, len(VARS))) * (hi - lo)
    R = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], p)
    y = np.array([chemical_yield(a, rk.sio2_reactive, p) for a in X[:, 4]])
    out = []
    for route in ("mix", "segregate"):
        o_ = line_balance(rk, X, R, y, route, p)
        out.append(pd.DataFrame(dict(route=route, cd_acid=o_["cd_acid"], cost=o_["cost_usd"], cd_pg=o_["cd_pg"])))
    return pd.concat(out)


def pareto(df):
    d = df.sort_values("cd_acid")
    best, keep = np.inf, []
    for c in d.cost:
        keep.append(c < best); best = min(best, c)
    return d[np.array(keep)]


with tab_map:
    st.markdown("#### Clean acid, cost, clean gypsum: every possible setting at once")
    df = cloud(ROCK_KEY, ECON_KEY)
    fig = go.Figure()
    for route, color, name in (("mix", RED, "sludge onto the stack"), ("segregate", CO, "sludge kept separate")):
        d = df[df.route == route]
        fig.add_scattergl(x=d.cd_acid, y=d.cost, mode="markers", marker=dict(size=3, color=color, opacity=.07),
                          name=f"all settings: {name}", hoverinfo="skip")
        p_ = pareto(d)
        fig.add_scatter(x=p_.cd_acid, y=p_.cost, mode="lines", line=dict(color=color, width=4), name=f"best trade-off: {name}",
                        customdata=p_.cd_pg, hovertemplate="acid Cd %{x:.1f} mg/kg P2O5<br>cost %{y:.1f} $/t<br>"
                                                          "gypsum Cd %{customdata:.2f} mg/kg<extra></extra>")
    fig.add_vline(x=target, line=dict(color=INK, dash="dash"), annotation_text=f"target {target:.0f}")
    fig.update_xaxes(title="Cd left in the acid (mg per kg P2O5)", range=[0, max(70, target + 10)])
    fig.update_yaxes(title="cost ($ per tonne P2O5)")
    st.plotly_chart(style(fig, 520), width="stretch")
    pm, ps = pareto(df[df.route == "mix"]), pareto(df[df.route == "segregate"])
    at = lambda p_: p_[p_.cd_acid <= target].sort_values("cost").iloc[0] if (p_.cd_acid <= target).any() else None
    m_, s_ = at(pm), at(ps)
    if m_ is not None and s_ is not None:
        c1, c2, c3 = st.columns(3)
        kpi(c1, "Cheapest at target, onto the stack", f"{m_.cost:.1f}", "$ per t", f"gypsum Cd {m_.cd_pg:.2f} mg/kg",
            "bad" if m_.cd_pg > EU_SOIL_IMPROVER_CD else "good")
        kpi(c2, "Cheapest at target, kept separate", f"{s_.cost:.1f}", "$ per t", f"gypsum Cd {s_.cd_pg:.2f} mg/kg",
            "bad" if s_.cd_pg > EU_SOIL_IMPROVER_CD else "good")
        kpi(c3, "Price of clean gypsum", f"{s_.cost - m_.cost:+.1f}", "$ per t P2O5", "difference between the two routes",
            "neutral")
    st.caption("Uses the AI’s own model (literature constants). Hover a line to read the gypsum Cd of each best trade-off.")


# ================================================================== 4 · model lab
@st.cache_data(show_spinner=False)
def lab(n, seed, kind):
    rng = np.random.default_rng(seed)
    box_tr, box_te = R_BOUNDS.copy(), R_BOUNDS.copy()
    if kind != "same range":
        box_tr[0, 1], box_tr[1, 1] = 80, 4.0
        box_te[0, 0], box_te[1, 0] = 80, 4.0
    smp = lambda m, b: b[:, 0] + rng.random((m, 4)) * (b[:, 1] - b[:, 0])
    tru = lambda X: cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], REAL_PLANT)
    Xtr = smp(n, box_tr); ytr = np.clip(tru(Xtr) * (1 + 0.03 * rng.standard_normal(n)), 1e-3, .999)
    Xte = smp(600, box_te); yte = tru(Xte)
    sl = np.linspace(.3, 7, 100)
    Xs = np.c_[np.full(100, 78.0), sl, np.full(100, 5.0), np.full(100, 52.0)]
    rows, slices = [], {}
    for name in MODEL_STYLE:
        try:
            m = R_MODELS[name]().fit(Xtr, ytr)
        except Exception:          # e.g. xgboost missing libomp on a Mac: skip that model, keep the demo alive
            continue
        p = m.predict(Xte); lo, hi = logit_interval(m, Xte)
        cov = float(np.mean((lo <= yte) & (yte <= hi))) if np.any(hi > lo) else None
        rows.append(dict(model=MODEL_STYLE[name][0], key=name, mae=100 * float(np.mean(np.abs(p - yte))), cov=cov))
        slices[name] = m.predict(Xs)
    return pd.DataFrame(rows), slices, sl, tru(Xs)


with tab_lab:
    st.markdown("#### Train every model on the same few experiments, then test it on 600 it has never seen")
    l1, l2, l3 = st.columns([2, 0.8, 1.6])
    n_tr = l1.slider("Number of training experiments", 6, 40, 10)
    lab_seed = int(l2.number_input("Seed", 0, 999, 3, key="lab_seed"))
    test_kind = l3.radio("Test on", ["same range", "conditions never tried"], horizontal=True)
    with st.spinner("Training 6 models..."):
        res, slices, sl, tslice = lab(n_tr, lab_seed, test_kind)
    c1, c2 = st.columns([1, 1.15], gap="large")
    with c1:
        r = res.sort_values("mae", ascending=False)
        fig = go.Figure(go.Bar(y=r.model, x=r.mae, orientation="h", marker_color=[MODEL_STYLE[k][1] for k in r.key],
                               text=[f"{v:.1f}" for v in r.mae], textposition="outside", cliponaxis=False))
        fig.update_xaxes(title="average error (% points of Cd removed)", range=[0, r.mae.max() * 1.25])
        st.plotly_chart(style(fig, 330, title="Prediction error (lower is better)", showlegend=False), width="stretch")
        cov = res.dropna(subset=["cov"])
        st.markdown("**Do the 90 % error bars contain the truth 90 % of the time?**")
        st.dataframe(pd.DataFrame({"model": cov.model, "error bars contain truth": [f"{100 * v:.0f} %" for v in cov["cov"]],
                                   "verdict": ["honest" if v >= .8 else "over-confident" for v in cov["cov"]]}),
                     hide_index=True, width="stretch")
    with c2:
        fig = go.Figure()
        fig.add_scatter(x=sl, y=100 * tslice, mode="lines", line=dict(color=INK, width=3, dash="dot"), name="hidden real plant")
        for k in ("physics", "nn", "gp", "hybrid"):
            if k not in slices:
                continue
            nm, col, dash = MODEL_STYLE[k]
            fig.add_scatter(x=sl, y=100 * slices[k], mode="lines", name=nm,
                            line=dict(color=col, dash=dash, width=4 if k == "hybrid" else 2))
        fig.update_xaxes(title="crystals grown (wt %)")
        fig.update_yaxes(title="Cd removed (%)", range=[0, 100])
        st.plotly_chart(style(fig, 420, title="What each model believes (slice at 78 °C, 5 % sulfate, 52 % P2O5)"),
                        width="stretch")
    st.caption("Same hidden plant as the AI campaign. Neural network = 5 small networks averaged, trained on this CPU in under a second.")

# ================================================================== 5 · evidence
with tab_proof:
    st.markdown("#### The benchmark (30 repetitions) and the checks on real published data")
    e1, e2 = st.columns(2, gap="large")
    acc = ROOT / "results" / "accuracy_summary.csv"
    if acc.exists():
        a = pd.read_csv(acc)
        with e1:
            tk = st.radio("Accuracy test", ["in_domain", "extrapolation"], horizontal=True,
                          format_func=lambda t: "inside the explored range" if t == "in_domain" else "conditions never tried")
            fig = go.Figure()
            for k, (nm, col, dash) in MODEL_STYLE.items():
                d = a[(a.test == tk) & (a.model == k)]
                fig.add_scatter(x=d.n, y=d.mae, mode="lines+markers", name=nm,
                                line=dict(color=col, dash=dash, width=4 if k == "hybrid" else 2))
            fig.update_xaxes(title="training experiments")
            fig.update_yaxes(title="average error (% points)", type="log", tickvals=[1, 2, 5, 10, 20, 50])
            st.plotly_chart(style(fig, 420, title="Prediction error vs amount of data"), width="stretch")
    bo_raw = ROOT / "results" / "bo_raw.json"
    if bo_raw.exists():
        d = json.loads(bo_raw.read_text())
        with e2:
            st.markdown('<div class="note" style="padding:8px 0 14px 0">Optimisation: 40 experiments on the Khouribga rock</div>',
                        unsafe_allow_html=True)
            fig = go.Figure()
            names = {"random": ("Random", "#B9C0D3"), "rsm": ("Classic RSM", "#9AA2B8"),
                     "gp_bo": ("Pure-ML optimiser", "#E8871E"), "hybrid": ("Hybrid AI (ours)", CO)}
            for m, (nm, col) in names.items():
                runs = [r for r in d["runs"] if r["scenario"] == "static" and r["method"] == m]
                M = np.full((len(runs), 40), 200.0)
                for i, r in enumerate(runs):
                    for n, reg, okk in r["regret"]:
                        if n <= 40 and reg is not None and okk:
                            M[i, n - 1] = min(reg, 200)
                fig.add_scatter(x=np.arange(1, 41), y=np.median(M, 0), mode="lines", name=nm,
                                line=dict(color=col, width=4 if m == "hybrid" else 2))
            fig.add_hline(y=5, line=dict(color=INK, dash="dot"))
            fig.add_annotation(x=40, y=np.log10(5), text="within 5 $/t", showarrow=False, xanchor="right", yanchor="bottom")
            fig.update_xaxes(title="plant experiments")
            fig.update_yaxes(title="gap to true best ($ per t P2O5)", type="log", range=[np.log10(1.5), np.log10(260)],
                             tickvals=[2, 5, 10, 20, 50, 100, 200], ticktext=["2", "5", "10", "20", "50", "100", "none yet"])
            st.plotly_chart(style(fig, 420, title="How fast each method finds the best setting (median of 30)"),
                            width="stretch")
    rv = ROOT / "results" / "real_validation.json"
    if rv.exists():
        v = json.loads(rv.read_text())
        st.markdown("**Checks against real published data**")
        rows = [dict(study="Mahloub 2026 (UM6P)", test="formula set on one published point predicts the other",
                     result=f"{v['V1_mahloub']['held_out_point']['model']['6.0']} % vs 94.67 % published")]
        b = v["V2_bounou_LOO"]["Cd"]
        rows.append(dict(study="Bounou 2013, 9 runs", test="hide one run, predict it",
                         result=f"paper’s model {b['paper model: full interactions']['nrmse']}× the data spread; "
                                f"average alone {b['mean (no model)']['nrmse']}×"))
        for key, label in (("V5_bchitou_LOO", "Bchitou 1996, 31 runs"), ("V6_hajem_LOO", "Hajem 2010, 32 runs")):
            if key in v:
                r_ = {k: x for k, x in v[key].items() if not k.startswith("_")}
                simp = min(x["nrmse"] for k, x in r_.items() if "simplified" in k)
                rows.append(dict(study=label, test="hide one run, predict it",
                                 result=f"15-term RSM {r_['paper RSM: full quadratic (15 terms)']['nrmse']}×, 3-term {simp}×, "
                                        f"GP {r_['GP (ML)']['nrmse']}×, neural net {r_['neural network (ML)']['nrmse']}×"))
        c4 = v["V4_arhouni_calibration"]["no additive"]
        rows.append(dict(study="Arhouni 2026", test="twin calibration (not a validation)",
                         result=f"gypsum Cd {c4['pg_cd'][1]} vs {c4['pg_cd'][0]}, Ra-226 {c4['pg_ra'][1]} vs {c4['pg_ra'][0]}"))
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("× = leave-one-out error divided by the spread of the data; below 1 beats guessing the average. "
                   "Lesson: with 10–30 experiments, a few meaningful terms beat flexible models.")
    with st.expander("Sources (every number traced)"):
        src = ROOT / "SOURCES.md"
        if src.exists():
            st.markdown(src.read_text())
