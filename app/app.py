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
st.set_page_config(page_title="Cadmium-Fate AI", page_icon=str(Path(__file__).parent / "static" / "favicon.png"),
                   layout="wide", initial_sidebar_state="collapsed")
_boot = st.empty()
_boot.caption("Loading the models… the first launch on a new laptop can take up to a minute.")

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

# ================================================================== design tokens
# Direction: a plant control room / lab notebook, not an "AI product".
# Chalk = phosphogypsum, ink = instrument text, cadmium pigments (yellow -> orange) are the only colour.
INK, INK2, INK3 = "#1A1A17", "#55524A", "#6B675D"           # primary / secondary / tertiary text (all >= 4.5:1 on chalk)
PLANE, SURF, LINE, GRID, AXIS = "#F1EFE9", "#FBFAF7", "#D9D5CB", "#ECE9E2", "#BDB8AC"
ACC = "#D9480F"                                             # cadmium orange = "ours" in every chart
CDY = "#F2B200"                                             # cadmium yellow = only the selected-tab underline
S2, S3, S4, S5, GRAY = "#1F6FB2", "#2A9D57", "#B07D00", "#7A4FB0", "#8F8A7E"   # validated categorical slots
OK_T, OK_BG, BAD_T, BAD_BG = "#1E6B2E", "#E6EFE2", "#A3221A", "#F6E4DF"        # status (reserved)
FONT = "'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, Menlo, monospace"

MODEL_STYLE = {  # key: (name, colour, dash)  — colour follows the model everywhere
    "physics": ("Textbook formula", GRAY, "dash"), "physfit": ("Formula refitted", S3, "solid"),
    "gp": ("Gaussian process", S2, "solid"), "xgb": ("Gradient-boosted trees", S4, "solid"),
    "nn": ("Neural network", S5, "solid"), "hybrid": ("Hybrid (ours)", ACC, "solid")}
ROUTE = {"segregate": ("Sludge kept separate", ACC), "mix": ("Sludge onto the stack", S2)}
LABELS = {"T_dec": "Temperature", "solids_dec": "Crystals grown", "sulfate_dec": "Free sulfate",
          "p2o5_dec": "Acid strength", "silica_kg": "Silica added", "flyash_kg": "Fly ash added"}
UNITS = {"T_dec": "°C", "solids_dec": "wt %", "sulfate_dec": "wt %", "p2o5_dec": "wt % P2O5",
         "silica_kg": "kg/t P2O5", "flyash_kg": "kg/t P2O5"}
FMT = {"T_dec": "%.0f °C", "solids_dec": "%.2f %%", "sulfate_dec": "%.1f %%", "p2o5_dec": "%.1f %%",
       "silica_kg": "%.1f kg/t", "flyash_kg": "%.1f kg/t"}
SHORT = {"T_dec": "T °C", "solids_dec": "crystals %", "sulfate_dec": "sulfate %", "p2o5_dec": "P2O5 %",
         "silica_kg": "silica kg/t", "flyash_kg": "fly ash kg/t"}

st.markdown(f"""
<style>
header[data-testid="stHeader"], [data-testid="stSidebarCollapsedControl"], footer {{display:none !important}}
.block-container {{padding:0 2rem 4rem; max-width:1480px}}
html, body, [class*="st-"] {{-webkit-font-smoothing:antialiased}}
h1,h2,h3,h4 {{letter-spacing:-0.01em; font-weight:600}}
p, li {{text-wrap:pretty}}
.mono {{font-family:{MONO}; font-variant-numeric:tabular-nums}}

/* ---- top bar: one line, brand left, live readouts right */
.topbar {{display:flex; align-items:center; justify-content:space-between; gap:24px; flex-wrap:wrap;
          padding:16px 0 14px; border-bottom:1px solid {LINE}}}
.brand {{display:flex; align-items:center; gap:12px; min-width:0}}
.brand svg {{flex:none}}
.brand b {{font-size:1.06rem; font-weight:600; color:{INK}; letter-spacing:-0.01em; white-space:nowrap}}
.brand i {{width:1px; height:18px; background:{LINE}; flex:none}}
.brand span {{color:{INK2}; font-size:.9rem; white-space:nowrap}}
.readouts {{display:flex; align-items:stretch}}
.ro {{padding:0 18px; border-left:1px solid {LINE}}}
.ro:first-child {{border-left:none}}
.ro span {{display:block; font-size:.75rem; color:{INK2}; line-height:1.3}}
.ro b {{font-family:{MONO}; font-weight:500; font-size:1.06rem; color:{INK}; font-variant-numeric:tabular-nums}}
.ro b small {{font-family:{FONT}; font-size:.75rem; color:{INK2}; font-weight:400; margin-left:4px}}
.ro .live {{display:inline-block; width:8px; height:8px; background:#2E8B3E; margin-right:7px; vertical-align:1px}}

/* ---- scenario row: a toolbar under the top bar, no card */
[class*="st-key-bar_scenario"] {{padding:10px 0 2px; border-bottom:1px solid {LINE}}}
[data-testid="stWidgetLabel"] p {{font-size:.8rem !important; font-weight:500; color:{INK2}}}

/* ---- tabs: underline navigation, cadmium-yellow marker */
[role="tablist"] {{gap:28px !important; border-bottom:1px solid {LINE} !important; box-shadow:none !important; margin:6px 0 18px}}
[data-testid="stTab"] {{height:48px; padding:0 2px !important; margin:0 !important; background:transparent !important;
                        border-radius:0; box-shadow:none; transition:box-shadow .15s}}
[data-testid="stTab"] p {{font-size:.95rem !important; font-weight:500; color:{INK2}; margin:0}}
[data-testid="stTab"]:hover p {{color:{INK}}}
[data-testid="stTab"][aria-selected="true"] {{box-shadow:inset 0 -3px 0 {CDY}}}
[data-testid="stTab"][aria-selected="true"] p {{color:{INK} !important; font-weight:600}}
.react-aria-SelectionIndicator {{display:none !important}}
[data-testid="stTabs"] > div:first-child {{box-shadow:none !important}}

/* ---- panels: any container whose key starts with "card" */
[class*="st-key-card"] {{background:{SURF}; border:1px solid {LINE}; border-radius:6px; padding:18px 20px 12px}}
[class*="st-key-bar_"]:not([class*="st-key-bar_scenario"]) {{padding:0 0 14px; border-bottom:1px solid {LINE}}}
[data-testid="stMarkdownContainer"] p.ct {{font-weight:600; font-size:1rem !important; color:{INK}; margin:0}}
[data-testid="stMarkdownContainer"] p.cs {{color:{INK2}; font-size:.86rem !important; margin:2px 0 10px; max-width:90ch}}

/* ---- readout strip: one panel, cells split by hairlines (no box-in-box) */
[class*="st-key-strip"] {{background:{SURF}; border:1px solid {LINE}; border-radius:6px; padding:16px 0 20px}}
[class*="st-key-strip"] [data-testid="stHorizontalBlock"] {{gap:0 !important}}
[class*="st-key-strip"] [data-testid="stColumn"] + [data-testid="stColumn"] .tile {{border-left:1px solid {LINE}}}
.tile {{padding:0 20px; height:100%}}
.tile .l {{color:{INK2}; font-size:.84rem; font-weight:500}}
.tile .v {{font-family:{MONO}; font-size:2rem; font-weight:500; letter-spacing:-0.02em; color:{INK}; line-height:1.15; margin:6px 0 0;
          font-variant-numeric:tabular-nums}}
.tile .v small {{font-family:{FONT}; font-size:.8rem; font-weight:400; color:{INK2}; letter-spacing:0; margin-left:6px}}
.tile .n {{color:{INK2}; font-size:.84rem; line-height:1.4; margin-top:4px}}
.meter {{position:relative; height:4px; background:{GRID}; margin:14px 0 5px}}
.meter .f {{position:absolute; left:0; top:0; bottom:0}}
.meter .f.ok {{background:#2E8B3E}} .meter .f.bad {{background:#C23B2E}}
.meter .lim {{position:absolute; top:-5px; width:2px; height:14px; background:{INK}}}
.mscale {{display:flex; justify-content:space-between; font-family:{MONO}; font-size:.72rem; color:{INK3}}}
.chip {{display:inline-flex; align-items:center; gap:6px; font-size:.78rem; font-weight:600; padding:2px 8px; border-radius:3px;
        margin-top:10px; border:1px solid}}
.chip.ok {{background:{OK_BG}; color:{OK_T}; border-color:#B9D3B2}} .chip.bad {{background:{BAD_BG}; color:{BAD_T}; border-color:#E8BDB4}}
.chip.info {{background:{PLANE}; color:{INK}; border-color:{LINE}}}

/* ---- callouts: a rule on the left, never colour alone (always a bold lead) */
.callout {{border-radius:3px; padding:12px 16px; font-size:.93rem; line-height:1.55; border-left:3px solid}}
.callout b {{font-weight:600}}
.callout.bad {{background:#F7E8E4; border-color:#C23B2E; color:#4E150F}}
.callout.ok {{background:#E9F1E6; border-color:#2E8B3E; color:#163A1C}}
.callout.info {{background:{SURF}; border-color:{INK}; color:{INK}; box-shadow:inset 0 0 0 1px {LINE}}}
.callout.warn {{background:{SURF}; border-color:{INK}; color:{INK}; box-shadow:inset 0 0 0 1px {LINE}}}

/* ---- list rows with a status chip */
.dest {{display:grid; grid-template-columns:1fr auto; gap:2px 12px; align-items:center; padding:10px 0; border-top:1px solid {GRID}}}
.dest:first-of-type {{border-top:none}}
.dest .d {{font-weight:500; font-size:.93rem}} .dest .r {{grid-column:1/3; color:{INK2}; font-size:.83rem}}
.dest .chip {{margin:0}}
.sw {{display:inline-block; width:10px; height:10px; margin-right:8px; vertical-align:0}}

/* ---- the run ticket: the AI's next experiment, written like a lab work order */
.ticket {{border:1px solid {INK}; border-radius:4px; background:{SURF}; overflow:hidden}}
.ticket .th {{display:flex; min-height:40px; justify-content:space-between; align-items:center; background:{INK}; color:#fff; padding:9px 16px;
             font-family:{MONO}; font-size:.82rem; font-weight:600; letter-spacing:.03em}}
.ticket .grid {{display:grid; grid-template-columns:repeat(3,1fr)}}
.ticket .grid > div {{padding:11px 16px; border-top:1px solid {LINE}}}
.ticket .grid > div:not(:nth-child(3n+1)) {{border-left:1px solid {LINE}}}
.ticket .k {{color:{INK2}; font-size:.78rem}}
.ticket .x {{font-family:{MONO}; font-weight:500; font-size:1.15rem; color:{INK}; font-variant-numeric:tabular-nums}}
.ticket .x small {{font-family:{FONT}; color:{INK2}; font-weight:400; font-size:.74rem; margin-left:4px}}
.ticket .tf {{display:grid; grid-template-columns:repeat(3,1fr); border-top:1px solid {INK}; background:{PLANE}}}
.ticket .tf > div {{padding:10px 16px}} .ticket .tf > div + div {{border-left:1px solid {LINE}}}
.ticket .tf b {{display:block; font-family:{MONO}; font-weight:600; font-size:1.05rem}}
.ticket .tf span {{font-size:.76rem; color:{INK2}}}
.why {{font-size:.9rem; line-height:1.55; color:{INK2}; margin:12px 2px 0}}
.why b {{color:{INK}; font-weight:600}}

/* ---- empty state */
.empty {{padding:30px 32px; border:1px solid {LINE}; border-radius:6px; background:{SURF}}}
.empty h3 {{margin:0 0 6px; font-size:1.2rem}} .empty p {{color:{INK2}; margin:0 0 18px; max-width:72ch}}
.steps {{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); border-top:1px solid {LINE}}}
.steps > div {{padding:14px 20px 4px 0; font-size:.9rem; color:{INK2}}}
.steps > div + div {{padding-left:20px; border-left:1px solid {LINE}}}
.steps b {{display:block; color:{INK}; font-weight:600; margin-bottom:3px}}
.steps b em {{font-family:{MONO}; font-style:normal; color:{INK2}; margin-right:8px}}

/* ---- buttons: ink primary, hairline secondary, 44px targets */
button[data-testid="stBaseButton-primary"] {{background:{INK} !important; color:#fff !important; border:1px solid {INK} !important;
        font-weight:500 !important; min-height:44px; border-radius:4px !important; box-shadow:none !important;
        transition:background .15s ease, transform .1s ease !important}}
button[data-testid="stBaseButton-primary"]:hover {{background:#3A3833 !important}}
button[data-testid="stBaseButton-secondary"], button[data-testid="stPopoverButton"] {{background:{SURF} !important; color:{INK} !important;
        border:1px solid {AXIS} !important; font-weight:500 !important; min-height:44px; border-radius:4px !important; box-shadow:none !important;
        transition:border-color .15s ease, background .15s ease, transform .1s ease !important}}
button[data-testid="stBaseButton-secondary"]:hover, button[data-testid="stPopoverButton"]:hover {{border-color:{INK} !important;
        background:#fff !important; color:{INK} !important}}
button[data-testid^="stBaseButton"]:active, button[data-testid="stPopoverButton"]:active {{transform:translateY(1px) !important}}
button[data-testid^="stBaseButton"]:disabled {{opacity:.4; transform:none !important}}
button:focus-visible, [role="tab"]:focus-visible, [role="slider"]:focus-visible {{outline:2px solid {INK} !important; outline-offset:2px}}

/* ---- one control height everywhere: 44 px */
[data-testid="stSelectbox"] > div:last-child, [data-testid="stSelectbox"] > div:last-child > div {{height:44px !important}}
[data-testid="stSelectbox"] > div:last-child input, [data-testid="stSelectbox"] > div:last-child button {{height:42px !important}}
[data-testid="stButtonGroup"] > div:last-child {{margin-top:3px !important}}
[data-testid="stButtonGroup"] {{transform:translateY(-3px)}}
[data-testid="stNumberInputContainer"], [data-testid="stNumberInput"] [data-baseweb="input"] {{height:44px}}
[data-testid="stNumberInput"] button {{height:42px}}
/* a read-only value laid out like a widget: label row + 44 px value row */
.field {{padding-bottom:16px}}
.field .fl {{font-size:.8rem; font-weight:500; color:{INK2}; height:24px; line-height:24px; margin-bottom:4px}}
.field .fv {{height:44px; display:flex; align-items:center; gap:14px; white-space:nowrap; overflow:hidden;
            font-size:.88rem; color:{INK2}; border-left:1px solid {LINE}; padding-left:14px}}
.field .fv b {{font-family:{MONO}; font-weight:500; color:{INK}}}

/* ---- segmented controls: hairline frame, ink when selected */
[data-testid="stButtonGroup"] > div:last-child {{background:{SURF}; border:1px solid {AXIS}; padding:3px; border-radius:4px; gap:2px; width:fit-content}}
[data-testid="stButtonGroup"] button[aria-checked] {{border:none !important; background:transparent !important; color:{INK2} !important;
        border-radius:2px !important; min-height:36px; font-weight:500 !important; box-shadow:none !important; transition:background .15s, color .15s}}
[data-testid="stButtonGroup"] button[aria-checked]:hover {{color:{INK} !important; background:{GRID} !important}}
[data-testid="stButtonGroup"] button[aria-checked="true"], [data-testid="stButtonGroup"] button[aria-checked="true"]:hover {{
        background:{INK} !important; color:#fff !important}}

/* ---- sliders: thin track, rectangular thumb, mono readout */
[data-testid="stSlider"] [style*="relative"] > div:first-child {{height:4px !important; border-radius:0 !important}}
[data-testid="stSlider"] div[style*="translate(-50%, -50%)"] {{width:12px !important; height:22px !important; background:{INK} !important;
        border:2px solid {SURF} !important; border-radius:2px !important; box-shadow:0 0 0 1px {INK} !important; transition:box-shadow .15s}}
[data-testid="stSlider"] div[style*="translate(-50%, -50%)"]:hover {{box-shadow:0 0 0 1px {INK}, 0 0 0 5px rgba(26,26,23,.12) !important}}
[data-testid="stSliderThumbValue"] {{width:max-content !important; left:50% !important; transform:translateX(-50%) !important; top:-28px !important;
        background:transparent}}
[data-testid="stSliderThumbValue"] p {{white-space:nowrap !important; font-family:{MONO}; font-variant-numeric:tabular-nums; font-weight:600;
        margin:0; color:{INK} !important; font-size:.8rem !important}}
[data-testid="stSliderTickBar"] p {{font-family:{MONO}; font-size:.72rem !important; color:{INK3} !important}}
[data-testid="stSlider"] [role="group"] {{padding-top:22px}}
[class*="st-key-card_controls"] {{padding:18px 24px 16px !important}}
[class*="st-key-card_controls"] [data-testid="stSlider"] [data-testid="stWidgetLabel"],
[class*="st-key-card_controls"] [data-testid="stSlider"] [data-testid="stWidgetLabel"] * {{width:100%}}
[class*="st-key-card_controls"] [data-testid="stSlider"] [data-testid="stWidgetLabel"] p {{display:flex; justify-content:space-between;
        align-items:baseline; font-size:.88rem !important; color:{INK} !important}}
[class*="st-key-card_controls"] [data-testid="stSlider"] [data-testid="stWidgetLabel"] code {{width:auto; background:none; padding:0;
        font-family:{MONO}; font-size:.88rem; font-weight:600; color:{INK}}}
[class*="st-key-card_controls"] [data-testid="stSliderThumbValue"] {{visibility:hidden}}
[class*="st-key-card_controls"] [data-testid="stSlider"]:active [data-testid="stSliderThumbValue"] {{visibility:visible}}
[class*="st-key-card_controls"] [data-testid="stSlider"] [role="group"] {{padding-top:4px; margin:0 -6px; width:calc(100% + 12px)}}
[data-testid="stExpander"] details {{border-radius:6px; background:{SURF}; border-color:{LINE}}}
[data-testid="stDataFrame"] {{font-variant-numeric:tabular-nums}}
[data-testid="stMarkdownContainer"] p.note {{color:{INK2}; font-size:.86rem !important; line-height:1.5; max-width:120ch}}
</style>""", unsafe_allow_html=True)


# ================================================================== helpers
def tile(col, label, value, unit="", note="", status=None, chip=None, meter=None):
    """meter = (value, limit, scale_max, limit_label): a bar of value against its limit."""
    icon = {"ok": "✓", "bad": "✕", "info": "→"}.get(status, "")
    c = f'<div class="chip {status}">{icon} {chip}</div>' if chip and status else ""
    m = ""
    if meter:
        v, lim, vmax, lab = meter
        vmax = max(vmax, v * 1.05, lim * 1.15)
        m = (f'<div class="meter"><div class="f {"ok" if v <= lim else "bad"}" style="width:{min(100, 100 * v / vmax):.1f}%"></div>'
             f'<div class="lim" style="left:{100 * lim / vmax:.1f}%"></div></div>'
             f'<div class="mscale"><span>0</span><span>{lab}</span></div>')
    col.markdown(f'<div class="tile"><div class="l">{label}</div><div class="v">{value}<small>{unit}</small></div>'
                 f'<div class="n">{note}</div>{m}{c}</div>', unsafe_allow_html=True)


def head(title, sub=None):
    st.markdown(f'<p class="ct">{title}</p>' + (f'<p class="cs">{sub}</p>' if sub else ""), unsafe_allow_html=True)


def callout(kind, html):
    st.markdown(f'<div class="callout {kind}">{html}</div>', unsafe_allow_html=True)


def style(fig, h=360, legend=True, cat_y=False, **kw):
    fig.update_layout(height=h, font=dict(family=FONT, size=12.5, color=INK2), paper_bgcolor=SURF, plot_bgcolor=SURF,
                      margin=dict(l=4, r=8, t=8, b=4), showlegend=legend, barcornerradius=2,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, font=dict(size=12, color=INK2),
                                  bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor=SURF, bordercolor=LINE, font=dict(family=FONT, size=12.5, color=INK)),
                      **kw)
    for ax in (fig.update_xaxes, fig.update_yaxes):
        ax(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks="", title_font=dict(size=12.5, color=INK2),
           tickfont=dict(family=MONO, size=11.5, color=INK2))
    if cat_y:   # category labels are words, not numbers
        fig.update_yaxes(tickfont=dict(family=FONT, size=12.5, color=INK))
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def cost_parts(o, ctl, p):
    return {"P2O5 lost in the reactor": p.price_p2o5 * (100 - o["yield_pct"]) / 100,
            "P2O5 lost with the Cd sludge": p.price_p2o5 * o["p2o5_loss_dec_pct"] / 100,
            "Heating": p.heat_cost * max(0.0, ctl["T_dec"] - 60),
            "Silica + fly ash": p.price_silica * ctl["silica_kg"] / 1000 + p.price_flyash * ctl["flyash_kg"] / 1000,
            "Separate sludge disposal": p.hazwaste_cost * o["haz_sludge_kg"] / 1000}


def gypsum_floor(rock, p):
    """Best gypsum ANY process setting can reach: sludge kept separate + maximum fly ash.

    Exact, not a guess: with the sludge kept apart, the gypsum's Cd and Ra-226 come from the reactor
    (before the acid is treated), so they do not depend on the uncertain removal curve.
    """
    x = np.array([[80.0, 1.14, 6.0, 53.3, 0.0, BOUNDS["flyash_kg"][1]]])
    o_ = line_balance(rock, x, np.array([0.6]), np.array([93.0]), "segregate", p)
    return float(o_["cd_pg"][0]), float(o_["ra_pg"][0])


def _cheapest(rk, p, route, target, cd_lim=None, ra_lim=None, seed=0):
    """Cheapest six knobs that meet the acid target (and, if given, the gypsum Cd / Ra-226 limits).

    Random search + local refinement on the textbook model. Limits are soft penalties, so when a limit
    cannot be met the answer is the setting that comes closest to it.
    """
    lo = np.array([BOUNDS[k][0] for k in VARS]); hi = np.array([BOUNDS[k][1] for k in VARS])
    rng = np.random.default_rng(seed)

    def score(X):
        R = cd_removal(X[:, 0], X[:, 1], X[:, 2], X[:, 3], p)
        y = np.array([chemical_yield(a, rk.sio2_reactive, p) for a in X[:, 4]])
        o_ = line_balance(rk, X, R, y, route, p)
        pen = 1e3 * np.maximum(0.0, o_["cd_acid"] - target)
        if cd_lim is not None:
            pen = pen + 1e4 * np.maximum(0.0, o_["cd_pg"] - cd_lim)
        if ra_lim is not None:
            pen = pen + 1e2 * np.maximum(0.0, o_["ra_pg"] - ra_lim)
        return o_["cost_usd"] + pen

    X = lo + rng.random((20000, len(VARS))) * (hi - lo)
    best = X[np.argmin(score(X))]
    for sc in (0.08, 0.03, 0.01, 0.003):
        C = np.vstack([best, np.clip(best + sc * (hi - lo) * rng.standard_normal((4000, len(VARS))), lo, hi)])
        best = C[np.argmin(score(C))]
    return best


@st.cache_data(show_spinner=False)
def formula_setting(rock_key, econ_key, route, target, seed=0):
    """Cheapest setting that meets the target according to the textbook formula: what you get by hand."""
    return _cheapest(Rock(*rock_key), replace(DEFAULT, **dict(econ_key)), route, target, seed=seed)


def twin_plant(econ_key, real):
    """The plant the twin shows: the textbook formula, or the (noise-free) real plant the AI tests on."""
    return replace(REAL_PLANT, **dict(econ_key), noise=0.0) if real else replace(DEFAULT, **dict(econ_key))


@st.cache_data(show_spinner=False)
def clean_setting(rock_key, econ_key, target, cd_lim, ra_lim, real=False):
    """Cheapest setting that meets the acid target AND the gypsum limits (sludge kept separate)."""
    return _cheapest(Rock(*rock_key), twin_plant(econ_key, real), "segregate", target, cd_lim, ra_lim)


def apply_clean(rock_key, econ_key, target, cd_lim, ra_lim, label, where="top", real=False):
    """Button callback: put the clean setting in the Plant twin and leave a one-line report for the next run."""
    x = clean_setting(rock_key, econ_key, target, cd_lim, ra_lim, real)
    set_twin(x, "segregate")
    o_ = simulate(Rock(*rock_key), Controls(**dict(zip(VARS, map(float, x))), route="segregate"),
                  twin_plant(econ_key, real))
    miss = []
    if o_["cd_acid"] > target + 0.05:
        miss.append(f"acid Cd {o_['cd_acid']:.1f} (target {target:.0f})")
    if cd_lim is not None and o_["cd_pg"] > cd_lim + 0.005:
        miss.append(f"gypsum Cd {o_['cd_pg']:.2f} mg/kg (limit {cd_lim})")
    if ra_lim is not None and o_["ra_pg"] > ra_lim + 0.5:
        miss.append(f"Ra-226 {o_['ra_pg']:.0f} Bq/kg (limit {ra_lim:.0f})")
    st.session_state["fix_msg"] = (not miss, label, o_["cost_usd"], miss, where)


def gypsum_note(cd_pg, ra_pg):
    over = [f"Cd {cd_pg:.2f} mg/kg (limit {EU_SOIL_IMPROVER_CD})"] if cd_pg > EU_SOIL_IMPROVER_CD else []
    over += [f"Ra-226 {ra_pg:.0f} Bq/kg (limit {EPA_AG_RA226:.0f})"] if ra_pg > EPA_AG_RA226 else []
    if not over:
        return f" <b>Gypsum:</b> Cd {cd_pg:.2f} mg/kg and Ra-226 {ra_pg:.0f} Bq/kg, both under the farm limits."
    return (f" <b>Gypsum:</b> over the farm limit on {' and '.join(over)}. The AI optimises the acid and its cost; "
            f"press “Open this setting in the Plant twin” to see whether any setting can fix the gypsum.")


def fix_report(where):
    """Show the result of a Fix / Everything-passes click once, next to the button that was clicked."""
    msg = st.session_state.get("fix_msg")
    if not msg or msg[4] != where:
        return
    del st.session_state["fix_msg"]
    ok_all, label, cost_, miss, _ = msg
    if ok_all:
        st.success(f"Done. Acid on target and gypsum within {label}, for {cost_:.1f} $ per t P2O5.",
                   icon=":material/check_circle:")
    else:
        st.warning(f"Closest possible setting set ({cost_:.1f} $ per t P2O5). Still over: {'; '.join(miss)}. "
                   "No setting can fix that with this rock: it needs a different rock blend or a radium removal step.",
                   icon=":material/info:")


def set_twin(x, route=None, model=None):
    for k, v in zip(VARS, x):
        st.session_state[f"tw_{k}"] = float(np.clip(v, *BOUNDS[k]))
    if route:
        st.session_state["tw_route"] = route
    if model:
        st.session_state["tw_model"] = model


# ================================================================== top bar + scenario
TOP = st.empty()

with st.container(key="bar_scenario"):
    c1, c2, c3, c4, c5 = st.columns([1.2, 1.65, 0.55, 0.6, 1.45], vertical_alignment="bottom")
    preset = c1.selectbox("Phosphate rock", ["Khouribga (published data)", "New ore: high Cd, low silica", "Custom rock"])
    target = c2.segmented_control("Acid Cd target, mg Cd per kg P2O5", [20, 30, 40, 60], default=20,
                                  format_func=lambda v: {20: "20 · OCP low-Cd", 60: "60 · EU today"}.get(v, str(v)),
                                  help="EU limit today: 60. The proposed path goes to 40, then 20.") or 20
    target = float(target)
    rock = Rock() if preset.startswith("Khouribga") else Rock(cd=28.0, sio2_reactive=0.95)
    with c3.popover("Rock", icon=":material/tune:", width="stretch", disabled=preset != "Custom rock",
                    help="Pick “Custom rock” to edit the rock analysis."):
        if preset == "Custom rock":
            rock = Rock(cd=st.slider("Cd in rock (mg/kg)", 5.0, 45.0, 15.5, 0.5),
                        sio2_reactive=st.slider("Reactive silica (wt %)", 0.5, 1.4, 1.1, 0.05),
                        ra226=st.slider("Radium-226 (Bq/kg)", 300.0, 1600.0, 1032.0, 10.0),
                        p2o5=st.slider("P2O5 in rock (wt %)", 27.0, 33.0, 30.5, 0.1))
    with c4.popover("Prices", icon=":material/payments:", width="stretch"):
        st.caption("Example values. Change them and every number updates. Costs count only what the knobs change, "
                   "in $ per tonne of P2O5.")
        econ = dict(price_p2o5=st.number_input("Value of P2O5 ($ per t)", 300.0, 2000.0, 1000.0, 50.0),
                    hazwaste_cost=st.number_input("Separate sludge disposal ($ per t wet)", 0.0, 1000.0, 250.0, 25.0),
                    heat_cost=st.number_input("Heating ($ per t P2O5 per °C above 60)", 0.0, 3.0, 0.6, 0.1),
                    price_silica=st.number_input("Silica ($ per t)", 0.0, 500.0, 150.0, 10.0),
                    price_flyash=st.number_input("Fly ash ($ per t)", 0.0, 200.0, 20.0, 5.0))
    c5.markdown(f'<div class="field"><div class="fl">Rock analysis</div><div class="fv">'
                f'<span>Cd <b>{rock.cd:g}</b> mg/kg</span><span>SiO2 <b>{rock.sio2_reactive:g}</b> %</span>'
                f'<span>Ra-226 <b>{rock.ra226:g}</b> Bq/kg</span></div></div>', unsafe_allow_html=True)

BOOK = replace(DEFAULT, **econ)            # what the AI knows: literature model + prices
PLANT = replace(REAL_PLANT, **econ)        # hidden "real plant" for the live campaign
ROCK_KEY = (rock.p2o5, rock.cd, rock.ra226, rock.u238, rock.tree, rock.sio2_reactive)
ECON_KEY = tuple(sorted(econ.items()))
CD_IN = simulate(rock, Controls(), BOOK)["cd_acid_in"]
NEED = max(0.0, 100 * (1 - target / max(CD_IN, 1e-9)))
# mark: one stream of rock splitting three ways (acid, gypsum, sludge); the captured branch in cadmium orange
MARK = f"""<svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true">
<path d="M3 13 H9 C13 13 14 5 19 5 H23 M9 13 H23 M9 13 C13 13 14 21 19 21 H23" fill="none" stroke="{INK}" stroke-width="2"/>
<rect x="1" y="11" width="4" height="4" fill="{INK}"/><rect x="21" y="19" width="4" height="4" fill="{ACC}"/></svg>"""
TOP.markdown(f"""<div class="topbar"><div class="brand">{MARK}<b>Cadmium-Fate AI</b><i></i>
<span>Decadmiation workbench · OCP AI applications 2026</span></div>
<div class="readouts">
<div class="ro"><span>Cd entering the acid</span><b>{CD_IN:.1f}<small>mg/kg P2O5</small></b></div>
<div class="ro"><span>Acid target</span><b>{target:.0f}<small>mg/kg P2O5</small></b></div>
<div class="ro"><span>Removal needed</span><b>{NEED:.0f}<small>% of the Cd</small></b></div>
<div class="ro"><span>Engine</span><b style="font-family:inherit;font-size:.95rem"><i class="live"></i>Hybrid model · offline CPU</b></div>
</div></div>""", unsafe_allow_html=True)

tab_twin, tab_ai, tab_map, tab_val, tab_lab, tab_proof = st.tabs(
    ["Plant twin", "AI optimiser", "Target cost", "Value", "Model lab", "Evidence"])


# ================================================================== 1 · plant twin
with tab_twin:
    left, right = st.columns([1, 2.6], gap="small")
    with left, st.container(key="card_controls"):
        head("Operating point", "Manual mode: you set the plant by hand. Starts at UM6P’s published optimum (Mahloub 2026).")
        # the value sits at the right end of the label line (aligned with the track), not floating over the thumb
        ctl = {k: st.slider(f"{LABELS[k]} `{FMT[k] % st.session_state.get(f'tw_{k}', float(getattr(Controls(), k)))}`",
                            float(BOUNDS[k][0]), float(BOUNDS[k][1]), float(getattr(Controls(), k)),
                            step=round((BOUNDS[k][1] - BOUNDS[k][0]) / 100, 3), format=FMT[k], key=f"tw_{k}") for k in VARS}
        route = st.segmented_control("Where the Cd sludge goes", ["mix", "segregate"], default="mix", key="tw_route",
                                     format_func=lambda r: "Onto the stack" if r == "mix" else "Kept separate") or "mix"
        model = st.segmented_control("Show the result on", ["book", "real"], default="book", key="tw_model",
                                     format_func=lambda m: "Textbook formula" if m == "book" else "Real plant",
                                     help="Textbook formula: what the published equations predict, the way it is done "
                                          "by hand. Real plant: the plant the AI runs its tests on (hidden from the AI; "
                                          "in a real project, the plant itself). The same setting gives different "
                                          "numbers on the two: that gap is why the AI is needed.") or "book"
        REAL = model == "real"
        P_TW = twin_plant(ECON_KEY, REAL)
        st.button(f"Cheapest setting for {target:.0f} mg/kg", icon=":material/calculate:", width="stretch",
                  on_click=set_twin, args=(formula_setting(ROCK_KEY, ECON_KEY, route, target),),
                  help="Sets the six knobs with the textbook formula, the way it is done by hand today.")
        st.markdown('<p class="note" style="margin:6px 0 0">Set with the textbook formula. The AI optimiser tab shows what '
                    'the real plant gives with it.</p>', unsafe_allow_html=True)
        lims = [v for v in DESTINATIONS.values() if v.get("cd_pg") is not None or v.get("ra_pg") is not None]
        CD_ALL = min(v["cd_pg"] for v in lims if v.get("cd_pg") is not None)
        RA_ALL = min(v["ra_pg"] for v in lims if v.get("ra_pg") is not None)
        st.button("Best setting", icon=":material/verified:", width="stretch", type="primary",
                  on_click=apply_clean, args=(ROCK_KEY, ECON_KEY, target, CD_ALL, RA_ALL, "every limit", "top", REAL),
                  help=f"Cheapest setting that meets the acid target and keeps the gypsum under Cd {CD_ALL} mg/kg and "
                       f"Ra-226 {RA_ALL:.0f} Bq/kg (farm and building use), on the plant chosen above. Keeps the sludge "
                       "separate. If the rock makes a limit impossible, it sets the closest you can get and says which "
                       "limit is still over.")
        fix_report("top")
    o = simulate(rock, Controls(**ctl, route=route), P_TW)
    o_alt = simulate(rock, Controls(**ctl, route="segregate" if route == "mix" else "mix"), P_TW)
    o_book = simulate(rock, Controls(**ctl, route=route), BOOK)
    ok_acid, ok_pg, ok_ra = o["cd_acid"] <= target, o["cd_pg"] <= EU_SOIL_IMPROVER_CD, o["ra_pg"] <= EPA_AG_RA226
    with right:
        strip = st.container(key="strip_twin")
        k1, k2, k3, k4 = strip.columns(4, gap=None)
        tile(k1, "Cd left in the acid", f"{o['cd_acid']:.1f}", "mg per kg P2O5",
             f"Target {target:.0f}. {o['cd_removal_pct']:.0f} % of the Cd removed.",
             "ok" if ok_acid else "bad", "Meets target" if ok_acid else f"{o['cd_acid'] - target:+.1f} over target",
             meter=(o["cd_acid"], target, CD_IN, f"target {target:.0f}"))
        tile(k2, "Cd in the gypsum", f"{o['cd_pg']:.2f}", "mg per kg", "EU limit for farm use: 1.5",
             "ok" if ok_pg else "bad", "Under the limit" if ok_pg else f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the limit",
             meter=(o["cd_pg"], EU_SOIL_IMPROVER_CD, 8.0, "limit 1.5"))
        tile(k3, "Radium-226 in the gypsum", f"{o['ra_pg']:.0f}", "Bq per kg", "US EPA limit for farm use: 370",
             "ok" if ok_ra else "bad", "Under the limit" if ok_ra else f"{o['ra_pg'] / EPA_AG_RA226:.1f}× the limit",
             meter=(o["ra_pg"], EPA_AG_RA226, 1000.0, "limit 370"))
        tile(k4, "Cost of this setting", f"{o['cost_usd']:.1f}", "$ per t P2O5",
             f"Other sludge route: {o_alt['cost_usd']:.1f} $", "info", f"{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ to switch")
        if REAL:
            gap = (f"The textbook formula predicts <b>{o_book['cd_acid']:.1f}</b> mg/kg acid Cd for this same setting; "
                   f"the real plant gives <b>{o['cd_acid']:.1f}</b>.")
            strip.markdown(f'<p class="note" style="margin:8px 2px 0"><b>Showing: real plant</b> (the plant the AI tests on). '
                           f'{gap} A value measured in one AI test can differ by about 3 % (test noise).</p>',
                           unsafe_allow_html=True)
        else:
            o_r = simulate(rock, Controls(**ctl, route=route), twin_plant(ECON_KEY, True))
            strip.markdown(f'<p class="note" style="margin:8px 2px 0"><b>Showing: textbook formula.</b> On the real plant '
                           f'the same setting gives <b>{o_r["cd_acid"]:.1f}</b> mg/kg acid Cd. Switch '
                           f'“Show the result on” to Real plant to see it.</p>', unsafe_allow_html=True)
        st.write("")
        c1, c2 = st.columns([1.1, 1], gap="small")
        with c1, st.container(key="card_sankey"):
            head("Where the cadmium goes", "Grams of Cd per tonne of P2O5. Hover a band for the share.")
            ta, tp, ts = o["cd_to_acid_g"], o["cd_to_pg_g"], o["cd_to_sludge_g"]
            tot = ta + tp + ts
            labels = [f"Rock  {tot:.1f} g", f"Product acid  {ta:.1f} g", f"Gypsum stack  {tp:.1f} g"]
            colors = [INK, S2, GRAY]
            src, dst, val = [0, 0], [1, 2], [ta, tp]
            if route != "mix":
                labels.append(f"Separate sludge  {ts:.1f} g"); colors.append(ACC)
                src.append(0); dst.append(3); val.append(ts)
            fig = go.Figure(go.Sankey(
                textfont=dict(family=FONT, size=12.5, color=INK),
                node=dict(label=labels, pad=26, thickness=14, color=colors, line=dict(width=0),
                          hovertemplate="%{label}<extra></extra>"),
                link=dict(source=src, target=dst, value=val,
                          color=["rgba(31,111,178,.24)", "rgba(143,138,126,.28)", "rgba(217,72,15,.30)"][:len(val)],
                          customdata=[f"{100 * v / tot:.0f} % of the cadmium" for v in val],
                          hovertemplate="%{customdata}<extra></extra>")))
            show(style(fig, 290, legend=False))
        with c2, st.container(key="card_cost"):
            parts = cost_parts(o, ctl, P_TW)
            head(f"Cost breakdown · {o['cost_usd']:.1f} $ per t P2O5", "What each part of this setting costs.")
            names, vals = list(parts), list(parts.values())
            fig = go.Figure(go.Bar(y=names, x=vals, orientation="h", marker_color="#5A564D", width=0.55,
                                   text=[f"{v:.1f}" for v in vals], textposition="outside", cliponaxis=False,
                                   textfont=dict(color=INK, size=12.5),
                                   hovertemplate="%{y}: %{x:.1f} $ per t P2O5<extra></extra>"))
            fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=INK))
            fig.update_xaxes(title="$ per t P2O5", range=[0, max(vals) * 1.22])
            show(style(fig, 290, legend=False, cat_y=True))
        st.write("")
        c1, c2 = st.columns([1.1, 1], gap="small")
        cd_floor, ra_floor = gypsum_floor(rock, P_TW)
        with c1, st.container(key="card_dest"):
            head("Can this gypsum be reused?", "Now, and with the best setting that exists (sludge kept separate, "
                                               "maximum fly ash).")
            rows, any_fix, to_fix = "", False, []
            for name, lim in DESTINATIONS.items():
                why, fix, fixable = [], [], True
                if lim.get("cd_pg") is not None and o["cd_pg"] > lim["cd_pg"]:
                    why.append(f"Cd {o['cd_pg']:.2f} mg/kg, limit {lim['cd_pg']}")
                    if cd_floor <= lim["cd_pg"]:
                        fix.append("Cd: fixable, keep the sludge separate" + (" and add fly ash" if o_alt["cd_pg"] > lim["cd_pg"] else ""))
                    else:
                        fixable = False
                        fix.append(f"Cd: not fixable by settings, best possible {cd_floor:.2f} (it enters the gypsum in the "
                                   "reactor, before the acid is treated)")
                if lim.get("ra_pg") is not None and o["ra_pg"] > lim["ra_pg"]:
                    why.append(f"Ra-226 {o['ra_pg']:.0f} Bq/kg, limit {lim['ra_pg']:.0f}")
                    if ra_floor <= lim["ra_pg"]:
                        fix.append("Radium: fixable with fly ash")
                    else:
                        fixable = False
                        fix.append(f"Radium: not fixable by settings, best possible {ra_floor:.0f}. Needs rock under "
                                   f"{rock.ra226 * lim['ra_pg'] / ra_floor:.0f} Bq/kg or a radium removal step")
                if not why:
                    chip, txt = '<span class="chip ok">✓ Allowed</span>', "No limit exceeded."
                elif fixable:
                    chip, txt = '<span class="chip info">→ Fixable</span>', " · ".join(why) + "<br>" + "<br>".join(fix)
                    any_fix = True
                    to_fix.append((name, lim))
                else:
                    chip, txt = '<span class="chip bad">✕ Not possible</span>', " · ".join(why) + "<br>" + "<br>".join(fix)
                rows += f'<div class="dest"><div class="d">{name}</div>{chip}<div class="r">{txt}</div></div>'
            st.markdown(rows, unsafe_allow_html=True)
            fix_report("dest")
            for name, lim in to_fix:
                short = name.split(" (")[0].split(" /")[0].lower()
                st.button(f"Fix it: make the gypsum {short}-grade", icon=":material/build:", width="stretch",
                          key=f"fix_{short}", on_click=apply_clean,
                          args=(ROCK_KEY, ECON_KEY, target, lim.get("cd_pg"), lim.get("ra_pg"), f"the {short} limits", "dest",
                                REAL),
                          help="Sets the six knobs to the cheapest setting that keeps the acid on target and this "
                               "destination's gypsum limits met (sludge kept separate, fly ash as needed).")
        with c2:
            if route == "mix" and not ok_pg:
                callout("bad", f"<b>The cadmium was moved, not removed.</b> The acid is cleaner, but the gypsum now holds "
                               f"{o['cd_pg']:.1f} mg Cd/kg, {o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the EU farm limit. "
                               f"Keeping the sludge separate brings the gypsum back to {o_alt['cd_pg']:.2f} mg/kg for "
                               f"<b>{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ per t P2O5</b>.")
            elif not ok_acid:
                callout("info", f"<b>The acid is still over the target.</b> {NEED:.0f} % of the Cd must be removed to reach "
                                f"{target:.0f}. Press <b>Cheapest setting for {target:.0f} mg/kg</b>, or grow more crystals.")
            elif ok_pg:
                callout("ok", "<b>The acid meets the target and the gypsum’s cadmium is under the EU farm limit.</b>")
            st.write("")
            ag = DESTINATIONS["Agriculture (EU soil improver + EPA Ra)"]
            if ra_floor > ag["ra_pg"] or cd_floor > ag["cd_pg"]:
                blocker = "radium" if ra_floor > ag["ra_pg"] else "cadmium"
                callout("info", f"<b>Bottom line for this rock:</b> the acid can meet any target here, but no process setting "
                                f"makes the gypsum farm-grade: {blocker} stays over the limit even at the best setting. "
                                f"That is a rock problem, not a settings problem. Knowing it before investing is the decision: "
                                f"blend in low-radium rock, add a radium step, or keep the gypsum on the stack.")


# ================================================================== 2 · AI optimiser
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


@st.cache_data(show_spinner=False)
def old_rock_tests(econ_key, route, target):
    """20 AI tests already run on Khouribga rock: the plant's memory when a new rock arrives."""
    _, c = run_strategy("hybrid", Rock(), replace(REAL_PLANT, **dict(econ_key)), budget=20, route=route,
                        target=target, seed=0)
    return c.X, c.R, c.Y, np.full(len(c.X), Rock().sio2_reactive)


def new_campaign(route, seed, reuse=False):
    camp = Campaign(rock, PLANT, route, target, book=BOOK, seed=seed)
    n0 = 6
    if reuse:      # the hybrid knows how rock enters the balance, so old-rock tests still teach it the plant
        camp.prior = old_rock_tests(ECON_KEY, route, target)
        n0 = 2
    for x in unscale(qmc.Sobol(DIM, scramble=True, seed=seed).random(n0)):
        camp.run(x[None])
    st.session_state.ai = dict(camp=camp, log=["Start design"] * n0, rng=np.random.default_rng(1000 + seed),
                               key=(ROCK_KEY, ECON_KEY, target, route, seed, reuse), curve=[], next=None,
                               prior_n=len(camp.prior[0]))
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
    with st.container(key="bar_ai"):
        new_rock = not preset.startswith("Khouribga")
        a1, a0, a2, a3, a4, a5 = st.columns([1.3, 1.3, 0.5, 0.95, 0.95, 0.95], vertical_alignment="bottom")
        route_ai = a1.segmented_control("Sludge route", ["segregate", "mix"], default="segregate", key="route_ai",
                                        format_func=lambda r: "Kept separate" if r == "segregate" else "Onto the stack") or "segregate"
        reuse = a0.segmented_control("Memory of the old rock", ["cold", "reuse"], default="cold",
                                     key=f"mem_{new_rock}", disabled=not new_rock,
                                     format_func=lambda m: "From zero" if m == "cold" else "Reuse old rock",
                                     help="For a new rock, the AI can also learn from 20 tests already run on Khouribga rock, and start "
                                          "with 2 tests instead of 6. In our runs this helps most in the first 10 tests "
                                          "(new ore, target 30: 4.3 $/t from the best after 10 tests instead of 7.9), "
                                          "not always later. Pick a new rock to use it.")
        reuse = new_rock and reuse == "reuse"
        seed = int(a2.number_input("Seed", 0, 999, 7))
        start = a3.button("New campaign", type="primary", icon=":material/restart_alt:", width="stretch")
        has = start or ("ai" in st.session_state
                        and st.session_state.ai["key"] == (ROCK_KEY, ECON_KEY, target, route_ai, seed, reuse))
        step1 = a4.button("AI: next experiment", icon=":material/skip_next:", disabled=not has, width="stretch")
        step5 = a5.button("AI: run 5 more", icon=":material/fast_forward:", disabled=not has, width="stretch")
    if start:
        with st.spinner("Running the starting experiments" + (" and loading the Khouribga tests…" if reuse else "…")):
            new_campaign(route_ai, seed, reuse)
            ai_step(0)
    if step1:
        with st.spinner("Learning from the results and choosing the next test…"):
            ai_step(1)
    if step5:
        with st.spinner("Learning and choosing, 5 times…"):
            ai_step(5)
    st.write("")
    xf = formula_setting(ROCK_KEY, ECON_KEY, route_ai, target)
    tb = true_outcome(rock, xf, PLANT, route_ai)
    tb_cd, tb_cost = float(tb["cd_acid"][0]), float(tb["cost_usd"][0])
    if tb_cd > target:
        callout("bad", f"<b>Why an AI: the real plant does not follow the textbook.</b> Set by hand with the formula for "
                       f"{target:.0f} mg/kg, the real plant gives <b>{tb_cd:.1f} mg/kg</b>, over the target, for {tb_cost:.1f} $/t. "
                       f"The AI runs a few real tests, learns how this plant really behaves, and finds the cheapest setting "
                       f"that truly meets the target.")
    else:
        callout("info", f"<b>Why an AI:</b> set by hand with the formula, the real plant gives {tb_cd:.1f} mg/kg for "
                        f"{tb_cost:.1f} $/t. The AI learns the real plant from a few tests and looks for a cheaper setting "
                        f"that still meets the target.")
    st.write("")
    if not has:
        st.markdown("""<div class="empty"><h3>Let the AI run the plant experiments</h3>
<p>Behind this tab is a hidden “real plant”: different constants, chemistry the AI’s formula doesn’t contain (reaction speed,
a phase change, a removal ceiling) and 3 % measurement noise. The AI only sees the results of the experiments it chooses.</p>
<div class="steps"><div><b><em>01</em>Start</b>Press New campaign. Six spread-out starting experiments are run.</div>
<div><b><em>02</em>Let it choose</b>The AI learns from every result, picks the next test itself, and says why.</div>
<div><b><em>03</em>Check it</b>Compare with the hidden true best, and with classic RSM after 30 runs.</div></div></div>""",
                    unsafe_allow_html=True)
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
        o_rec = true_outcome(rock, rec, PLANT, route_ai) if ok else None
        rec_i = int(np.flatnonzero(np.all(camp.X == rec, 1))[0]) if ok else None
        strip = st.container(key="strip_ai")
        k1, k2, k3, k4 = strip.columns(4, gap=None)
        if ok:
            tile(k1, "Acid Cd at the AI’s best setting", f"{cd_m[rec_i]:.1f}", "mg per kg P2O5",
                 f"Measured in test #{rec_i + 1}. Target {target:.0f}.", "ok", "Meets target",
                 meter=(cd_m[rec_i], target, CD_IN, f"target {target:.0f}"))
            tile(k2, "Cost of that setting", f"{tv:.1f}", "$ per t P2O5", f"True best {opt_cost:.1f} (hidden from the AI)",
                 "ok" if gap <= 5 else "info", f"Within 5 $ of the best" if gap <= 5 else f"{gap:.1f} $ above the best")
        else:
            tile(k1, "Acid Cd at the AI’s best setting", "—", "mg per kg P2O5", "No test meets the target yet",
                 "bad", "Not yet")
            tile(k2, "Cost of that setting", "—", "$ per t P2O5", f"True best {opt_cost:.1f} (hidden from the AI)")
        tile(k3, "Plant tests used", f"{len(camp.X)}", "tests", f"{s['log'].count('AI')} chosen by the AI, {s['log'].count('Start design')} to start"
             + (f" · plus {s.get('prior_n', 0)} reused from Khouribga" if s.get("prior_n") else ""),
             meter=(len(camp.X), 30, 40, "classic plan: 30"))
        tile(k4, "Same target, set by the formula", f"{tb_cd:.1f}", "mg per kg P2O5, on the real plant",
             f"Cost {tb_cost:.1f} $/t", "bad" if tb_cd > target else "ok",
             f"{tb_cd - target:+.1f} over target" if tb_cd > target else "Meets target")
        st.write("")
        g1, g2 = st.columns([1.3, 1], gap="medium")
        with g1, st.container(key="card_progress"):
            head("Progress", "True cost of the AI’s current best setting after each experiment.")
            cmp_rsm = st.toggle("Compare with classic RSM (30 planned runs)", value=False, key="cmp_rsm")
            cv = pd.DataFrame(s["curve"], columns=["n", "cost"])
            fig = go.Figure()
            fig.add_hline(y=opt_cost, line=dict(color=INK, width=1, dash="dot"))
            fig.add_annotation(x=1, xref="paper", y=opt_cost, text="true best (hidden)", showarrow=False, xanchor="right",
                               yanchor="top", font=dict(size=11.5, color=INK2))
            fig.add_scatter(x=cv.n, y=cv.cost, mode="lines+markers", name="AI: best setting so far",
                            line=dict(color=ACC, width=2.5, shape="hv"), marker=dict(size=8, line=dict(color=SURF, width=2)),
                            hovertemplate="after %{x} tests: %{y:.1f} $/t<extra></extra>")
            if cmp_rsm:
                with st.spinner("Running a 30-experiment RSM campaign…"):
                    r = cached_rsm(ROCK_KEY, ECON_KEY, route_ai, target, seed)
                if r is not None:
                    fig.add_scatter(x=[30], y=[r], mode="markers+text", name="Classic RSM after 30 runs",
                                    marker=dict(size=13, color=GRAY, symbol="diamond", line=dict(color=SURF, width=2)),
                                    text=[f"RSM {r:.0f}"], textposition="top center", textfont=dict(color=INK))
                else:
                    st.caption("RSM found no setting that meets the target in 30 runs.")
            fig.update_xaxes(title="plant experiments", range=[0, max(31.5, len(camp.X) + 2)])
            fig.update_yaxes(title="$ per t P2O5")
            show(style(fig, 330))
        with g2:
            if ok:
                cells = "".join(f'<div><div class="k">{LABELS[k]}</div><div class="x">{v:.2f}<small>{UNITS[k]}</small></div></div>'
                                for k, v in zip(VARS, rec))
                st.markdown(
                    f'<div class="ticket"><div class="th"><span>RECOMMENDED SETPOINTS</span><span>AFTER {len(camp.X)} TESTS</span></div>'
                    f'<div class="grid">{cells}</div>'
                    f'<div class="tf"><div><span>Acid Cd, measured</span><b>{cd_m[rec_i]:.1f}</b></div>'
                    f'<div><span>Gypsum Cd</span><b>{o_rec["cd_pg"][0]:.2f}</b></div>'
                    f'<div><span>Cost</span><b>{tv:.1f} $/t</b></div></div></div>'
                    f'<p class="why"><b>What to do with it:</b> this is the cheapest tested setting whose measured acid Cd meets '
                    f'the target. It is the new operating point for the plant. Set by the formula instead, the plant would give '
                    f'{tb_cd:.1f} mg/kg for {tb_cost:.1f} $/t.'
                    + gypsum_note(float(o_rec["cd_pg"][0]), float(o_rec["ra_pg"][0])) + '</p>', unsafe_allow_html=True)
                sheet_df = pd.DataFrame({"setting": [LABELS[k] for k in VARS] + ["Sludge route", "Acid Cd measured",
                                                                                  "Gypsum Cd", "Cost"],
                                         "value": [round(float(v), 3) for v in rec] + [ROUTE[route_ai][0],
                                                   round(float(cd_m[rec_i]), 2), round(float(o_rec["cd_pg"][0]), 3), round(tv, 2)],
                                         "unit": [UNITS[k] for k in VARS] + ["", "mg/kg P2O5", "mg/kg", "$ per t P2O5"]})
                st.download_button("Download the setpoint sheet (CSV)", sheet_df.to_csv(index=False).encode(),
                                   file_name=f"setpoints_{target:.0f}mgkg.csv", mime="text/csv",
                                   icon=":material/download:", width="stretch")
                st.button("Open this setting in the Plant twin", icon=":material/input:", width="stretch",
                          on_click=set_twin, args=(rec, route_ai, "real"),
                          help="Loads the AI's setpoints into the Plant twin tab, to see where the Cd goes and the gypsum verdict.")
            else:
                st.markdown('<div class="empty"><h3>No setting meets the target yet</h3><p>Press <b>AI: run 5 more</b>. '
                            'The AI keeps testing until one meets the target, then keeps cutting the cost.</p></div>',
                            unsafe_allow_html=True)
        st.write("")
        n1, n2 = st.columns([1, 1.3], gap="medium")
        with n1:
            if nxt:
                run_no = len(camp.X) + 1
                cells = "".join(f'<div><div class="k">{LABELS[k]}</div><div class="x">{v:.2f}<small>{UNITS[k]}</small></div></div>'
                                for k, v in zip(VARS, nxt["x"][0]))
                st.markdown(
                    f'<div class="ticket"><div class="th"><span>NEXT RUN · #{run_no:02d}</span><span>PROPOSED BY THE AI</span></div>'
                    f'<div class="grid">{cells}</div>'
                    f'<div class="tf"><div><span>Expected saving</span><b>{nxt["expected_saving"]:.1f} $/t</b></div>'
                    f'<div><span>Chance it meets the target</span><b>{100 * nxt["p_feasible"]:.0f} %</b></div>'
                    f'<div><span>Predicted acid Cd</span><b>{nxt["cd_mu"]:.1f}</b></div></div></div>'
                    f'<p class="why"><b>Why this one?</b> The AI scored {nxt["n_candidates"]:,} possible settings. For each, it '
                    f'imagined 64 versions of the plant that fit the {len(camp.X)} results so far and ran each through the mass '
                    f'balance. This one has the best expected saving below the current best ({nxt["incumbent"]:.1f} $/t). '
                    f'Predicted cost: {nxt["cost_mu"]:.1f} $/t.</p>', unsafe_allow_html=True)
        with n2, st.container(key="card_slice"):
            ref = rec if rec is not None else camp.X[np.argmin(cost_m)]
            h1, h2 = st.columns([2.2, 1], vertical_alignment="center")
            with h1:
                head("What the AI has learned", f"Cd removed vs crystals grown, at {ref[0]:.0f} °C, {ref[2]:.1f} % sulfate, "
                                                f"{ref[3]:.1f} % P2O5. Black dots: tests near this slice.")
            show_truth = h2.toggle("Reveal the real plant", value=False, key="truth")
            if nxt:
                mR = nxt["models"][0]
                sgrid = np.linspace(BOUNDS["solids_dec"][0], BOUNDS["solids_dec"][1], 120)
                Q = np.c_[np.full(120, ref[0]), sgrid, np.full(120, ref[2]), np.full(120, ref[3])]
                lo, hi = logit_interval(mR, Q)
                fig = go.Figure()
                fig.add_scatter(x=np.r_[sgrid, sgrid[::-1]], y=100 * np.r_[hi, lo[::-1]], fill="toself",
                                fillcolor="rgba(217,72,15,.12)", line=dict(width=0), name="AI 90 % error band", hoverinfo="skip")
                fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], DEFAULT), mode="lines",
                                line=dict(color=GRAY, dash="dash", width=1.5), name="Textbook formula",
                                hovertemplate="textbook: %{y:.0f} %<extra></extra>")
                fig.add_scatter(x=sgrid, y=100 * mR.predict(Q), mode="lines", line=dict(color=ACC, width=2.5),
                                name="AI prediction", hovertemplate="AI: %{y:.0f} %<extra></extra>")
                if show_truth:
                    fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], PLANT), mode="lines",
                                    line=dict(color=INK, dash="dot", width=2), name="Hidden real plant",
                                    hovertemplate="real plant: %{y:.0f} %<extra></extra>")
                span = R_BOUNDS[[0, 2, 3], 1] - R_BOUNDS[[0, 2, 3], 0]
                near = np.all(np.abs((camp.X[:, [0, 2, 3]] - ref[[0, 2, 3]]) / span) < 0.25, 1)
                fig.add_scatter(x=camp.X[:, 1], y=100 * camp.R, mode="markers", name="Experiments",
                                marker=dict(size=9, color=[INK if n else "#C9C4B8" for n in near], line=dict(color=SURF, width=2)),
                                hovertemplate="test: %{x:.2f} % crystals → %{y:.0f} % removed<extra></extra>")
                need = 100 * (1 - target / max(CD_IN, 1e-9))
                fig.add_hline(y=need, line=dict(color=INK, width=1))
                fig.add_annotation(x=1, xref="paper", y=need, text=f"removal needed for {target:.0f} mg/kg", showarrow=False,
                                   xanchor="right", yanchor="bottom", font=dict(size=11.5, color=INK))
                fig.update_xaxes(title="crystals grown (wt %)")
                fig.update_yaxes(title="Cd removed (%)", range=[0, 100])
                show(style(fig, 380))
        st.write("")
        with st.expander(f"Experiment log · {len(camp.X)} runs, as the lab measured them"):
            log = pd.DataFrame({"#": np.arange(1, len(camp.X) + 1), "Chosen by": s["log"],
                                **{SHORT[k]: camp.X[:, i] for i, k in enumerate(VARS)},
                                "Cd removed %": 100 * camp.R, "Yield %": camp.Y, "Acid Cd": cd_m, "Cost $/t": cost_m,
                                "Meets target": feas})
            st.dataframe(log.iloc[::-1], hide_index=True, width="stretch",
                         column_config={**{c: st.column_config.NumberColumn(format="%.2f") for c in SHORT.values()},
                                        "Cd removed %": st.column_config.NumberColumn(format="%.1f"),
                                        "Yield %": st.column_config.NumberColumn(format="%.1f"),
                                        "Acid Cd": st.column_config.NumberColumn(format="%.1f"),
                                        "Cost $/t": st.column_config.NumberColumn(format="%.1f"),
                                        "Meets target": st.column_config.CheckboxColumn()})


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
    df = cloud(ROCK_KEY, ECON_KEY)
    pm, ps = pareto(df[df.route == "mix"]), pareto(df[df.route == "segregate"])
    at = lambda p_: p_[p_.cd_acid <= target].sort_values("cost").iloc[0] if (p_.cd_acid <= target).any() else None
    m_, s_ = at(pm), at(ps)
    at60 = at(ps) if target == 60 else (ps[ps.cd_acid <= 60].sort_values("cost").iloc[0] if (ps.cd_acid <= 60).any() else None)
    if m_ is not None and s_ is not None and at60 is not None:
        strip = st.container(key="strip_map")
        c1, c2, c3 = strip.columns(3, gap=None)
        tile(c1, "Cost at 60 mg/kg (EU limit today)", f"{at60.cost:.1f}", "$ per t P2O5", "Sludge kept separate")
        tile(c2, f"Cost at your target, {target:.0f} mg/kg", f"{s_.cost:.1f}", "$ per t P2O5",
             f"Sludge kept separate. Gypsum Cd {s_.cd_pg:.2f} mg/kg", "info", f"{s_.cost - at60.cost:+.1f} $ vs today’s limit")
        tile(c3, "Saved by dumping the Cd on the stack", f"{s_.cost - m_.cost:.1f}", "$ per t P2O5",
             f"But the gypsum then holds {m_.cd_pg:.2f} mg Cd/kg", "bad" if m_.cd_pg > EU_SOIL_IMPROVER_CD else "ok",
             "Gypsum over the EU limit" if m_.cd_pg > EU_SOIL_IMPROVER_CD else "Gypsum under the EU limit")
        st.write("")
        callout("info", f"<b>What this tab answers:</b> what does a cleaner acid cost? Going from today’s EU limit (60) to "
                        f"{target:.0f} mg/kg costs <b>{s_.cost - at60.cost:+.1f} $ per t P2O5</b> with clean gypsum. "
                        f"Use it to choose the target and the sludge route before running any plant test.")
        st.write("")
    with st.container(key="card_map"):
        head("What each acid target costs", "Each line is the cheapest setting for every level of Cd in the acid (textbook "
                                            "model, 12,000 settings). Read right to left: cleaner acid costs more. The gap "
                                            "between the lines is the price of keeping cadmium out of the gypsum.")
        fig = go.Figure()
        for route in ("mix", "segregate"):
            name, color = ROUTE[route]
            d = df[df.route == route]
            fig.add_scattergl(x=d.cd_acid, y=d.cost, mode="markers", marker=dict(size=3, color=color, opacity=.07),
                              name=f"{name}: all settings", hoverinfo="skip", showlegend=False)
        for route, p_ in (("mix", pm), ("segregate", ps)):
            name, color = ROUTE[route]
            fig.add_scatter(x=p_.cd_acid, y=p_.cost, mode="lines", line=dict(color=color, width=2.5), name=name,
                            customdata=p_.cd_pg, hovertemplate="acid Cd %{x:.1f} mg/kg P2O5<br>cost %{y:.1f} $/t<br>"
                                                               "gypsum Cd %{customdata:.2f} mg/kg<extra></extra>")
        fig.add_vline(x=target, line=dict(color=INK, width=1, dash="dot"))
        fig.add_annotation(x=target, y=1, yref="paper", text=f"target {target:.0f}", showarrow=False, xanchor="left",
                           yanchor="top", xshift=6, font=dict(size=11.5, color=INK))
        fig.update_xaxes(title="Cd left in the acid (mg per kg P2O5)", range=[0, max(70, target + 10)])
        fig.update_yaxes(title="$ per t P2O5")
        show(style(fig, 470))


# ================================================================== 4 · value for the plant
AI_GAP = 3.8        # median $/t above the hidden best after 20 tests, 30-campaign benchmark (results/bo_summary.md)
TESTS_DOE, TESTS_AI = 36, 14   # median plant tests to get within 5 $/t of the best: classic DoE vs the hybrid AI

with tab_val:
    with st.container(key="bar_val"):
        v1, v2, v3, v4, v5 = st.columns(5, vertical_alignment="bottom")
        n_lines = int(v1.number_input("Acid lines on low-Cd duty", 1, 30, 1,
                                      help="Only the acid that must meet the target counts, e.g. the share sold to Europe."))
        tpd = float(v2.number_input("t P2O5 per line per day", 200, 3000, 1200, 100,
                                    help="Size of one phosphoric acid line, in tonnes of P2O5 per day."))
        days = float(v3.number_input("Operating days per year", 200, 365, 330, 5,
                                     help="Days the line runs in a year, after stops for maintenance."))
        test_cost = float(v4.number_input("Cost of one plant test ($)", 0, 500000, 20000, 5000,
                                          help="Lab analyses, staff, and acid made off-spec while a test runs."))
        retunes = int(v5.number_input("Re-tunings per year", 0, 12, 2,
                                      help="Each new rock blend, new target or plant drift needs a new test campaign."))
    xf_v = formula_setting(ROCK_KEY, ECON_KEY, "segregate", target)
    fo_v = true_outcome(rock, xf_v, PLANT, "segregate")
    f_cd, f_cost = float(fo_v["cd_acid"][0]), float(fo_v["cost_usd"][0])
    _, opt_v = cached_optimum(ROCK_KEY, ECON_KEY, "segregate", target)
    live = None
    if "ai" in st.session_state and st.session_state.ai["key"][:5] == (ROCK_KEY, ECON_KEY, target, "segregate", seed):
        tv_, ok_ = st.session_state.ai["camp"].true_value(st.session_state.ai["camp"].recommend())
        n_ = len(st.session_state.ai["camp"].X)
        live = (float(tv_), n_) if ok_ and n_ >= 20 else None     # a short campaign is not a fair estimate yet
    ai_cost = live[0] if live else opt_v + AI_GAP
    save_t = f_cost - ai_cost
    tonnes = n_lines * tpd * days
    save_yr = save_t * tonnes
    tests_saved = (TESTS_DOE - TESTS_AI) * retunes
    tests_val = tests_saved * test_cost
    total = save_yr + tests_val
    M = lambda v: f"{v / 1e6:,.1f}"

    strip = st.container(key="strip_val")
    k1, k2, k3, k4 = strip.columns(4, gap=None)
    tile(k1, "Saved per tonne of P2O5", f"{save_t:.1f}", "$ per t P2O5",
         f"Formula setting {f_cost:.1f} → AI {ai_cost:.1f}", "bad" if f_cd > target else "ok",
         f"Formula setting misses: {f_cd:.1f} mg/kg" if f_cd > target else "Both meet the target")
    tile(k2, "Saved per year on chemistry", M(save_yr), "million $",
         f"{tonnes / 1e3:,.0f} kt P2O5 a year on low-Cd duty")
    tile(k3, "Plant tests avoided per year", f"{tests_saved}", "tests",
         f"{TESTS_DOE} → {TESTS_AI} tests per campaign · worth {M(tests_val)} M$", "info", f"{retunes} campaigns a year")
    tile(k4, "Total value per year", M(total), "million $",
         "Simulation estimate, before a pilot", "ok", f"{n_lines} line{'s' if n_lines > 1 else ''}")
    st.write("")
    src = (f"your live campaign in the AI optimiser tab ({live[1]} tests)" if live else
           f"the typical result after 20 tests (true best + {AI_GAP} $, 30-campaign benchmark). Run a campaign to 20 "
           f"tests in the AI optimiser tab and this tab uses your own result instead")
    callout("info", f"<b>How to read this:</b> the formula setting is what an engineer gets from the textbook model. On the "
                    f"real plant it costs <b>{f_cost:.1f} $/t</b>" + (f" and still leaves <b>{f_cd:.1f} mg/kg</b>, over the "
                    f"{target:.0f} target, so the real cost of meeting the target by hand is even higher" if f_cd > target else "")
                    + f". The AI figure comes from {src}. The saving shown is a floor, not a promise.")
    st.write("")
    g1, g2 = st.columns([1.25, 1], gap="medium")
    with g1, st.container(key="card_val"):
        head("Cost to meet the target, per tonne of P2O5",
             f"Real plant, {preset.split(' (')[0].split(':')[0]} rock, sludge kept separate, target {target:.0f} mg/kg.")
        names = ["Formula setting" + (" (misses target)" if f_cd > target else ""), "AI recommendation", "True best (hidden)"]
        vals = [f_cost, ai_cost, opt_v]
        fig = go.Figure(go.Bar(y=names, x=vals, orientation="h", marker_color=[GRAY, ACC, "#5A564D"],
                               text=[f"{v:.1f}" for v in vals], textposition="outside",
                               textfont=dict(family=MONO, size=12, color=INK), cliponaxis=False,
                               hovertemplate="%{y}: %{x:.1f} $/t<extra></extra>"))
        fig.update_xaxes(title="$ per t P2O5", range=[0, max(vals) * 1.18])
        fig.update_yaxes(autorange="reversed")
        show(style(fig, 250, legend=False, cat_y=True))
    with g2, st.container(key="card_basis"):
        head("What the numbers rest on")
        st.markdown(f"""<div class="why"><b>Facts</b> · OCP 2024 revenue 9.76 bn $; Europe 24 % of it; fertilizers 69 %
(OCP results, 20 Mar 2025, and investor page). EU limit 60 mg Cd/kg P2O5 since 2022 (Reg. 2019/1009). OCP says its
fertilizers for Europe are under 20 since 2025.<br><br><b>Model</b> · chemistry costs come from the plant twin with the
prices in the Prices menu. Test counts come from 30 simulated campaigns (results/bo_summary.md).<br><br><b>Your inputs</b> ·
line size, days, test cost and re-tunings are assumptions. Change them above.</div>""", unsafe_allow_html=True)
        case = (f"# Cadmium-Fate AI: value estimate\n\nTarget {target:.0f} mg Cd/kg P2O5, sludge kept separate.\n\n"
                f"| Item | Value |\n|---|---|\n| Formula setting on the real plant | {f_cost:.1f} $/t, {f_cd:.1f} mg/kg |\n"
                f"| AI recommendation | {ai_cost:.1f} $/t (meets target) |\n| True best (hidden) | {opt_v:.1f} $/t |\n"
                f"| Saved per tonne P2O5 | {save_t:.1f} $ |\n| Acid on low-Cd duty | {tonnes:,.0f} t P2O5/yr |\n"
                f"| Saved per year, chemistry | {save_yr:,.0f} $ |\n| Plant tests avoided per year | {tests_saved} |\n"
                f"| Value of tests avoided | {tests_val:,.0f} $ |\n| **Total per year** | **{total:,.0f} $** |\n\n"
                f"Simulation estimate. Inputs: {n_lines} line(s) x {tpd:.0f} t/d x {days:.0f} d; test {test_cost:,.0f} $; "
                f"{retunes} re-tunings/yr. Confirm with a pilot on one line.\n")
        st.download_button("Download this estimate (Markdown)", case.encode(), file_name=f"value_{target:.0f}mgkg.md",
                           mime="text/markdown", icon=":material/download:", width="stretch")


# ================================================================== 5 · model lab
@st.cache_data(show_spinner=False)
def lab(n, seed, kind):
    rng = np.random.default_rng(seed)
    box_tr, box_te = R_BOUNDS.copy(), R_BOUNDS.copy()
    if kind != "same":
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
        except Exception:          # never let one model take the demo down
            continue
        p = m.predict(Xte); lo, hi = logit_interval(m, Xte)
        cov = float(np.mean((lo <= yte) & (yte <= hi))) if np.any(hi > lo) else None
        rows.append(dict(model=MODEL_STYLE[name][0], key=name, mae=100 * float(np.mean(np.abs(p - yte))), cov=cov))
        slices[name] = m.predict(Xs)
    return pd.DataFrame(rows), slices, sl, tru(Xs)


with tab_lab:
    with st.container(key="bar_lab"):
        l1, l2, l3 = st.columns([1.7, 0.6, 1.6], vertical_alignment="bottom")
        n_tr = l1.segmented_control("Training experiments given to every model", [6, 10, 15, 20, 30, 40], default=10,
                                    key="lab_n") or 10
        lab_seed = int(l2.number_input("Seed", 0, 999, 3, key="lab_seed"))
        test_kind = l3.segmented_control("Test on 600 unseen points", ["same", "new"], default="same", key="lab_kind",
                                         format_func=lambda k: "Same range" if k == "same" else "Conditions never tried") or "same"
    st.write("")
    with st.spinner("Training 6 models…"):
        res, slices, sl, tslice = lab(n_tr, lab_seed, test_kind)
    c1, c2 = st.columns([1, 1.15], gap="small")
    with c1:
        with st.container(key="card_mae"):
            head("Prediction error", "Average error in % points of Cd removed. Lower is better.")
            r = res.sort_values("mae", ascending=False)
            fig = go.Figure(go.Bar(y=r.model, x=r.mae, orientation="h", width=0.55,
                                   marker_color=[ACC if k == "hybrid" else "#C9C4B8" for k in r.key],
                                   text=[f"{v:.1f}" for v in r.mae], textposition="outside", cliponaxis=False,
                                   textfont=dict(color=INK), hovertemplate="%{y}: %{x:.2f} points<extra></extra>"))
            fig.update_yaxes(showgrid=False, tickfont=dict(color=INK))
            fig.update_xaxes(title="% points", range=[0, r.mae.max() * 1.2])
            show(style(fig, 290, legend=False, cat_y=True))
        st.write("")
        with st.container(key="card_cov"):
            head("Can you trust the error bars?", "Share of the 600 test points where the truth falls inside the model’s "
                                                   "90 % error bar. Honest is close to 90 %.")
            rows = ""
            for _, rr in res.dropna(subset=["cov"]).iterrows():
                good = rr["cov"] >= .8
                rows += (f'<div class="dest"><div class="d"><span class="sw" style="background:{MODEL_STYLE[rr.key][1]}"></span>'
                         f'{rr.model} · <span class="mono">{100 * rr["cov"]:.0f} %</span></div>'
                         + ('<span class="chip ok">✓ Honest</span>' if good else
                            '<span class="chip bad">✕ Over-confident</span>') + '</div>')
            st.markdown(rows, unsafe_allow_html=True)
    with c2, st.container(key="card_beliefs"):
        head("What each model believes", "Cd removed vs crystals grown at 78 °C, 5 % sulfate, 52 % P2O5.")
        fig = go.Figure()
        fig.add_scatter(x=sl, y=100 * tslice, mode="lines", line=dict(color=INK, width=2, dash="dot"), name="Hidden real plant")
        for k in ("physics", "nn", "gp", "hybrid"):
            if k not in slices:
                continue
            nm, col, dash = MODEL_STYLE[k]
            fig.add_scatter(x=sl, y=100 * slices[k], mode="lines", name=nm,
                            line=dict(color=col, dash=dash, width=2.5 if k == "hybrid" else 1.75),
                            hovertemplate=nm + ": %{y:.0f} %<extra></extra>")
        fig.update_xaxes(title="crystals grown (wt %)")
        fig.update_yaxes(title="Cd removed (%)", range=[0, 100])
        show(style(fig, 540))
    st.markdown('<p class="note" style="margin-top:10px">Same hidden plant as the AI optimiser. Neural network = 5 small networks '
                'averaged, trained on this CPU in under a second.</p>', unsafe_allow_html=True)


# ================================================================== 5 · evidence
with tab_proof:
    e1, e2 = st.columns(2, gap="small")
    acc = ROOT / "results" / "accuracy_summary.csv"
    if acc.exists():
        a = pd.read_csv(acc)
        with e1, st.container(key="card_acc"):
            head("Prediction error vs amount of data", "Mean of 30 repetitions on the hidden plant.")
            tk = st.segmented_control("Test", ["in_domain", "extrapolation"], default="in_domain", key="acc_kind",
                                      label_visibility="collapsed",
                                      format_func=lambda t: "Inside the explored range" if t == "in_domain" else "Conditions never tried") or "in_domain"
            fig = go.Figure()
            for k, (nm, col, dash) in MODEL_STYLE.items():
                d = a[(a.test == tk) & (a.model == k)]
                fig.add_scatter(x=d.n, y=d.mae, mode="lines+markers", name=nm,
                                line=dict(color=col, dash=dash, width=2.5 if k == "hybrid" else 1.75),
                                marker=dict(size=7, line=dict(color=SURF, width=1.5)),
                                hovertemplate=nm + ": %{y:.1f} points at n=%{x}<extra></extra>")
            fig.update_xaxes(title="training experiments")
            fig.update_yaxes(title="% points (log scale)", type="log", tickvals=[1, 2, 5, 10, 20, 50])
            show(style(fig, 400))
    bo_raw = ROOT / "results" / "bo_raw.json"
    if bo_raw.exists():
        d = json.loads(bo_raw.read_text())
        with e2, st.container(key="card_bo"):
            head("How fast each method finds the best setting", "Median of 30 campaigns, Khouribga rock. Gap to the true "
                                                                "best in $ per t P2O5.")
            fig = go.Figure()
            names = {"random": ("Random", "#C9C4B8"), "rsm": ("Classic RSM", GRAY),
                     "gp_bo": ("Pure-ML optimiser", S2), "hybrid": ("Hybrid AI (ours)", ACC)}
            for m, (nm, col) in names.items():
                runs = [r for r in d["runs"] if r["scenario"] == "static" and r["method"] == m]
                M = np.full((len(runs), 40), 200.0)
                for i, r in enumerate(runs):
                    for n, reg, okk in r["regret"]:
                        if n <= 40 and reg is not None and okk:
                            M[i, n - 1] = min(reg, 200)
                fig.add_scatter(x=np.arange(1, 41), y=np.median(M, 0), mode="lines", name=nm,
                                line=dict(color=col, width=2.5 if m == "hybrid" else 1.75),
                                hovertemplate=nm + ": %{y:.1f} $/t after %{x} tests<extra></extra>")
            fig.add_hline(y=5, line=dict(color=INK, width=1, dash="dot"))
            fig.add_annotation(x=40, y=np.log10(5), text="within 5 $/t", showarrow=False, xanchor="right", yanchor="bottom",
                               font=dict(size=11.5, color=INK))
            fig.update_xaxes(title="plant experiments")
            fig.update_yaxes(title="$ per t P2O5 (log scale)", type="log", range=[np.log10(1.5), np.log10(260)],
                             tickvals=[2, 5, 10, 20, 50, 100, 200], ticktext=["2", "5", "10", "20", "50", "100", "none yet"])
            show(style(fig, 444))
    rv = ROOT / "results" / "real_validation.json"
    if rv.exists():
        v = json.loads(rv.read_text())
        st.write("")
        with st.container(key="card_real"):
            head("Checks against real published data",
                 "× = leave-one-out error divided by the spread of the data. Below 1 beats guessing the average.")
            rows = [dict(Study="Mahloub 2026 (UM6P)", Test="Formula set on one published point predicts the other",
                         Result=f"{v['V1_mahloub']['held_out_point']['model']['6.0']} % vs 94.67 % published")]
            b = v["V2_bounou_LOO"]["Cd"]
            rows.append(dict(Study="Bounou 2013 · 9 runs", Test="Hide one run, predict it",
                             Result=f"Paper’s model {b['paper model: full interactions']['nrmse']}× · average alone "
                                    f"{b['mean (no model)']['nrmse']}×"))
            for key, label in (("V5_bchitou_LOO", "Bchitou 1996 · 31 runs"), ("V6_hajem_LOO", "Hajem 2010 · 32 runs")):
                if key in v:
                    r_ = {k: x for k, x in v[key].items() if not k.startswith("_")}
                    simp = min(x["nrmse"] for k, x in r_.items() if "simplified" in k)
                    rows.append(dict(Study=label, Test="Hide one run, predict it",
                                     Result=f"15-term RSM {r_['paper RSM: full quadratic (15 terms)']['nrmse']}× · 3-term {simp}× · "
                                            f"GP {r_['GP (ML)']['nrmse']}× · neural net {r_['neural network (ML)']['nrmse']}×"))
            c4 = v["V4_arhouni_calibration"]["no additive"]
            rows.append(dict(Study="Arhouni 2026", Test="Twin calibration (not a validation)",
                             Result=f"Gypsum Cd {c4['pg_cd'][1]} vs {c4['pg_cd'][0]} · Ra-226 {c4['pg_ra'][1]} vs {c4['pg_ra'][0]}"))
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.markdown('<p class="note">Lesson: with 10–30 experiments, a few meaningful terms beat flexible models. '
                        'That is why the hybrid puts the known physics in the structure and lets ML learn only the correction.</p>',
                        unsafe_allow_html=True)
    st.write("")
    with st.expander("Sources · every number traced"):
        src = ROOT / "SOURCES.md"
        if src.exists():
            st.markdown(src.read_text())
