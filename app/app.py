"""Cadmium-Fate AI: decision dashboard (French by default, English with the FR / EN switch).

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

# ---- language: the FR / EN switch lives in the scenario bar (key "lang"); French by default
LANG = st.session_state.get("lang") or "fr"


def L(en, fr):
    """The French or the English text, following the FR / EN switch."""
    return fr if LANG == "fr" else en


_boot = st.empty()
_boot.caption(L("Loading the models… the first launch on a new laptop can take up to a minute.",
                "Chargement des modèles… le premier lancement sur un nouvel ordinateur peut prendre une minute."))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from ocpcd.simulator import (Rock, Controls, simulate, line_balance, cd_removal, chemical_yield, measure,
                             BOUNDS, VARS, DEFAULT, REAL_PLANT)
from ocpcd.constants import DESTINATIONS, EU_SOIL_IMPROVER_CD, EPA_AG_RA226, JORF_PG_MT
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
    "physics": (L("Textbook formula", "Formule théorique"), GRAY, "dash"),
    "physfit": (L("Formula refitted", "Formule recalée"), S3, "solid"),
    "gp": (L("Gaussian process", "Processus gaussien"), S2, "solid"),
    "xgb": (L("Gradient-boosted trees", "Arbres boostés"), S4, "solid"),
    "nn": (L("Neural network", "Réseau de neurones"), S5, "solid"),
    "hybrid": (L("Hybrid (ours)", "Hybride (le nôtre)"), ACC, "solid")}
ROUTE = {"segregate": (L("Sludge kept separate", "Boues séparées"), ACC),
         "mix": (L("Sludge onto the stack", "Boues mélangées au gypse"), S2)}
LABELS = {"T_dec": L("Temperature", "Température"), "solids_dec": L("Crystals grown", "Cristaux formés"),
          "sulfate_dec": L("Free sulfate", "Sulfate libre"), "p2o5_dec": L("Acid strength", "Concentration de l’acide"),
          "silica_kg": L("Silica added", "Silice ajoutée"), "flyash_kg": L("Fly ash added", "Cendres volantes ajoutées")}
UNITS = {"T_dec": "°C", "solids_dec": "wt %", "sulfate_dec": "wt %", "p2o5_dec": "wt % P2O5",
         "silica_kg": "kg/t P2O5", "flyash_kg": "kg/t P2O5"}
FMT = {"T_dec": "%.2f °C", "solids_dec": "%.2f %%", "sulfate_dec": "%.2f %%", "p2o5_dec": "%.2f %%",
       "silica_kg": "%.2f kg/t", "flyash_kg": "%.2f kg/t"}
SHORT = {"T_dec": "T °C", "solids_dec": L("crystals %", "cristaux %"), "sulfate_dec": L("sulfate %", "sulfate %"),
         "p2o5_dec": "P2O5 %", "silica_kg": L("silica kg/t", "silice kg/t"), "flyash_kg": L("fly ash kg/t", "cendres kg/t")}
DEST_NAME = {"Agriculture (EU soil improver + EPA Ra)": L("Agriculture (EU soil improver + EPA Ra)",
                                                          "Agriculture (amendement UE + Ra EPA)"),
             "Construction / roads (Ra-eq)": L("Construction / roads (Ra-eq)", "Construction / routes (Ra-éq)"),
             "Stack (no reuse)": L("Stack (no reuse)", "Stockage (pas de réutilisation)")}
DEST_SHORT = {"Agriculture (EU soil improver + EPA Ra)": L("agriculture", "agricole"),
              "Construction / roads (Ra-eq)": L("construction", "construction"),
              "Stack (no reuse)": L("stack", "stockage")}
PER_T = L("$ per t P2O5", "$ par t P2O5")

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
.field .fv {{height:44px; display:flex; align-items:center; gap:10px; white-space:nowrap; overflow:hidden;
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


def guide(intro, items, open_=False):
    """A plain-language 'how to read this tab' box: one line per element on the page."""
    with st.expander(L("How to read this tab", "Comment lire cet onglet"), icon=":material/help:", expanded=open_):
        rows = "".join(f'<div class="dest"><div class="d"><b>{name}</b></div><div class="r">{text}</div></div>'
                       for name, text in items)
        st.markdown(f'<p class="note" style="margin:0 0 8px">{intro}</p>{rows}', unsafe_allow_html=True)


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
    return {L("P2O5 lost in the reactor", "P2O5 perdu au réacteur"): p.price_p2o5 * (100 - o["yield_pct"]) / 100,
            L("P2O5 lost with the Cd sludge", "P2O5 perdu avec les boues de Cd"): p.price_p2o5 * o["p2o5_loss_dec_pct"] / 100,
            L("Heating", "Chauffage"): p.heat_cost * max(0.0, ctl["T_dec"] - 60),
            L("Silica + fly ash", "Silice + cendres volantes"): p.price_silica * ctl["silica_kg"] / 1000
            + p.price_flyash * ctl["flyash_kg"] / 1000,
            L("Separate sludge disposal", "Mise en dépôt des boues séparées"): p.hazwaste_cost * o["haz_sludge_kg"] / 1000}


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
        miss.append(L(f"acid Cd {o_['cd_acid']:.1f} (target {target:.0f})",
                      f"Cd de l’acide {o_['cd_acid']:.1f} (cible {target:.0f})"))
    if cd_lim is not None and o_["cd_pg"] > cd_lim + 0.005:
        miss.append(L(f"gypsum Cd {o_['cd_pg']:.2f} mg/kg (limit {cd_lim})",
                      f"Cd du gypse {o_['cd_pg']:.2f} mg/kg (limite {cd_lim})"))
    if ra_lim is not None and o_["ra_pg"] > ra_lim + 0.5:
        miss.append(L(f"Ra-226 {o_['ra_pg']:.0f} Bq/kg (limit {ra_lim:.0f})",
                      f"Ra-226 {o_['ra_pg']:.0f} Bq/kg (limite {ra_lim:.0f})"))
    st.session_state["fix_msg"] = (not miss, label, o_["cost_usd"], miss, where)


def gypsum_note(cd_pg, ra_pg):
    over = [L(f"Cd {cd_pg:.2f} mg/kg (limit {EU_SOIL_IMPROVER_CD})", f"Cd {cd_pg:.2f} mg/kg (limite {EU_SOIL_IMPROVER_CD})")] \
        if cd_pg > EU_SOIL_IMPROVER_CD else []
    over += [L(f"Ra-226 {ra_pg:.0f} Bq/kg (limit {EPA_AG_RA226:.0f})", f"Ra-226 {ra_pg:.0f} Bq/kg (limite {EPA_AG_RA226:.0f})")] \
        if ra_pg > EPA_AG_RA226 else []
    if not over:
        return L(f" <b>Gypsum:</b> Cd {cd_pg:.2f} mg/kg and Ra-226 {ra_pg:.0f} Bq/kg, both under the farm limits.",
                 f" <b>Gypse :</b> Cd {cd_pg:.2f} mg/kg et Ra-226 {ra_pg:.0f} Bq/kg, tous deux sous les limites agricoles.")
    joined = L(" and ", " et ").join(over)
    return L(f" <b>Gypsum:</b> over the farm limit on {joined}. The AI optimises the acid and its cost; "
             f"press “Open this setting in the Plant twin” to see whether any setting can fix the gypsum.",
             f" <b>Gypse :</b> au-dessus de la limite agricole pour {joined}. L’IA optimise l’acide et son coût ; "
             f"cliquez sur « Ouvrir ce réglage dans le jumeau » pour voir si un réglage peut corriger le gypse.")


def fix_report(where):
    """Show the result of a Fix / Best-setting click once, next to the button that was clicked."""
    msg = st.session_state.get("fix_msg")
    if not msg or msg[4] != where:
        return
    del st.session_state["fix_msg"]
    ok_all, label, cost_, miss, _ = msg
    if ok_all:
        st.success(L(f"Done. Acid on target and gypsum within {label}, for {cost_:.1f} $ per t P2O5.",
                     f"Fait. Acide à la cible et gypse dans {label}, pour {cost_:.1f} $ par t P2O5."),
                   icon=":material/check_circle:")
    else:
        st.warning(L(f"Closest possible setting set ({cost_:.1f} $ per t P2O5). Still over: {'; '.join(miss)}. "
                     "No setting can fix that with this rock: it needs a different rock blend or a radium removal step.",
                     f"Réglage le plus proche appliqué ({cost_:.1f} $ par t P2O5). Encore au-dessus : {' ; '.join(miss)}. "
                     "Aucun réglage ne peut corriger cela avec cette roche : il faut un autre mélange de roches ou une "
                     "étape d’élimination du radium."),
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
TARGET_NAME = {20: "20", 30: "30", 40: "40", 60: L("60 · EU", "60 · UE")}
PRESETS = {"khouribga": L("Khouribga (published data)", "Khouribga (données publiées)"),
           "new": L("New ore: high Cd, low silica", "Nouveau minerai : Cd élevé, peu de silice"),
           "custom": L("Custom rock", "Roche personnalisée")}

with st.container(key="bar_scenario"):
    c1, c2, c3, c4, c5, c6 = st.columns([1.12, 1.6, 0.5, 0.52, 1.42, 0.52], vertical_alignment="bottom")
    preset_k = c1.selectbox(L("Phosphate rock", "Roche phosphatée"), list(PRESETS), format_func=PRESETS.get,
                            key="preset")
    preset = PRESETS[preset_k]
    target = c2.segmented_control(L("Acid Cd target, mg Cd per kg P2O5", "Cible Cd de l’acide, mg Cd par kg P2O5"),
                                  [20, 30, 40, 60], default=20, key="target", format_func=lambda v: TARGET_NAME[v],
                                  help=L("EU limit today: 60. OCP’s low-cadmium fertilisers for Europe are under 20 since 2025.",
                                         "Limite UE aujourd’hui : 60. Les engrais bas cadmium d’OCP pour l’Europe sont "
                                         "sous 20 depuis 2025.")) or 20
    target = float(target)
    rock = Rock() if preset_k == "khouribga" else Rock(cd=28.0, sio2_reactive=0.95)
    with c3.popover(L("Rock", "Roche"), icon=":material/tune:", width="stretch", disabled=preset_k != "custom",
                    help=L("Pick “Custom rock” to edit the rock analysis.",
                           "Choisissez « Roche personnalisée » pour modifier l’analyse de la roche.")):
        if preset_k == "custom":
            rock = Rock(cd=st.slider(L("Cd in rock (mg/kg)", "Cd dans la roche (mg/kg)"), 5.0, 45.0, 15.5, 0.5),
                        sio2_reactive=st.slider(L("Reactive silica (wt %)", "Silice réactive (% massique)"), 0.5, 1.4, 1.1, 0.05),
                        ra226=st.slider(L("Radium-226 (Bq/kg)", "Radium-226 (Bq/kg)"), 300.0, 1600.0, 1032.0, 10.0),
                        p2o5=st.slider(L("P2O5 in rock (wt %)", "P2O5 dans la roche (% massique)"), 27.0, 33.0, 30.5, 0.1))
    with c4.popover(L("Prices", "Prix"), icon=":material/payments:", width="stretch"):
        st.caption(L("Example values. Change them and every number updates. Costs count only what the knobs change, "
                     "in $ per tonne of P2O5.",
                     "Valeurs d’exemple. Changez-les et tous les chiffres se mettent à jour. Les coûts ne comptent que ce "
                     "que les réglages changent, en $ par tonne de P2O5."))
        econ = dict(price_p2o5=st.number_input(L("Value of P2O5 ($ per t)", "Valeur du P2O5 ($ par t)"),
                                               300.0, 2000.0, 1000.0, 50.0, key="pr_p2o5"),
                    hazwaste_cost=st.number_input(L("Separate sludge disposal ($ per t wet)",
                                                    "Dépôt des boues séparées ($ par t humide)"),
                                                  0.0, 1000.0, 250.0, 25.0, key="pr_haz"),
                    heat_cost=st.number_input(L("Heating ($ per t P2O5 per °C above 60)",
                                                "Chauffage ($ par t P2O5 et par °C au-dessus de 60)"),
                                              0.0, 3.0, 0.6, 0.1, key="pr_heat"),
                    price_silica=st.number_input(L("Silica ($ per t)", "Silice ($ par t)"), 0.0, 500.0, 150.0, 10.0,
                                                 key="pr_sil"),
                    price_flyash=st.number_input(L("Fly ash ($ per t)", "Cendres volantes ($ par t)"), 0.0, 200.0, 20.0,
                                                 5.0, key="pr_fa"))
    c5.markdown(f'<div class="field"><div class="fl">{L("Rock analysis", "Analyse de la roche")}</div><div class="fv">'
                f'<span>Cd <b>{rock.cd:g}</b> mg/kg</span><span>SiO2 <b>{rock.sio2_reactive:g}</b> %</span>'
                f'<span>Ra-226 <b>{rock.ra226:g}</b> Bq/kg</span></div></div>', unsafe_allow_html=True)
    c6.segmented_control(L("Language", "Langue"), ["fr", "en"], default="fr", key="lang",
                         format_func=lambda k: k.upper())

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
<span>{L("Decadmiation workbench · OCP AI applications 2026", "Atelier de décadmiation · OCP, applications de l’IA 2026")}</span></div>
<div class="readouts">
<div class="ro"><span>{L("Cd entering the acid", "Cd entrant dans l’acide")}</span><b>{CD_IN:.1f}<small>mg/kg P2O5</small></b></div>
<div class="ro"><span>{L("Acid target", "Cible de l’acide")}</span><b>{target:.0f}<small>mg/kg P2O5</small></b></div>
<div class="ro"><span>{L("Removal needed", "Élimination nécessaire")}</span><b>{NEED:.0f}<small>{L("% of the Cd", "% du Cd")}</small></b></div>
<div class="ro"><span>{L("Engine", "Moteur")}</span><b style="font-family:inherit;font-size:.95rem"><i class="live"></i>{L("Hybrid model · offline CPU", "Modèle hybride · CPU hors ligne")}</b></div>
</div></div>""", unsafe_allow_html=True)

tab_guide, tab_twin, tab_ai, tab_map, tab_val, tab_lab, tab_proof = st.tabs(
    [L("Start here", "Commencer ici"), L("Plant twin", "Jumeau de l’usine"), L("AI optimiser", "Optimiseur IA"),
     L("Targets", "Cibles"), L("Value", "Valeur"), L("Model lab", "Labo des modèles"),
     L("Evidence", "Preuves")])


# ================================================================== 0 · start here
with tab_guide:
    st.markdown('<div class="callout info">' + L(
        "<b>The project in one sentence.</b> When OCP removes cadmium (Cd) from phosphoric acid, the cadmium does not "
        "disappear: it moves into the phosphogypsum or into a sludge. This application is an AI that finds the cheapest "
        "way to clean the acid with as few plant tests as possible, and shows where the cadmium goes.",
        "<b>Le projet en une phrase.</b> Quand OCP retire le cadmium (Cd) de l’acide phosphorique, le cadmium ne disparaît "
        "pas : il passe dans le phosphogypse ou dans une boue. Cette application est une IA qui trouve la façon la moins "
        "chère de nettoyer l’acide, avec le moins d’essais possible en usine, et qui montre où va le cadmium.") + '</div>',
        unsafe_allow_html=True)
    st.write("")
    g1, g2 = st.columns(2, gap="small")
    with g1, st.container(key="card_guide_steps"):
        head(L("Try it in 3 steps", "L’essayer en 3 étapes"))
        st.markdown("".join(f'<div class="dest"><div class="d"><b>{a}</b></div><div class="r">{b}</div></div>' for a, b in [
            (L("1 · Choose the scenario", "1 · Choisir le scénario"),
             L("In the bar at the top: the phosphate rock, the Cd target for the acid (mg of Cd per kg of P2O5), the prices "
               "and the language. Every tab uses these choices.",
               "Dans la barre du haut : la roche phosphatée, la cible de Cd pour l’acide (mg de Cd par kg de P2O5), les prix "
               "et la langue. Tous les onglets utilisent ces choix.")),
            (L("2 · Run the AI", "2 · Lancer l’IA"),
             L("Open “AI optimiser”, click “New campaign”, then “AI: run 5 more” a few times. Each click is one plant test "
               "chosen by the AI. Watch the cost fall.",
               "Ouvrez « Optimiseur IA », cliquez sur « Nouvelle campagne », puis plusieurs fois sur « IA : 5 essais de plus ». "
               "Chaque clic est un essai en usine choisi par l’IA. Regardez le coût baisser.")),
            (L("3 · Read the result", "3 · Lire le résultat"),
             L("Click “Open this setting in the Plant twin” to see where the cadmium goes and whether the gypsum can be "
               "reused. “Value” turns the result into dollars per year.",
               "Cliquez sur « Ouvrir ce réglage dans le jumeau » pour voir où va le cadmium et si le gypse est réutilisable. "
               "« Valeur » traduit le résultat en dollars par an.")),
        ]), unsafe_allow_html=True)
    with g2, st.container(key="card_guide_tabs"):
        head(L("What each tab shows", "Ce que montre chaque onglet"))
        st.markdown("".join(f'<div class="dest"><div class="d"><b>{a}</b></div><div class="r">{b}</div></div>' for a, b in [
            (L("Plant twin", "Jumeau de l’usine"),
             L("A virtual copy of the plant. Move the settings and see the Cd left in the acid, the Cd and radium in the "
               "gypsum, and the cost.",
               "Une copie virtuelle de l’usine. On bouge les réglages et on voit le Cd restant dans l’acide, le Cd et le "
               "radium dans le gypse, et le coût.")),
            (L("AI optimiser", "Optimiseur IA"),
             L("The AI at work: it picks each test, learns from the result and proposes the best setting.",
               "L’IA au travail : elle choisit chaque essai, apprend du résultat et propose le meilleur réglage.")),
            (L("Targets", "Cibles"),
             L("What a cleaner acid costs: 60, 40 or 20 mg of Cd per kg of P2O5.",
               "Ce que coûte un acide plus propre : 60, 40 ou 20 mg de Cd par kg de P2O5.")),
            (L("Value", "Valeur"),
             L("What OCP could save per tonne and per year, and the tonnes of Cd sent to the gypsum at Jorf Lasfar scale.",
               "Ce qu’OCP pourrait économiser par tonne et par an, et les tonnes de Cd envoyées au gypse à l’échelle de Jorf "
               "Lasfar.")),
            (L("Model lab", "Labo des modèles"),
             L("Six AI models trained live on the same few tests, so you can compare their errors.",
               "Six modèles d’IA entraînés en direct sur les mêmes quelques essais, pour comparer leurs erreurs.")),
            (L("Evidence", "Preuves"),
             L("The test results (30 repetitions) and the checks against real published studies, with every source.",
               "Les résultats des tests (30 répétitions) et les vérifications sur des études publiées réelles, avec toutes "
               "les sources.")),
        ]), unsafe_allow_html=True)
    st.write("")
    with st.container(key="card_guide_words"):
        head(L("Words used in the app", "Les mots de l’application"))
        st.markdown("".join(f'<div class="dest"><div class="d"><b>{a}</b></div><div class="r">{b}</div></div>' for a, b in [
            ("P2O5", L("The useful part of the acid. Costs and Cd are counted per tonne or per kg of P2O5.",
                       "La partie utile de l’acide. Les coûts et le Cd sont comptés par tonne ou par kg de P2O5.")),
            (L("Phosphogypsum (gypsum)", "Phosphogypse (gypse)"),
             L("The solid by-product of the acid, about 5 t per t of acid. It can be reused in farming or roads if it is "
               "clean enough.",
               "Le sous-produit solide de l’acide, environ 5 t par t d’acide. On peut le réutiliser en agriculture ou sur "
               "les routes s’il est assez propre.")),
            (L("Sludge", "Boues"),
             L("Where the removed cadmium ends up. Mixed into the gypsum (cheap, but the gypsum gets dirty) or kept separate.",
               "Là où finit le cadmium retiré. Mélangées au gypse (moins cher, mais le gypse devient sale) ou gardées à part.")),
            (L("Plant test", "Essai en usine"),
             L("One run of the reactor with one setting, about a day. The AI tries to need as few as possible.",
               "Un passage du réacteur avec un réglage, environ une journée. L’IA cherche à en demander le moins possible.")),
            (L("Error bar", "Barre d’erreur"),
             L("How sure the AI is. Narrow near tests already made, wide where it has not looked yet.",
               "À quel point l’IA est sûre d’elle. Étroite près des essais déjà faits, large là où elle n’a pas encore regardé.")),
            (L("Simulation", "Simulation"),
             L("All results come from a simulated plant built from published data. No OCP plant data is used.",
               "Tous les résultats viennent d’une usine simulée construite à partir de données publiées. Aucune donnée "
               "d’usine OCP n’est utilisée.")),
        ]), unsafe_allow_html=True)


# ================================================================== 1 · plant twin
with tab_twin:
    guide(L("A virtual copy of the plant. Change a setting on the left and every number updates.",
            "Une copie virtuelle de l’usine. Changez un réglage à gauche et tous les chiffres se mettent à jour."), [
        (L("Operating point", "Point de fonctionnement"),
         L("The settings of the cleaning step: temperature, amount of crystals, sulfate, acid strength, silica, fly ash. "
           "The two buttons set it for you: the cheapest setting for your target, or the best setting overall.",
           "Les réglages de l’étape de nettoyage : température, quantité de cristaux, sulfate, force de l’acide, silice, "
           "cendres volantes. Les deux boutons règlent tout pour vous : le réglage le moins cher pour votre cible, ou le "
           "meilleur réglage.")),
        (L("The four numbers", "Les quatre chiffres"),
         L("Cd left in the acid (must be under the target), Cd and radium in the gypsum (decide if it can be reused), and "
           "the cost of this setting in $ per tonne of P2O5. Green is good, red is a problem. “Show the result on” switches between the textbook formula and the hidden simulated "
           "plant.",
           "Cd restant dans l’acide (doit être sous la cible), Cd et radium dans le gypse (décident s’il est réutilisable), "
           "et le coût de ce réglage en $ par tonne de P2O5. Vert : bon, rouge : problème. « Afficher le résultat sur » passe de la formule théorique à l’usine simulée "
           "cachée.")),
        (L("Where the cadmium goes", "Où va le cadmium"),
         L("A flow diagram: of all the cadmium in the rock, how much ends in the acid, the gypsum and the sludge.",
           "Un schéma de flux : de tout le cadmium de la roche, combien finit dans l’acide, le gypse et les boues.")),
        (L("Cost breakdown", "Détail du coût"),
         L("What the setting costs, part by part: heating, crystals, lost P2O5, sludge disposal.",
           "Ce que coûte le réglage, poste par poste : chauffage, cristaux, P2O5 perdu, dépôt des boues.")),
        (L("Can this gypsum be reused?", "Ce gypse peut-il être réutilisé ?"),
         L("Each use (farming, roads, building…) with its limit and a verdict. A “Fix it” button finds the closest setting "
           "that makes the gypsum fit that use, when one exists.",
           "Chaque usage (agriculture, routes, bâtiment…) avec sa limite et un verdict. Un bouton « Corriger » cherche le "
           "réglage le plus proche qui rend le gypse acceptable pour cet usage, quand il existe.")),
    ])
    left, right = st.columns([1, 2.6], gap="small")
    with left, st.container(key="card_controls"):
        head(L("Operating point", "Point de fonctionnement"),
             L("Manual mode: you set the plant by hand. Starts at UM6P’s published optimum (Mahloub 2026).",
               "Mode manuel : vous réglez l’usine à la main. Départ à l’optimum publié par l’UM6P (Mahloub 2026)."))
        # the value sits at the right end of the label line (aligned with the track), not floating over the thumb
        ctl = {k: st.slider(f"{LABELS[k]} `{FMT[k] % st.session_state.get(f'tw_{k}', float(getattr(Controls(), k)))}`",
                            float(BOUNDS[k][0]), float(BOUNDS[k][1]), float(getattr(Controls(), k)),
                            step=0.01, format=FMT[k], key=f"tw_{k}") for k in VARS}
        route = st.segmented_control(L("Where the Cd sludge goes", "Où vont les boues de Cd"), ["mix", "segregate"],
                                     default="mix", key="tw_route",
                                     format_func=lambda r: L("Onto the stack", "Mélangées au gypse") if r == "mix"
                                     else L("Kept separate", "Séparées")) or "mix"
        model = st.segmented_control(L("Show the result on", "Afficher le résultat sur"), ["book", "real"], default="book",
                                     key="tw_model",
                                     format_func=lambda m: L("Textbook formula", "Formule théorique") if m == "book"
                                     else L("Real plant", "Usine réelle"),
                                     help=L("Textbook formula: what the published equations predict, the way it is done "
                                            "by hand. Real plant: the plant the AI runs its tests on (hidden from the AI; "
                                            "in a real project, the plant itself). The same setting gives different "
                                            "numbers on the two: that gap is why the AI is needed.",
                                            "Formule théorique : ce que prédisent les équations publiées, comme on le fait "
                                            "à la main. Usine réelle : l’usine sur laquelle l’IA fait ses essais (cachée à "
                                            "l’IA ; dans un vrai projet, l’usine elle-même). Le même réglage donne des "
                                            "chiffres différents sur les deux : cet écart est la raison d’être de l’IA.")) or "book"
        REAL = model == "real"
        P_TW = twin_plant(ECON_KEY, REAL)
        ROUTE_TW = route                 # kept: later tabs reuse the name `route` in loops
        st.button(L(f"Cheapest setting for {target:.0f} mg/kg", f"Réglage le moins cher pour {target:.0f} mg/kg"),
                  icon=":material/calculate:", width="stretch",
                  on_click=set_twin, args=(formula_setting(ROCK_KEY, ECON_KEY, route, target),),
                  help=L("Sets the six knobs with the textbook formula, the way it is done by hand today.",
                         "Règle les six paramètres avec la formule théorique, comme on le fait à la main aujourd’hui."))
        st.markdown(f'<p class="note" style="margin:6px 0 0">'
                    + L("Set with the textbook formula. The AI optimiser tab shows what the real plant gives with it.",
                        "Réglé avec la formule théorique. L’onglet Optimiseur IA montre ce que donne l’usine réelle "
                        "avec ce réglage.") + '</p>', unsafe_allow_html=True)
        lims = [v for v in DESTINATIONS.values() if v.get("cd_pg") is not None or v.get("ra_pg") is not None]
        CD_ALL = min(v["cd_pg"] for v in lims if v.get("cd_pg") is not None)
        RA_ALL = min(v["ra_pg"] for v in lims if v.get("ra_pg") is not None)
        st.button(L("Best setting", "Meilleur réglage"), icon=":material/verified:", width="stretch", type="primary",
                  on_click=apply_clean,
                  args=(ROCK_KEY, ECON_KEY, target, CD_ALL, RA_ALL, L("every limit", "toutes les limites"), "top", REAL),
                  help=L(f"Cheapest setting that meets the acid target and keeps the gypsum under Cd {CD_ALL} mg/kg and "
                         f"Ra-226 {RA_ALL:.0f} Bq/kg (farm and building use), on the plant chosen above. Keeps the sludge "
                         "separate. If the rock makes a limit impossible, it sets the closest you can get and says which "
                         "limit is still over.",
                         f"Réglage le moins cher qui atteint la cible de l’acide et garde le gypse sous Cd {CD_ALL} mg/kg "
                         f"et Ra-226 {RA_ALL:.0f} Bq/kg (usage agricole et bâtiment), sur l’usine choisie ci-dessus. Garde "
                         "les boues séparées. Si la roche rend une limite impossible, il applique le réglage le plus proche "
                         "et dit quelle limite reste dépassée."))
        fix_report("top")
    o = simulate(rock, Controls(**ctl, route=route), P_TW)
    o_alt = simulate(rock, Controls(**ctl, route="segregate" if route == "mix" else "mix"), P_TW)
    o_book = simulate(rock, Controls(**ctl, route=route), BOOK)
    ok_acid, ok_pg, ok_ra = o["cd_acid"] <= target, o["cd_pg"] <= EU_SOIL_IMPROVER_CD, o["ra_pg"] <= EPA_AG_RA226
    with right:
        strip = st.container(key="strip_twin")
        k1, k2, k3, k4 = strip.columns(4, gap=None)
        tile(k1, L("Cd left in the acid", "Cd restant dans l’acide"), f"{o['cd_acid']:.1f}", L("mg per kg P2O5", "mg par kg P2O5"),
             L(f"Target {target:.0f}. {o['cd_removal_pct']:.0f} % of the Cd removed.",
               f"Cible {target:.0f}. {o['cd_removal_pct']:.0f} % du Cd éliminé."),
             "ok" if ok_acid else "bad",
             L("Meets target", "Cible atteinte") if ok_acid else L(f"{o['cd_acid'] - target:+.1f} over target",
                                                                   f"{o['cd_acid'] - target:+.1f} au-dessus de la cible"),
             meter=(o["cd_acid"], target, CD_IN, L(f"target {target:.0f}", f"cible {target:.0f}")))
        tile(k2, L("Cd in the gypsum", "Cd dans le gypse"), f"{o['cd_pg']:.2f}", L("mg per kg", "mg par kg"),
             L("EU limit for farm use: 1.5", "Limite UE pour l’usage agricole : 1,5"),
             "ok" if ok_pg else "bad",
             L("Under the limit", "Sous la limite") if ok_pg else L(f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the limit",
                                                                    f"{o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× la limite"),
             meter=(o["cd_pg"], EU_SOIL_IMPROVER_CD, 8.0, L("limit 1.5", "limite 1,5")))
        tile(k3, L("Radium-226 in the gypsum", "Radium-226 dans le gypse"), f"{o['ra_pg']:.0f}", L("Bq per kg", "Bq par kg"),
             L("US EPA limit for farm use: 370", "Limite EPA (USA) pour l’usage agricole : 370"),
             "ok" if ok_ra else "bad",
             L("Under the limit", "Sous la limite") if ok_ra else L(f"{o['ra_pg'] / EPA_AG_RA226:.1f}× the limit",
                                                                    f"{o['ra_pg'] / EPA_AG_RA226:.1f}× la limite"),
             meter=(o["ra_pg"], EPA_AG_RA226, 1000.0, L("limit 370", "limite 370")))
        tile(k4, L("Cost of this setting", "Coût de ce réglage"), f"{o['cost_usd']:.1f}", PER_T,
             L(f"Other sludge route: {o_alt['cost_usd']:.1f} $", f"Autre voie des boues : {o_alt['cost_usd']:.1f} $"),
             "info", L(f"{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ to switch", f"{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ pour changer"))
        if REAL:
            strip.markdown('<p class="note" style="margin:8px 2px 0">' + L(
                f"<b>Showing: real plant</b> (the plant the AI tests on). The textbook formula predicts "
                f"<b>{o_book['cd_acid']:.1f}</b> mg/kg acid Cd for this same setting; the real plant gives "
                f"<b>{o['cd_acid']:.1f}</b>. A value measured in one AI test can differ by about 3 % (test noise).",
                f"<b>Affiché : usine réelle</b> (l’usine des essais de l’IA). La formule théorique prédit "
                f"<b>{o_book['cd_acid']:.1f}</b> mg/kg de Cd dans l’acide pour ce même réglage ; l’usine réelle donne "
                f"<b>{o['cd_acid']:.1f}</b>. Une valeur mesurée lors d’un essai de l’IA peut varier d’environ 3 % "
                f"(bruit de mesure).") + '</p>', unsafe_allow_html=True)
        else:
            o_r = simulate(rock, Controls(**ctl, route=route), twin_plant(ECON_KEY, True))
            strip.markdown('<p class="note" style="margin:8px 2px 0">' + L(
                f"<b>Showing: textbook formula.</b> On the real plant the same setting gives <b>{o_r['cd_acid']:.1f}</b> "
                f"mg/kg acid Cd. Switch “Show the result on” to Real plant to see it.",
                f"<b>Affiché : formule théorique.</b> Sur l’usine réelle, le même réglage donne <b>{o_r['cd_acid']:.1f}</b> "
                f"mg/kg de Cd dans l’acide. Passez « Afficher le résultat sur » à Usine réelle pour le voir.") + '</p>',
                unsafe_allow_html=True)
        st.write("")
        c1, c2 = st.columns([1.1, 1], gap="small")
        with c1, st.container(key="card_sankey"):
            head(L("Where the cadmium goes", "Où va le cadmium"),
                 L("Grams of Cd per tonne of P2O5. Hover a band for the share.",
                   "Grammes de Cd par tonne de P2O5. Survolez une bande pour voir la part."))
            ta, tp, ts = o["cd_to_acid_g"], o["cd_to_pg_g"], o["cd_to_sludge_g"]
            tot = ta + tp + ts
            labels = [L(f"Rock  {tot:.1f} g", f"Roche  {tot:.1f} g"), L(f"Product acid  {ta:.1f} g", f"Acide produit  {ta:.1f} g"),
                      L(f"Gypsum stack  {tp:.1f} g", f"Gypse (stockage)  {tp:.1f} g")]
            colors = [INK, S2, GRAY]
            src, dst, val = [0, 0], [1, 2], [ta, tp]
            if route != "mix":
                labels.append(L(f"Separate sludge  {ts:.1f} g", f"Boues séparées  {ts:.1f} g")); colors.append(ACC)
                src.append(0); dst.append(3); val.append(ts)
            fig = go.Figure(go.Sankey(
                textfont=dict(family=FONT, size=12.5, color=INK),
                node=dict(label=labels, pad=26, thickness=14, color=colors, line=dict(width=0),
                          hovertemplate="%{label}<extra></extra>"),
                link=dict(source=src, target=dst, value=val,
                          color=["rgba(31,111,178,.24)", "rgba(143,138,126,.28)", "rgba(217,72,15,.30)"][:len(val)],
                          customdata=[L(f"{100 * v / tot:.0f} % of the cadmium", f"{100 * v / tot:.0f} % du cadmium")
                                      for v in val],
                          hovertemplate="%{customdata}<extra></extra>")))
            show(style(fig, 290, legend=False))
        with c2, st.container(key="card_cost"):
            parts = cost_parts(o, ctl, P_TW)
            head(L(f"Cost breakdown · {o['cost_usd']:.1f} $ per t P2O5", f"Détail du coût · {o['cost_usd']:.1f} $ par t P2O5"),
                 L("What each part of this setting costs.", "Ce que coûte chaque partie de ce réglage."))
            names, vals = list(parts), list(parts.values())
            fig = go.Figure(go.Bar(y=names, x=vals, orientation="h", marker_color="#5A564D", width=0.55,
                                   text=[f"{v:.1f}" for v in vals], textposition="outside", cliponaxis=False,
                                   textfont=dict(color=INK, size=12.5),
                                   hovertemplate="%{y}: %{x:.1f} " + PER_T + "<extra></extra>"))
            fig.update_yaxes(autorange="reversed", showgrid=False, tickfont=dict(color=INK))
            fig.update_xaxes(title=PER_T, range=[0, max(vals) * 1.22])
            show(style(fig, 290, legend=False, cat_y=True))
        st.write("")
        c1, c2 = st.columns([1.1, 1], gap="small")
        cd_floor, ra_floor = gypsum_floor(rock, P_TW)
        with c1, st.container(key="card_dest"):
            head(L("Can this gypsum be reused?", "Ce gypse peut-il être réutilisé ?"),
                 L("Now, and with the best setting that exists (sludge kept separate, maximum fly ash).",
                   "Maintenant, et avec le meilleur réglage possible (boues séparées, cendres volantes au maximum)."))
            rows, to_fix = "", []
            for name, lim in DESTINATIONS.items():
                why, fix, fixable = [], [], True
                if lim.get("cd_pg") is not None and o["cd_pg"] > lim["cd_pg"]:
                    why.append(L(f"Cd {o['cd_pg']:.2f} mg/kg, limit {lim['cd_pg']}", f"Cd {o['cd_pg']:.2f} mg/kg, limite {lim['cd_pg']}"))
                    if cd_floor <= lim["cd_pg"]:
                        fly = o_alt["cd_pg"] > lim["cd_pg"]
                        fix.append(L("Cd: fixable, keep the sludge separate" + (" and add fly ash" if fly else ""),
                                     "Cd : corrigeable, séparer les boues" + (" et ajouter des cendres volantes" if fly else "")))
                    else:
                        fixable = False
                        fix.append(L(f"Cd: not fixable by settings, best possible {cd_floor:.2f} (it enters the gypsum in the "
                                     "reactor, before the acid is treated)",
                                     f"Cd : non corrigeable par les réglages, au mieux {cd_floor:.2f} (il entre dans le gypse "
                                     "au réacteur, avant le traitement de l’acide)"))
                if lim.get("ra_pg") is not None and o["ra_pg"] > lim["ra_pg"]:
                    why.append(L(f"Ra-226 {o['ra_pg']:.0f} Bq/kg, limit {lim['ra_pg']:.0f}",
                                 f"Ra-226 {o['ra_pg']:.0f} Bq/kg, limite {lim['ra_pg']:.0f}"))
                    if ra_floor <= lim["ra_pg"]:
                        fix.append(L("Radium: fixable with fly ash", "Radium : corrigeable avec des cendres volantes"))
                    else:
                        fixable = False
                        need_ra = rock.ra226 * lim["ra_pg"] / ra_floor
                        fix.append(L(f"Radium: not fixable by settings, best possible {ra_floor:.0f}. Needs rock under "
                                     f"{need_ra:.0f} Bq/kg or a radium removal step",
                                     f"Radium : non corrigeable par les réglages, au mieux {ra_floor:.0f}. Il faut une roche "
                                     f"sous {need_ra:.0f} Bq/kg ou une étape d’élimination du radium"))
                if not why:
                    chip, txt = f'<span class="chip ok">✓ {L("Allowed", "Autorisé")}</span>', L("No limit exceeded.",
                                                                                             "Aucune limite dépassée.")
                elif fixable:
                    chip, txt = (f'<span class="chip info">→ {L("Fixable", "Corrigeable")}</span>',
                                 " · ".join(why) + "<br>" + "<br>".join(fix))
                    to_fix.append((name, lim))
                else:
                    chip, txt = (f'<span class="chip bad">✕ {L("Not possible", "Impossible")}</span>',
                                 " · ".join(why) + "<br>" + "<br>".join(fix))
                rows += f'<div class="dest"><div class="d">{DEST_NAME[name]}</div>{chip}<div class="r">{txt}</div></div>'
            st.markdown(rows, unsafe_allow_html=True)
            fix_report("dest")
            for name, lim in to_fix:
                short = DEST_SHORT[name]
                st.button(L(f"Fix it: make the gypsum {short}-grade", f"Corriger : rendre le gypse de qualité {short}"),
                          icon=":material/build:", width="stretch",
                          key=f"fix_{list(DESTINATIONS).index(name)}", on_click=apply_clean,
                          args=(ROCK_KEY, ECON_KEY, target, lim.get("cd_pg"), lim.get("ra_pg"),
                                L(f"the {short} limits", f"les limites {short}"), "dest", REAL),
                          help=L("Sets the six knobs to the cheapest setting that keeps the acid on target and this "
                                 "destination's gypsum limits met (sludge kept separate, fly ash as needed).",
                                 "Règle les six paramètres au réglage le moins cher qui garde l’acide à la cible et respecte "
                                 "les limites du gypse pour cette destination (boues séparées, cendres volantes si besoin)."))
        with c2:
            if route == "mix" and not ok_pg:
                callout("bad", L(f"<b>The cadmium was moved, not removed.</b> The acid is cleaner, but the gypsum now holds "
                                 f"{o['cd_pg']:.1f} mg Cd/kg, {o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× the EU farm limit. "
                                 f"Keeping the sludge separate brings the gypsum back to {o_alt['cd_pg']:.2f} mg/kg for "
                                 f"<b>{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ per t P2O5</b>.",
                                 f"<b>Le cadmium a été déplacé, pas éliminé.</b> L’acide est plus propre, mais le gypse contient "
                                 f"maintenant {o['cd_pg']:.1f} mg Cd/kg, soit {o['cd_pg'] / EU_SOIL_IMPROVER_CD:.1f}× la "
                                 f"limite agricole de l’UE. Séparer les boues ramène le gypse à {o_alt['cd_pg']:.2f} mg/kg "
                                 f"pour <b>{o_alt['cost_usd'] - o['cost_usd']:+.1f} $ par t P2O5</b>."))
            elif not ok_acid:
                callout("info", L(f"<b>The acid is still over the target.</b> {NEED:.0f} % of the Cd must be removed to reach "
                                  f"{target:.0f}. Press <b>Cheapest setting for {target:.0f} mg/kg</b>, or grow more crystals.",
                                  f"<b>L’acide est encore au-dessus de la cible.</b> Il faut éliminer {NEED:.0f} % du Cd pour "
                                  f"atteindre {target:.0f}. Cliquez sur <b>Réglage le moins cher pour {target:.0f} mg/kg</b>, "
                                  f"ou formez plus de cristaux."))
            elif ok_pg:
                callout("ok", L("<b>The acid meets the target and the gypsum’s cadmium is under the EU farm limit.</b>",
                                "<b>L’acide atteint la cible et le cadmium du gypse est sous la limite agricole de l’UE.</b>"))
            st.write("")
            ag = DESTINATIONS["Agriculture (EU soil improver + EPA Ra)"]
            if ra_floor > ag["ra_pg"] or cd_floor > ag["cd_pg"]:
                blocker = L("radium", "le radium") if ra_floor > ag["ra_pg"] else L("cadmium", "le cadmium")
                callout("info", L(f"<b>Bottom line for this rock:</b> the acid can meet any target here, but no process setting "
                                  f"makes the gypsum farm-grade: {blocker} stays over the limit even at the best setting. "
                                  f"That is a rock problem, not a settings problem. Knowing it before investing is the decision: "
                                  f"blend in low-radium rock, add a radium step, or keep the gypsum on the stack.",
                                  f"<b>Conclusion pour cette roche :</b> l’acide peut atteindre n’importe quelle cible, mais aucun "
                                  f"réglage ne rend le gypse de qualité agricole : {blocker} reste au-dessus de la limite même "
                                  f"au meilleur réglage. C’est un problème de roche, pas de réglage. Le savoir avant d’investir, "
                                  f"c’est la décision : mélanger une roche pauvre en radium, ajouter une étape radium, ou "
                                  f"garder le gypse en stockage."))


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
    st.session_state.ai = dict(camp=camp, log=["start"] * n0, rng=np.random.default_rng(1000 + seed),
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


# ------------------------------------------------------------------ real-plant mode
REAL_COLS = VARS + ["removal_pct", "yield_pct", "source"]
REAL_N_START = 6
ON_CLOUD = str(ROOT).startswith("/mount/src")            # Streamlit Community Cloud mounts the repo here
REAL_FILE = ROOT / "data" / "real_campaign" / "journal_essais.csv"


def _real_empty():
    return pd.DataFrame({c: pd.Series(dtype=float if c != "source" else object) for c in REAL_COLS})


def _real_save(df):
    if not ON_CLOUD:
        REAL_FILE.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(REAL_FILE, index=False)


def _real_state():
    if "real" not in st.session_state:
        df = _real_empty()
        if not ON_CLOUD and REAL_FILE.exists():
            try:
                df = pd.read_csv(REAL_FILE)[REAL_COLS]
            except Exception:
                df = _real_empty()
        st.session_state.real = dict(df=df, prop=None, prop_key=None, upload_id=None)
    return st.session_state.real


def _real_campaign(df, route):
    camp = Campaign(rock, BOOK, route, target, book=BOOK)
    camp.X = df[VARS].to_numpy(float).reshape(-1, DIM)
    camp.R = np.clip(df["removal_pct"].to_numpy(float) / 100, 1e-3, 0.999)
    camp.Y = df["yield_pct"].to_numpy(float)
    return camp


def _real_proposal(r, route):
    """Next test: a spread-out start design for the first tests, then the AI (same engine as the demo)."""
    df = r["df"]
    key = (len(df), float(df[VARS + ["removal_pct", "yield_pct"]].to_numpy(float).sum()) if len(df) else 0.0,
           route, target, ROCK_KEY, ECON_KEY)
    if r["prop_key"] == key and r["prop"] is not None:
        return r["prop"]
    n = len(df)
    if n < REAL_N_START:
        x = unscale(qmc.Sobol(DIM, scramble=True, seed=0).random(8))[n]
        prop = dict(x=x, kind="start")
    else:
        p = hybrid_proposal(_real_campaign(df, route), np.random.default_rng(n))
        prop = dict(x=p["x"][0], kind="ai", saving=p["expected_saving"], pf=p["p_feasible"],
                    cost=p["cost_mu"], cd=p["cd_mu"], n_cand=p["n_candidates"])
    r["prop"], r["prop_key"] = prop, key
    return prop


def _real_add(r, x, removal, yld, source):
    row = {**{k: float(v) for k, v in zip(VARS, x)}, "removal_pct": float(removal), "yield_pct": float(yld),
           "source": source}
    r["df"] = pd.concat([r["df"], pd.DataFrame([row])], ignore_index=True)
    r["prop"] = None
    _real_save(r["df"])


def real_mode():
    r = _real_state()
    guide(L("This mode is how the plant would use the AI: you run the tests, the AI chooses them and learns from them.",
            "Ce mode montre comment l’usine utiliserait l’IA : vous faites les essais, l’IA les choisit et apprend."), [
        (L("Next test to run", "Prochain essai à faire"),
         L("The 6 settings to use for the next plant test, and why they were chosen.",
           "Les 6 réglages à utiliser pour le prochain essai en usine, et pourquoi ils ont été choisis.")),
        (L("Result of the test", "Résultat de l’essai"),
         L("Type in what the lab measured: the % of Cd removed and the chemical yield. “Save and learn” stores the test; the "
           "AI retrains on all tests and proposes the next one.",
           "Tapez ce que le labo a mesuré : le % de Cd éliminé et le rendement chimique. « Enregistrer et apprendre » garde "
           "l’essai ; l’IA réapprend sur tous les essais et propose le suivant.")),
        (L("No lab today?", "Pas de labo ?"),
         L("For a demo, the simulated plant can give the result in place of the lab.",
           "Pour une démo, l’usine simulée peut donner le résultat à la place du labo.")),
        (L("Best setting and log", "Meilleur réglage et journal"),
         L("The cheapest saved test that meets the target, and every test saved so far.",
           "L’essai enregistré le moins cher qui atteint la cible, et tous les essais enregistrés.")),
        (L("Save and continue", "Sauvegarder et reprendre"),
         L("Download the log as a CSV file and load it later: the AI keeps learning from all past tests.",
           "Téléchargez le journal en CSV et rechargez-le plus tard : l’IA continue d’apprendre de tous les essais passés.")),
    ])
    route_r = st.segmented_control(L("Sludge route", "Voie des boues"), ["segregate", "mix"], default="segregate",
                                   key="route_real",
                                   format_func=lambda v: L("Kept separate", "Séparées") if v == "segregate"
                                   else L("Onto the stack", "Mélangées au gypse")) or "segregate"
    callout("info", L(
        "<b>Real plant mode: how OCP would use it.</b> Here the AI sees no simulated plant. You run the test it proposes in "
        "the plant or the lab, type in what the lab measured, and press <b>Save and learn</b>. The AI retrains on every "
        "saved test and proposes the next one. The first 6 tests are a spread-out starting plan; from the 7th, the AI "
        "chooses.",
        "<b>Mode usine réelle : comment OCP l’utiliserait.</b> Ici, l’IA ne voit aucune usine simulée. Vous faites l’essai "
        "qu’elle propose, à l’usine ou au labo, vous tapez ce que le labo a mesuré, puis <b>Enregistrer et apprendre</b>. "
        "L’IA réapprend sur tous les essais enregistrés et propose le suivant. Les 6 premiers essais sont un plan de départ "
        "bien réparti ; à partir du 7e, c’est l’IA qui choisit."))
    st.write("")
    df = r["df"]
    with st.spinner(L("The AI is learning from the saved tests…", "L’IA apprend des essais enregistrés…")):
        prop = _real_proposal(r, route_r)
    n = len(df)
    c1, c2 = st.columns([1, 1.15], gap="medium")
    with c1:
        cells = "".join(f'<div><div class="k">{LABELS[k]}</div><div class="x">{v:.2f}<small>{UNITS[k]}</small></div></div>'
                        for k, v in zip(VARS, prop["x"]))
        if prop["kind"] == "start":
            why = L(f"Starting plan, test {n + 1} of {REAL_N_START}: the first tests are spread over the whole range so the AI "
                    f"sees the plant from every side. From test {REAL_N_START + 1}, the AI chooses.",
                    f"Plan de départ, essai {n + 1} sur {REAL_N_START} : les premiers essais couvrent toute la plage pour que "
                    f"l’IA voie l’usine sous tous les angles. À partir de l’essai {REAL_N_START + 1}, c’est l’IA qui choisit.")
        else:
            why = L(f"Chosen by the AI among {prop['n_cand']:,} settings after learning from {n} tests. Predicted: acid Cd "
                    f"{prop['cd']:.1f} mg/kg, cost {prop['cost']:.1f} $/t, {100 * prop['pf']:.0f} % chance to meet the "
                    f"target, expected gain {prop['saving']:.1f} $/t.",
                    f"Choisi par l’IA parmi {prop['n_cand']:,} réglages, après avoir appris de {n} essais. Prévu : Cd de "
                    f"l’acide {prop['cd']:.1f} mg/kg, coût {prop['cost']:.1f} $/t, {100 * prop['pf']:.0f} % de chances "
                    f"d’atteindre la cible, gain attendu {prop['saving']:.1f} $/t.".replace(",", " "))
        st.markdown(f'<div class="ticket"><div class="th"><span>{L("NEXT TEST TO RUN", "PROCHAIN ESSAI À FAIRE")}</span>'
                    f'<span>{L("TEST", "ESSAI")} {n + 1}</span></div><div class="grid">{cells}</div></div>'
                    f'<p class="why">{why}</p>', unsafe_allow_html=True)
        st.button(L("No lab today? Measure it on the simulated plant", "Pas de labo ? Le mesurer sur l’usine simulée"),
                  icon=":material/science:", width="stretch", key=f"realsim_{n}",
                  on_click=lambda: _real_add(r, prop["x"], *[100 * v[0] if i == 0 else v[0] for i, v in enumerate(
                      measure(rock, prop["x"][None], PLANT, route_r, np.random.default_rng(500 + n)))], "simulated"),
                  help=L("For a demo without a lab: the hidden simulated plant gives the result, and it is saved as if the "
                         "lab had measured it.",
                         "Pour une démo sans labo : l’usine simulée cachée donne le résultat, enregistré comme si le labo "
                         "l’avait mesuré."))
    with c2:
        with st.form(f"real_form_{n}", border=True):
            head(L("Result of the test", "Résultat de l’essai"),
                 L("Settings are filled with the proposed test. Change them if the plant ran something slightly different.",
                   "Les réglages sont remplis avec l’essai proposé. Modifiez-les si l’usine a tourné un peu différemment."))
            cols = st.columns(3)
            xs = [cols[i % 3].number_input(f"{LABELS[k]} ({UNITS[k]})", float(BOUNDS[k][0]), float(BOUNDS[k][1]),
                                           float(np.clip(v, *BOUNDS[k])), format="%.2f", key=f"rx_{k}_{n}")
                  for i, (k, v) in enumerate(zip(VARS, prop["x"]))]
            m1, m2 = st.columns(2)
            rem = m1.number_input(L("Cd removed, measured (%)", "Cd éliminé, mesuré (%)"), 0.0, 99.9, None,
                                  format="%.1f", key=f"rrem_{n}", placeholder="ex. 64.9",
                                  help=L("(Cd before − Cd after) ÷ Cd before × 100, from the lab analysis of the acid.",
                                         "(Cd avant − Cd après) ÷ Cd avant × 100, d’après l’analyse de l’acide au labo."))
            yld = m2.number_input(L("Chemical yield, measured (%)", "Rendement chimique, mesuré (%)"), 50.0, 100.0, None,
                                  format="%.1f", key=f"ryld_{n}", placeholder="ex. 95.4",
                                  help=L("Share of the rock’s P2O5 recovered in the acid.",
                                         "Part du P2O5 de la roche récupérée dans l’acide."))
            sent = st.form_submit_button(L("Save and learn", "Enregistrer et apprendre"), type="primary",
                                         icon=":material/save:", width="stretch")
        if sent:
            if rem is None or yld is None:
                st.error(L("Enter both measured values first.", "Entrez d’abord les deux valeurs mesurées."))
            else:
                _real_add(r, xs, rem, yld, "lab")
                st.rerun()
    st.write("")
    df = r["df"]
    if len(df):
        camp = _real_campaign(df, route_r)
        cost_m, cd_m = camp.observed()
        rec = camp.recommend()
        k1, k2, k3 = st.columns(3)
        tile(k1, L("Tests saved", "Essais enregistrés"), f"{len(df)}", L("tests", "essais"),
             L(f"{int((df['source'] == 'lab').sum())} from the lab, {int((df['source'] == 'simulated').sum())} simulated",
               f"{int((df['source'] == 'lab').sum())} du labo, {int((df['source'] == 'simulated').sum())} simulés"))
        if rec is not None:
            i = int(np.flatnonzero(np.all(camp.X == rec, 1))[0])
            tile(k2, L("Best setting so far: acid Cd", "Meilleur réglage : Cd de l’acide"), f"{cd_m[i]:.1f}",
                 L("mg per kg P2O5", "mg par kg P2O5"), L(f"Test #{i + 1}. Target {target:.0f}.", f"Essai n° {i + 1}. Cible {target:.0f}."),
                 status="ok", chip=L("Target met", "Cible atteinte"))
            tile(k3, L("Its cost", "Son coût"), f"{cost_m[i]:.1f}", PER_T,
                 L("Computed from the measured results and your prices.", "Calculé à partir des mesures et de vos prix."))
        else:
            tile(k2, L("Best setting so far", "Meilleur réglage"), "–", "",
                 L("No saved test meets the target yet.", "Aucun essai enregistré n’atteint encore la cible."))
        st.write("")
        with st.expander(L(f"Test log · {len(df)} tests", f"Journal des essais · {len(df)} essais"), expanded=True):
            show = pd.DataFrame({"#": np.arange(1, len(df) + 1),
                                 L("Source", "Source"): df["source"].map({"lab": L("lab", "labo"),
                                                                          "simulated": L("simulated", "simulé")}),
                                 **{SHORT[k]: df[k].to_numpy(float) for k in VARS},
                                 L("Cd removed %", "Cd éliminé %"): df["removal_pct"].to_numpy(float),
                                 L("Yield %", "Rendement %"): df["yield_pct"].to_numpy(float),
                                 L("Acid Cd", "Cd de l’acide"): cd_m, L("Cost $/t", "Coût $/t"): cost_m,
                                 L("Meets target", "Cible atteinte"): cd_m <= target})
            st.dataframe(show.iloc[::-1], hide_index=True, width="stretch",
                         column_config={c: st.column_config.NumberColumn(format="%.1f")
                                        for c in show.columns if c not in ("#", L("Source", "Source"), L("Meets target", "Cible atteinte"))})
    st.write("")
    s1, s2, s3 = st.columns([1, 1.3, 0.8], vertical_alignment="bottom")
    s1.download_button(L("Download the test log (CSV)", "Télécharger le journal (CSV)"), r["df"].to_csv(index=False).encode(),
                       file_name="journal_essais.csv", mime="text/csv", icon=":material/download:", width="stretch",
                       disabled=not len(r["df"]))
    up = s2.file_uploader(L("Continue from a saved log", "Reprendre depuis un journal enregistré"), type="csv",
                          key="real_upload")
    if up is not None and r["upload_id"] != up.file_id:
        try:
            new = pd.read_csv(up)
            missing = [c for c in REAL_COLS if c not in new.columns]
            if missing:
                st.error(L(f"This file is missing columns: {', '.join(missing)}.",
                           f"Il manque des colonnes dans ce fichier : {', '.join(missing)}."))
            else:
                r["df"], r["prop"], r["upload_id"] = new[REAL_COLS].reset_index(drop=True), None, up.file_id
                _real_save(r["df"])
                st.rerun()
        except Exception:
            st.error(L("Could not read this CSV file.", "Impossible de lire ce fichier CSV."))
    if s3.button(L("Clear all tests", "Effacer tous les essais"), icon=":material/delete:", width="stretch",
                 disabled=not len(r["df"])):
        r["df"], r["prop"] = _real_empty(), None
        _real_save(r["df"])
        st.rerun()
    st.caption(L("Saved automatically on this computer (data/real_campaign/journal_essais.csv). The AI retrains on all of "
                 "them every time, so it keeps learning as tests are added." if not ON_CLOUD else
                 "Online, your tests are kept during your visit. Download the log to keep them, and load it next time: "
                 "the AI retrains on all of them, so it keeps learning as tests are added.",
                 "Enregistré automatiquement sur cet ordinateur (data/real_campaign/journal_essais.csv). L’IA réapprend sur "
                 "tous les essais à chaque fois : elle continue d’apprendre à mesure qu’on en ajoute." if not ON_CLOUD else
                 "En ligne, vos essais sont gardés pendant votre visite. Téléchargez le journal pour les garder, et rechargez-le "
                 "la prochaine fois : l’IA réapprend sur tous les essais, elle continue donc d’apprendre."))



with tab_ai:
    ai_mode = st.segmented_control(L("Mode", "Mode"), ["demo", "real"], default="demo", key="ai_mode",
                                   format_func=lambda m: L("Demo: simulated plant", "Démo : usine simulée") if m == "demo"
                                   else L("Real plant: enter lab results", "Usine réelle : saisir les résultats du labo"),
                                   help=L("Demo: the AI runs tests on a hidden simulated plant. Real plant: you run the "
                                          "proposed test, type in the lab result, and the AI learns and proposes the next one.",
                                          "Démo : l’IA fait ses essais sur une usine simulée cachée. Usine réelle : vous faites "
                                          "l’essai proposé, vous tapez le résultat du labo, et l’IA apprend et propose le suivant.")) or "demo"
if ai_mode == "real":
    seed = int(st.session_state.get("ai_seed", 7))     # the Value tab compares with the last demo campaign
    with tab_ai:
        real_mode()
else:
  with tab_ai:
      guide(L("Here the AI runs a series of plant tests on a hidden simulated plant, choosing each test itself.",
              "Ici, l’IA mène une série d’essais sur une usine simulée cachée, en choisissant elle-même chaque essai."), [
          (L("Settings bar", "Barre de réglages"),
           L("Where the sludge goes, whether the AI may reuse tests from the old rock, and the buttons: “New campaign” "
             "restarts, “AI: next experiment” runs one test, “AI: run 5 more” runs five.",
             "Où vont les boues, si l’IA peut réutiliser les essais de l’ancienne roche, et les boutons : « Nouvelle "
             "campagne » recommence, « IA : essai suivant » fait un essai, « IA : 5 essais de plus » en fait cinq.")),
          (L("The four numbers", "Les quatre chiffres"),
           L("The Cd and cost of the best setting found so far, how many tests were used, and what the textbook formula "
             "alone would have chosen, for comparison.",
             "Le Cd et le coût du meilleur réglage trouvé jusqu’ici, le nombre d’essais utilisés, et ce qu’aurait choisi la "
             "formule seule, pour comparer.")),
          (L("Progress", "Progression"),
           L("The cost of the best setting after each test. The line should fall quickly, then flatten near the best.",
             "Le coût du meilleur réglage après chaque essai. La courbe doit baisser vite, puis se stabiliser près du "
             "meilleur.")),
          (L("What the AI has learned", "Ce que l’IA a appris"),
           L("The AI’s prediction with its error bar, next to the true answer of the hidden plant. The bar narrows where the "
             "AI has tested.",
             "La prédiction de l’IA avec sa barre d’erreur, à côté de la vraie réponse de l’usine cachée. La barre se "
             "resserre là où l’IA a fait des essais.")),
          (L("Experiment log", "Journal des essais"),
           L("Every test: its settings and what the lab measured. “Start design” rows are the first tests, “AI” rows were chosen "
             "by the AI.",
             "Chaque essai : ses réglages et ce que le labo a mesuré. Les lignes « Plan de départ » sont les premiers essais, les "
             "lignes « IA » ont été choisies par l’IA.")),
      ])
      with st.container(key="bar_ai"):
          new_rock = preset_k != "khouribga"
          a1, a0, a2, a3, a4, a5 = st.columns([1.3, 1.3, 0.5, 0.95, 0.95, 0.95], vertical_alignment="bottom")
          route_ai = a1.segmented_control(L("Sludge route", "Voie des boues"), ["segregate", "mix"], default="segregate",
                                          key="route_ai",
                                          format_func=lambda r: L("Kept separate", "Séparées") if r == "segregate"
                                          else L("Onto the stack", "Mélangées au gypse")) or "segregate"
          reuse = a0.segmented_control(L("Memory of the old rock", "Mémoire de l’ancienne roche"), ["cold", "reuse"],
                                       default="cold", key=f"mem_{new_rock}", disabled=not new_rock,
                                       format_func=lambda m: L("From zero", "De zéro") if m == "cold"
                                       else L("Reuse old rock", "Réutiliser l’ancienne"),
                                       help=L("For a new rock, the AI can also learn from 20 tests already run on Khouribga rock, "
                                              "and start with 2 tests instead of 6. In our runs this helps most in the first 10 "
                                              "tests (new ore, target 30: 4.3 $/t from the best after 10 tests instead of 7.9), "
                                              "not always later. Pick a new rock to use it.",
                                              "Pour une nouvelle roche, l’IA peut aussi apprendre de 20 essais déjà faits sur la "
                                              "roche de Khouribga, et démarrer avec 2 essais au lieu de 6. Dans nos essais, cela "
                                              "aide surtout pendant les 10 premiers tests (nouveau minerai, cible 30 : à 4,3 $/t "
                                              "du meilleur après 10 tests au lieu de 7,9), pas toujours ensuite. Choisissez un "
                                              "nouveau minerai pour l’utiliser."))
          reuse = new_rock and reuse == "reuse"
          seed = int(a2.number_input(L("Seed", "Graine"), 0, 999, 7, key="ai_seed",
                                     help=L("The number that fixes the random choices (start tests, test noise). Same seed, "
                                            "same campaign: anyone can replay it.",
                                            "Le nombre qui fixe les tirages au hasard (essais de départ, bruit de mesure). Même "
                                            "graine, même campagne : tout le monde peut la rejouer.")))
          start = a3.button(L("New campaign", "Nouvelle campagne"), type="primary", icon=":material/restart_alt:", width="stretch")
          has = start or ("ai" in st.session_state
                          and st.session_state.ai["key"] == (ROCK_KEY, ECON_KEY, target, route_ai, seed, reuse))
          step1 = a4.button(L("AI: next experiment", "IA : essai suivant"), icon=":material/skip_next:", disabled=not has,
                            width="stretch")
          step5 = a5.button(L("AI: run 5 more", "IA : 5 essais de plus"), icon=":material/fast_forward:", disabled=not has,
                            width="stretch")
      if start:
          with st.spinner(L("Running the starting experiments", "Essais de départ en cours")
                          + (L(" and loading the Khouribga tests…", " et chargement des essais de Khouribga…") if reuse else "…")):
              new_campaign(route_ai, seed, reuse)
              ai_step(0)
      if step1:
          with st.spinner(L("Learning from the results and choosing the next test…",
                            "L’IA apprend des résultats et choisit le prochain essai…")):
              ai_step(1)
      if step5:
          with st.spinner(L("Learning and choosing, 5 times…", "Apprentissage et choix, 5 fois…")):
              ai_step(5)
      st.write("")
      xf = formula_setting(ROCK_KEY, ECON_KEY, route_ai, target)
      tb = true_outcome(rock, xf, PLANT, route_ai)
      tb_cd, tb_cost = float(tb["cd_acid"][0]), float(tb["cost_usd"][0])
      if tb_cd > target:
          callout("bad", L(f"<b>Why an AI: the real plant does not follow the textbook.</b> Set by hand with the formula for "
                           f"{target:.0f} mg/kg, the real plant gives <b>{tb_cd:.1f} mg/kg</b>, over the target, for {tb_cost:.1f} $/t. "
                           f"The AI runs a few real tests, learns how this plant really behaves, and finds the cheapest setting "
                           f"that truly meets the target.",
                           f"<b>Pourquoi une IA : l’usine réelle ne suit pas la théorie.</b> Réglée à la main avec la formule pour "
                           f"{target:.0f} mg/kg, l’usine réelle donne <b>{tb_cd:.1f} mg/kg</b>, au-dessus de la cible, pour "
                           f"{tb_cost:.1f} $/t. L’IA fait quelques vrais essais, apprend comment cette usine se comporte "
                           f"vraiment, et trouve le réglage le moins cher qui atteint réellement la cible."))
      else:
          callout("info", L(f"<b>Why an AI:</b> set by hand with the formula, the real plant gives {tb_cd:.1f} mg/kg for "
                            f"{tb_cost:.1f} $/t. The AI learns the real plant from a few tests and looks for a cheaper setting "
                            f"that still meets the target.",
                            f"<b>Pourquoi une IA :</b> réglée à la main avec la formule, l’usine réelle donne {tb_cd:.1f} mg/kg "
                            f"pour {tb_cost:.1f} $/t. L’IA apprend l’usine réelle avec quelques essais et cherche un réglage "
                            f"moins cher qui atteint toujours la cible."))
      st.write("")
      if not has:
          st.markdown(L("""<div class="empty"><h3>Let the AI run the plant experiments</h3>
  <p>Behind this tab is a hidden “real plant”: different constants, chemistry the AI’s formula doesn’t contain (reaction speed,
  a phase change, a removal ceiling) and 3 % measurement noise. The AI only sees the results of the experiments it chooses.</p>
  <div class="steps"><div><b><em>01</em>Start</b>Press New campaign. Six spread-out starting experiments are run.</div>
  <div><b><em>02</em>Let it choose</b>The AI learns from every result, picks the next test itself, and says why.</div>
  <div><b><em>03</em>Check it</b>Compare with the hidden true best, and with classic RSM after 30 runs.</div></div></div>""",
                        """<div class="empty"><h3>Laissez l’IA conduire les essais en usine</h3>
  <p>Derrière cet onglet se cache une « usine réelle » : d’autres constantes, une chimie que la formule de l’IA ne contient pas
  (vitesse de réaction, changement de phase, plafond d’élimination) et 3 % de bruit de mesure. L’IA ne voit que les résultats
  des essais qu’elle choisit.</p>
  <div class="steps"><div><b><em>01</em>Démarrer</b>Cliquez sur Nouvelle campagne. Six essais de départ bien répartis sont faits.</div>
  <div><b><em>02</em>La laisser choisir</b>L’IA apprend de chaque résultat, choisit elle-même l’essai suivant et explique pourquoi.</div>
  <div><b><em>03</em>Vérifier</b>Comparez avec le vrai optimum caché, et avec la méthode classique RSM après 30 essais.</div></div></div>"""),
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
          n_ai, n_start = s["log"].count("AI"), len(s["log"]) - s["log"].count("AI")
          strip = st.container(key="strip_ai")
          k1, k2, k3, k4 = strip.columns(4, gap=None)
          if ok:
              tile(k1, L("Acid Cd at the AI’s best setting", "Cd de l’acide au meilleur réglage de l’IA"), f"{cd_m[rec_i]:.1f}",
                   L("mg per kg P2O5", "mg par kg P2O5"),
                   L(f"Measured in test #{rec_i + 1}. Target {target:.0f}.", f"Mesuré à l’essai n° {rec_i + 1}. Cible {target:.0f}."),
                   "ok", L("Meets target", "Cible atteinte"),
                   meter=(cd_m[rec_i], target, CD_IN, L(f"target {target:.0f}", f"cible {target:.0f}")))
              tile(k2, L("Cost of that setting", "Coût de ce réglage"), f"{tv:.1f}", PER_T,
                   L(f"True best {opt_cost:.1f} (hidden from the AI)", f"Vrai optimum {opt_cost:.1f} (caché à l’IA)"),
                   "ok" if gap <= 5 else "info",
                   L("Within 5 $ of the best", "À moins de 5 $ du meilleur") if gap <= 5
                   else L(f"{gap:.1f} $ above the best", f"{gap:.1f} $ au-dessus du meilleur"))
          else:
              tile(k1, L("Acid Cd at the AI’s best setting", "Cd de l’acide au meilleur réglage de l’IA"), "—",
                   L("mg per kg P2O5", "mg par kg P2O5"), L("No test meets the target yet", "Aucun essai n’atteint encore la cible"),
                   "bad", L("Not yet", "Pas encore"))
              tile(k2, L("Cost of that setting", "Coût de ce réglage"), "—", PER_T,
                   L(f"True best {opt_cost:.1f} (hidden from the AI)", f"Vrai optimum {opt_cost:.1f} (caché à l’IA)"))
          tile(k3, L("Plant tests used", "Essais en usine utilisés"), f"{len(camp.X)}", L("tests", "essais"),
               L(f"{n_ai} chosen by the AI, {n_start} to start", f"{n_ai} choisis par l’IA, {n_start} au départ")
               + (L(f" · plus {s.get('prior_n', 0)} reused from Khouribga", f" · plus {s.get('prior_n', 0)} repris de Khouribga")
                  if s.get("prior_n") else ""),
               meter=(len(camp.X), 30, 40, L("classic plan: 30", "plan classique : 30")))
          tile(k4, L("Same target, set by the formula", "Même cible, réglée par la formule"), f"{tb_cd:.1f}",
               L("mg per kg P2O5, on the real plant", "mg par kg P2O5, sur l’usine réelle"),
               L(f"Cost {tb_cost:.1f} $/t", f"Coût {tb_cost:.1f} $/t"), "bad" if tb_cd > target else "ok",
               L(f"{tb_cd - target:+.1f} over target", f"{tb_cd - target:+.1f} au-dessus de la cible") if tb_cd > target
               else L("Meets target", "Cible atteinte"))
          st.write("")
          g1, g2 = st.columns([1.3, 1], gap="medium")
          with g1, st.container(key="card_progress"):
              head(L("Progress", "Progression"),
                   L("True cost of the AI’s current best setting after each experiment.",
                     "Coût réel du meilleur réglage actuel de l’IA après chaque essai."))
              cmp_rsm = st.toggle(L("Compare with classic RSM (30 planned runs)", "Comparer avec la RSM classique (30 essais planifiés)"),
                                  value=False, key="cmp_rsm")
              cv = pd.DataFrame(s["curve"], columns=["n", "cost"])
              fig = go.Figure()
              fig.add_hline(y=opt_cost, line=dict(color=INK, width=1, dash="dot"))
              fig.add_annotation(x=1, xref="paper", y=opt_cost, text=L("true best (hidden)", "vrai optimum (caché)"),
                                 showarrow=False, xanchor="right", yanchor="top", font=dict(size=11.5, color=INK2))
              fig.add_scatter(x=cv.n, y=cv.cost, mode="lines+markers", name=L("AI: best setting so far", "IA : meilleur réglage à ce stade"),
                              line=dict(color=ACC, width=2.5, shape="hv"), marker=dict(size=8, line=dict(color=SURF, width=2)),
                              hovertemplate=L("after %{x} tests: %{y:.1f} $/t", "après %{x} essais : %{y:.1f} $/t") + "<extra></extra>")
              if cmp_rsm:
                  with st.spinner(L("Running a 30-experiment RSM campaign…", "Campagne RSM de 30 essais en cours…")):
                      r = cached_rsm(ROCK_KEY, ECON_KEY, route_ai, target, seed)
                  if r is not None:
                      fig.add_scatter(x=[30], y=[r], mode="markers+text", name=L("Classic RSM after 30 runs", "RSM classique après 30 essais"),
                                      marker=dict(size=13, color=GRAY, symbol="diamond", line=dict(color=SURF, width=2)),
                                      text=[f"RSM {r:.0f}"], textposition="top center", textfont=dict(color=INK))
                  else:
                      st.caption(L("RSM found no setting that meets the target in 30 runs.",
                                   "La RSM n’a trouvé aucun réglage qui atteint la cible en 30 essais."))
              fig.update_xaxes(title=L("plant experiments", "essais en usine"), range=[0, max(31.5, len(camp.X) + 2)])
              fig.update_yaxes(title=PER_T)
              show(style(fig, 330))
          with g2:
              if ok:
                  cells = "".join(f'<div><div class="k">{LABELS[k]}</div><div class="x">{v:.2f}<small>{UNITS[k]}</small></div></div>'
                                  for k, v in zip(VARS, rec))
                  st.markdown(
                      f'<div class="ticket"><div class="th"><span>{L("RECOMMENDED SETPOINTS", "CONSIGNES RECOMMANDÉES")}</span>'
                      f'<span>{L(f"AFTER {len(camp.X)} TESTS", f"APRÈS {len(camp.X)} ESSAIS")}</span></div>'
                      f'<div class="grid">{cells}</div>'
                      f'<div class="tf"><div><span>{L("Acid Cd, measured", "Cd de l’acide, mesuré")}</span><b>{cd_m[rec_i]:.1f}</b></div>'
                      f'<div><span>{L("Gypsum Cd", "Cd du gypse")}</span><b>{o_rec["cd_pg"][0]:.2f}</b></div>'
                      f'<div><span>{L("Cost", "Coût")}</span><b>{tv:.1f} $/t</b></div></div></div>'
                      f'<p class="why">'
                      + L(f'<b>What to do with it:</b> this is the cheapest tested setting whose measured acid Cd meets '
                          f'the target. It is the new operating point for the plant. Set by the formula instead, the plant would give '
                          f'{tb_cd:.1f} mg/kg for {tb_cost:.1f} $/t.',
                          f'<b>Quoi en faire :</b> c’est le réglage testé le moins cher dont le Cd mesuré dans l’acide atteint '
                          f'la cible. C’est le nouveau point de fonctionnement de l’usine. Réglée par la formule, l’usine '
                          f'donnerait {tb_cd:.1f} mg/kg pour {tb_cost:.1f} $/t.')
                      + gypsum_note(float(o_rec["cd_pg"][0]), float(o_rec["ra_pg"][0])) + '</p>', unsafe_allow_html=True)
                  sheet_df = pd.DataFrame({
                      L("setting", "réglage"): [LABELS[k] for k in VARS] + [L("Sludge route", "Voie des boues"),
                                                                         L("Acid Cd measured", "Cd de l’acide mesuré"),
                                                                         L("Gypsum Cd", "Cd du gypse"), L("Cost", "Coût")],
                      L("value", "valeur"): [round(float(v), 3) for v in rec] + [ROUTE[route_ai][0], round(float(cd_m[rec_i]), 2),
                                                                               round(float(o_rec["cd_pg"][0]), 3), round(tv, 2)],
                      L("unit", "unité"): [UNITS[k] for k in VARS] + ["", "mg/kg P2O5", "mg/kg", PER_T]})
                  st.download_button(L("Download the setpoint sheet (CSV)", "Télécharger la fiche de consignes (CSV)"),
                                     sheet_df.to_csv(index=False).encode(),
                                     file_name=L(f"setpoints_{target:.0f}mgkg.csv", f"consignes_{target:.0f}mgkg.csv"),
                                     mime="text/csv", icon=":material/download:", width="stretch")
                  st.button(L("Open this setting in the Plant twin", "Ouvrir ce réglage dans le jumeau"), icon=":material/input:",
                            width="stretch", on_click=set_twin, args=(rec, route_ai, "real"),
                            help=L("Loads the AI's setpoints into the Plant twin tab, to see where the Cd goes and the gypsum verdict.",
                                   "Charge les consignes de l’IA dans l’onglet Jumeau de l’usine, pour voir où va le Cd et le "
                                   "verdict sur le gypse."))
              else:
                  st.markdown(L('<div class="empty"><h3>No setting meets the target yet</h3><p>Press <b>AI: run 5 more</b>. '
                                'The AI keeps testing until one meets the target, then keeps cutting the cost.</p></div>',
                                '<div class="empty"><h3>Aucun réglage n’atteint encore la cible</h3><p>Cliquez sur '
                                '<b>IA : 5 essais de plus</b>. L’IA continue jusqu’à ce qu’un réglage atteigne la cible, puis '
                                'continue de baisser le coût.</p></div>'), unsafe_allow_html=True)
          st.write("")
          n1, n2 = st.columns([1, 1.3], gap="medium")
          with n1:
              if nxt:
                  run_no = len(camp.X) + 1
                  n_cand = f"{nxt['n_candidates']:,}" if LANG == "en" else f"{nxt['n_candidates']:,}".replace(",", " ")
                  cells = "".join(f'<div><div class="k">{LABELS[k]}</div><div class="x">{v:.2f}<small>{UNITS[k]}</small></div></div>'
                                  for k, v in zip(VARS, nxt["x"][0]))
                  st.markdown(
                      f'<div class="ticket"><div class="th"><span>{L("NEXT RUN", "ESSAI SUIVANT")} · #{run_no:02d}</span>'
                      f'<span>{L("PROPOSED BY THE AI", "PROPOSÉ PAR L’IA")}</span></div>'
                      f'<div class="grid">{cells}</div>'
                      f'<div class="tf"><div><span>{L("Expected saving", "Gain attendu")}</span><b>{nxt["expected_saving"]:.1f} $/t</b></div>'
                      f'<div><span>{L("Chance it meets the target", "Chance d’atteindre la cible")}</span><b>{100 * nxt["p_feasible"]:.0f} %</b></div>'
                      f'<div><span>{L("Predicted acid Cd", "Cd de l’acide prédit")}</span><b>{nxt["cd_mu"]:.1f}</b></div></div></div>'
                      f'<p class="why">'
                      + L(f'<b>Why this one?</b> The AI scored {n_cand} possible settings. For each, it '
                          f'imagined 64 versions of the plant that fit the {len(camp.X)} results so far and ran each through the mass '
                          f'balance. This one has the best expected saving below the current best ({nxt["incumbent"]:.1f} $/t). '
                          f'Predicted cost: {nxt["cost_mu"]:.1f} $/t.',
                          f'<b>Pourquoi celui-ci ?</b> L’IA a noté {n_cand} réglages possibles. Pour chacun, elle a '
                          f'imaginé 64 versions de l’usine compatibles avec les {len(camp.X)} résultats obtenus et les a passées '
                          f'dans le bilan matière. Celui-ci a le meilleur gain attendu sous le meilleur coût actuel '
                          f'({nxt["incumbent"]:.1f} $/t). Coût prédit : {nxt["cost_mu"]:.1f} $/t.')
                      + '</p>', unsafe_allow_html=True)
          with n2, st.container(key="card_slice"):
              ref = rec if rec is not None else camp.X[np.argmin(cost_m)]
              h1, h2 = st.columns([2.2, 1], vertical_alignment="center")
              with h1:
                  head(L("What the AI has learned", "Ce que l’IA a appris"),
                       L(f"Cd removed vs crystals grown, at {ref[0]:.0f} °C, {ref[2]:.1f} % sulfate, {ref[3]:.1f} % P2O5. "
                         f"Black dots: tests near this slice.",
                         f"Cd éliminé selon les cristaux formés, à {ref[0]:.0f} °C, {ref[2]:.1f} % de sulfate, {ref[3]:.1f} % "
                         f"de P2O5. Points noirs : essais proches de cette coupe."))
              show_truth = h2.toggle(L("Reveal the real plant", "Révéler l’usine réelle"), value=False, key="truth")
              if nxt:
                  mR = nxt["models"][0]
                  sgrid = np.linspace(BOUNDS["solids_dec"][0], BOUNDS["solids_dec"][1], 120)
                  Q = np.c_[np.full(120, ref[0]), sgrid, np.full(120, ref[2]), np.full(120, ref[3])]
                  lo, hi = logit_interval(mR, Q)
                  fig = go.Figure()
                  fig.add_scatter(x=np.r_[sgrid, sgrid[::-1]], y=100 * np.r_[hi, lo[::-1]], fill="toself",
                                  fillcolor="rgba(217,72,15,.12)", line=dict(width=0),
                                  name=L("AI 90 % error band", "Bande d’erreur 90 % de l’IA"), hoverinfo="skip")
                  fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], DEFAULT), mode="lines",
                                  line=dict(color=GRAY, dash="dash", width=1.5), name=L("Textbook formula", "Formule théorique"),
                                  hovertemplate=L("textbook: %{y:.0f} %", "formule : %{y:.0f} %") + "<extra></extra>")
                  fig.add_scatter(x=sgrid, y=100 * mR.predict(Q), mode="lines", line=dict(color=ACC, width=2.5),
                                  name=L("AI prediction", "Prédiction de l’IA"),
                                  hovertemplate=L("AI: %{y:.0f} %", "IA : %{y:.0f} %") + "<extra></extra>")
                  if show_truth:
                      fig.add_scatter(x=sgrid, y=100 * cd_removal(Q[:, 0], sgrid, Q[:, 2], Q[:, 3], PLANT), mode="lines",
                                      line=dict(color=INK, dash="dot", width=2), name=L("Hidden real plant", "Usine réelle cachée"),
                                      hovertemplate=L("real plant: %{y:.0f} %", "usine réelle : %{y:.0f} %") + "<extra></extra>")
                  span = R_BOUNDS[[0, 2, 3], 1] - R_BOUNDS[[0, 2, 3], 0]
                  near = np.all(np.abs((camp.X[:, [0, 2, 3]] - ref[[0, 2, 3]]) / span) < 0.25, 1)
                  fig.add_scatter(x=camp.X[:, 1], y=100 * camp.R, mode="markers", name=L("Experiments", "Essais"),
                                  marker=dict(size=9, color=[INK if n else "#C9C4B8" for n in near], line=dict(color=SURF, width=2)),
                                  hovertemplate=L("test: %{x:.2f} % crystals → %{y:.0f} % removed",
                                                  "essai : %{x:.2f} % de cristaux → %{y:.0f} % éliminé") + "<extra></extra>")
                  need = 100 * (1 - target / max(CD_IN, 1e-9))
                  fig.add_hline(y=need, line=dict(color=INK, width=1))
                  fig.add_annotation(x=1, xref="paper", y=need,
                                     text=L(f"removal needed for {target:.0f} mg/kg", f"élimination nécessaire pour {target:.0f} mg/kg"),
                                     showarrow=False, xanchor="right", yanchor="bottom", font=dict(size=11.5, color=INK))
                  fig.update_xaxes(title=L("crystals grown (wt %)", "cristaux formés (% massique)"))
                  fig.update_yaxes(title=L("Cd removed (%)", "Cd éliminé (%)"), range=[0, 100])
                  show(style(fig, 380))
          st.write("")
          with st.expander(L(f"Experiment log · {len(camp.X)} runs, as the lab measured them",
                             f"Journal des essais · {len(camp.X)} essais, tels que mesurés par le labo")):
              who = {"AI": L("AI", "IA"), "start": L("Start design", "Plan de départ")}
              c_rem, c_y, c_cd, c_cost, c_ok = (L("Cd removed %", "Cd éliminé %"), L("Yield %", "Rendement %"),
                                                L("Acid Cd", "Cd de l’acide"), L("Cost $/t", "Coût $/t"),
                                                L("Meets target", "Cible atteinte"))
              log = pd.DataFrame({"#": np.arange(1, len(camp.X) + 1), L("Chosen by", "Choisi par"): [who.get(w, w) for w in s["log"]],
                                  **{SHORT[k]: camp.X[:, i] for i, k in enumerate(VARS)},
                                  c_rem: 100 * camp.R, c_y: camp.Y, c_cd: cd_m, c_cost: cost_m, c_ok: feas})
              st.dataframe(log.iloc[::-1], hide_index=True, width="stretch",
                           column_config={**{c: st.column_config.NumberColumn(format="%.2f") for c in SHORT.values()},
                                          c_rem: st.column_config.NumberColumn(format="%.1f"),
                                          c_y: st.column_config.NumberColumn(format="%.1f"),
                                          c_cd: st.column_config.NumberColumn(format="%.1f"),
                                          c_cost: st.column_config.NumberColumn(format="%.1f"),
                                          c_ok: st.column_config.CheckboxColumn()})


# ================================================================== 3 · targets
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
    guide(L("What it costs to make the acid cleaner, for the rock chosen at the top.",
            "Ce que coûte un acide plus propre, pour la roche choisie en haut."), [
        (L("The three numbers", "Les trois chiffres"),
         L("Cost at the EU limit (60), cost at your target, and how much is saved by dumping the Cd into the gypsum, with "
           "what that does to the gypsum.",
           "Le coût à la limite UE (60), le coût à votre cible, et ce qu’on économise en envoyant le Cd dans le gypse, avec "
           "ce que cela fait au gypse.")),
        (L("Each Cd level", "Chaque niveau de Cd"),
         L("For 60, 40 and 20 mg: the cheapest setting, its extra cost compared with 60, and the Cd left in the gypsum.",
           "Pour 60, 40 et 20 mg : le réglage le moins cher, son surcoût par rapport à 60, et le Cd restant dans le gypse.")),
        (L("The chart", "Le graphique"),
         L("Each dot is one possible setting. The two lines are the cheapest settings, with the sludge mixed or kept "
           "separate. Read from right to left: cleaner acid costs more.",
           "Chaque point est un réglage possible. Les deux courbes sont les réglages les moins chers, boues mélangées ou "
           "séparées. Lire de droite à gauche : un acide plus propre coûte plus cher.")),
    ])
    df = cloud(ROCK_KEY, ECON_KEY)
    pm, ps = pareto(df[df.route == "mix"]), pareto(df[df.route == "segregate"])
    at_lim = lambda p_, lim: p_[p_.cd_acid <= lim].sort_values("cost").iloc[0] if (p_.cd_acid <= lim).any() else None
    m_, s_, at60 = at_lim(pm, target), at_lim(ps, target), at_lim(ps, 60)
    if m_ is not None and s_ is not None and at60 is not None:
        strip = st.container(key="strip_map")
        c1, c2, c3 = strip.columns(3, gap=None)
        tile(c1, L("Cost at 60 mg/kg (EU limit today)", "Coût à 60 mg/kg (limite UE aujourd’hui)"), f"{at60.cost:.1f}", PER_T,
             L("Sludge kept separate", "Boues séparées"))
        tile(c2, L(f"Cost at your target, {target:.0f} mg/kg", f"Coût à votre cible, {target:.0f} mg/kg"), f"{s_.cost:.1f}", PER_T,
             L(f"Sludge kept separate. Gypsum Cd {s_.cd_pg:.2f} mg/kg", f"Boues séparées. Cd du gypse {s_.cd_pg:.2f} mg/kg"),
             "info", L(f"{s_.cost - at60.cost:+.1f} $ vs today’s limit", f"{s_.cost - at60.cost:+.1f} $ par rapport à la limite actuelle"))
        tile(c3, L("Saved by dumping the Cd on the stack", "Économisé en envoyant le Cd au gypse"), f"{s_.cost - m_.cost:.1f}", PER_T,
             L(f"But the gypsum then holds {m_.cd_pg:.2f} mg Cd/kg", f"Mais le gypse contient alors {m_.cd_pg:.2f} mg Cd/kg"),
             "bad" if m_.cd_pg > EU_SOIL_IMPROVER_CD else "ok",
             L("Gypsum over the EU limit", "Gypse au-dessus de la limite UE") if m_.cd_pg > EU_SOIL_IMPROVER_CD
             else L("Gypsum under the EU limit", "Gypse sous la limite UE"))
        st.write("")
    with st.container(key="card_deadlines"):
        head(L("Each Cd level: what it costs", "Chaque niveau de Cd : ce qu’il coûte"),
             L("Cheapest setting at each level of Cd in the acid, sludge kept separate, textbook model.",
               "Réglage le moins cher pour chaque niveau de Cd dans l’acide, boues séparées, modèle théorique."))
        rows = ""
        for lim, lab in ((60.0, L("EU limit today", "limite UE actuelle")), (40.0, L("intermediate level", "niveau intermédiaire")),
                         (20.0, L("low-cadmium grade", "qualité bas cadmium"))):
            p_ = at_lim(ps, lim)
            if p_ is None:
                cost_txt = L("no setting reaches it with this rock", "aucun réglage ne l’atteint avec cette roche")
                chip = f'<span class="chip bad">✕ {L("Out of reach", "Hors de portée")}</span>'
            else:
                extra = p_.cost - at60.cost if at60 is not None else 0.0
                cost_txt = L(f"{p_.cost:.1f} $ per t P2O5 ({extra:+.1f} $ vs 60) · gypsum Cd {p_.cd_pg:.2f} mg/kg",
                             f"{p_.cost:.1f} $ par t P2O5 ({extra:+.1f} $ par rapport à 60) · Cd du gypse {p_.cd_pg:.2f} mg/kg")
                chip = (f'<span class="chip ok">✓ {L("Reachable", "Atteignable")}</span>' if p_.cd_pg <= EU_SOIL_IMPROVER_CD
                        else f'<span class="chip info">→ {L("Reachable", "Atteignable")}</span>')
            rows += (f'<div class="dest"><div class="d"><b class="mono">{lim:.0f}</b> mg/kg P2O5 · {lab}</div>{chip}'
                     f'<div class="r">{cost_txt}</div></div>')
        rows += (f'<div class="dest"><div class="d">{L("OCP Nutricrops, fertilisers for Europe", "OCP Nutricrops, engrais pour l’Europe")}'
                 f'</div><span class="chip info">→ {L("since 2025", "depuis 2025")}</span><div class="r">'
                 + L("Already under 20 mg/kg P2O5 (EU “low cadmium” label, June 2025). The question is no longer whether, "
                     "but at what cost per tonne, and what happens to the cadmium removed.",
                     "Déjà sous 20 mg/kg P2O5 (label UE « faible teneur en cadmium », juin 2025). La question n’est plus "
                     "« est-ce possible », mais « à quel coût par tonne », et « où va le cadmium retiré ».")
                 + '</div></div>')
        st.markdown(rows, unsafe_allow_html=True)
    st.write("")
    if s_ is not None and at60 is not None:
        callout("info", L(f"<b>What this tab answers:</b> what does a cleaner acid cost? Going from today’s "
                          f"EU limit (60) to {target:.0f} mg/kg costs <b>{s_.cost - at60.cost:+.1f} $ per t P2O5</b> with "
                          f"clean gypsum. Use it to choose the target and the sludge route before running any plant test.",
                          f"<b>Ce que dit cet onglet :</b> combien coûte un acide plus propre ? Passer de la "
                          f"limite UE actuelle (60) à {target:.0f} mg/kg coûte <b>{s_.cost - at60.cost:+.1f} $ par t P2O5</b> "
                          f"avec un gypse propre. Servez-vous-en pour choisir la cible et la voie des boues avant tout essai "
                          f"en usine."))
        st.write("")
    with st.container(key="card_map"):
        head(L("What each acid target costs", "Ce que coûte chaque cible de l’acide"),
             L("Each line is the cheapest setting for every level of Cd in the acid (textbook model, 12,000 settings). Read "
               "right to left: cleaner acid costs more. The gap between the lines is the price of keeping cadmium out of the "
               "gypsum. Dotted line: the EU limit today.",
               "Chaque courbe donne le réglage le moins cher pour chaque niveau de Cd dans l’acide (modèle théorique, 12 000 "
               "réglages). Lire de droite à gauche : un acide plus propre coûte plus cher. L’écart entre les courbes est le prix "
               "pour garder le cadmium hors du gypse. Pointillés : la limite UE actuelle."))
        fig = go.Figure()
        for route in ("mix", "segregate"):
            name, color = ROUTE[route]
            d = df[df.route == route]
            fig.add_scattergl(x=d.cd_acid, y=d.cost, mode="markers", marker=dict(size=3, color=color, opacity=.07),
                              name=name, hoverinfo="skip", showlegend=False)
        for route, p_ in (("mix", pm), ("segregate", ps)):
            name, color = ROUTE[route]
            fig.add_scatter(x=p_.cd_acid, y=p_.cost, mode="lines", line=dict(color=color, width=2.5), name=name,
                            customdata=p_.cd_pg,
                            hovertemplate=L("acid Cd %{x:.1f} mg/kg P2O5<br>cost %{y:.1f} $/t<br>gypsum Cd %{customdata:.2f} mg/kg",
                                            "Cd de l’acide %{x:.1f} mg/kg P2O5<br>coût %{y:.1f} $/t<br>Cd du gypse "
                                            "%{customdata:.2f} mg/kg") + "<extra></extra>")
        fig.add_vline(x=60, line=dict(color=AXIS, width=1, dash="dot"))
        fig.add_annotation(x=60, y=0, yref="paper", text=L("EU 60", "UE 60"), showarrow=False, xanchor="left",
                           yanchor="bottom", xshift=4, font=dict(family=MONO, size=11, color=INK2))
        fig.add_vline(x=target, line=dict(color=INK, width=1.5))
        fig.add_annotation(x=target, y=1, yref="paper", text=L(f"target {target:.0f}", f"cible {target:.0f}"), showarrow=False,
                           xanchor="left", yanchor="top", xshift=6, font=dict(size=11.5, color=INK))
        fig.update_xaxes(title=L("Cd left in the acid (mg per kg P2O5)", "Cd restant dans l’acide (mg par kg P2O5)"),
                         range=[0, max(70, target + 10)])
        fig.update_yaxes(title=PER_T)
        show(style(fig, 470))


# ================================================================== 4 · value for the plant
AI_GAP = 3.8        # median $/t above the hidden best after 20 tests, 30-campaign benchmark (results/bo_summary.md)
TESTS_DOE, TESTS_AI = 36, 14   # median plant tests to get within 5 $/t of the best: classic DoE vs the hybrid AI

with tab_val:
    guide(L("What the AI could be worth for OCP. Every input in the bar can be changed; all figures come from the simulation.",
            "Ce que l’IA pourrait valoir pour OCP. Chaque donnée de la barre se modifie ; tous les chiffres viennent de la "
            "simulation."), [
        (L("Input bar", "Barre de données"),
         L("Number of acid lines, tonnes per day, days per year, cost of one plant test, and how many times a year the "
           "process is re-tuned.",
           "Nombre de lignes d’acide, tonnes par jour, jours par an, coût d’un essai en usine, et nombre de réglages "
           "complets par an.")),
        (L("The four numbers", "Les quatre chiffres"),
         L("Money saved per tonne, per year on chemicals, plant tests avoided per year, and the total value per year.",
           "L’argent économisé par tonne, par an sur la chimie, les essais évités par an, et la valeur totale par an.")),
        (L("Cost to meet the target", "Coût pour atteindre la cible"),
         L("The cost per tonne with the classic method compared with the AI’s setting.",
           "Le coût par tonne avec la méthode classique, comparé au réglage de l’IA.")),
        (L("Jorf Lasfar scale", "Échelle de Jorf Lasfar"),
         L("With about 32 million tonnes of gypsum a year: tonnes of cadmium sent to the gypsum if the sludge is mixed in, "
           "or kept separate.",
           "Avec environ 32 millions de tonnes de gypse par an : les tonnes de cadmium envoyées au gypse si les boues y sont "
           "mélangées, ou gardées à part.")),
        (L("What the numbers rest on", "Sur quoi reposent les chiffres"),
         L("The facts, the model and your inputs behind each figure. The estimate can be downloaded.",
           "Les faits, le modèle et vos données derrière chaque chiffre. L’estimation se télécharge.")),
    ])
    with st.container(key="bar_val"):
        v1, v2, v3, v4, v5 = st.columns(5, vertical_alignment="bottom")
        n_lines = int(v1.number_input(L("Acid lines on low-Cd duty", "Lignes d’acide en bas-Cd"), 1, 30, 1, key="v_lines",
                                      help=L("Only the acid that must meet the target counts, e.g. the share sold to Europe.",
                                             "Seul l’acide qui doit atteindre la cible compte, par exemple la part vendue en Europe.")))
        tpd = float(v2.number_input(L("t P2O5 per line per day", "t P2O5 par ligne et par jour"), 200, 3000, 1200, 100, key="v_tpd",
                                    help=L("Size of one phosphoric acid line, in tonnes of P2O5 per day.",
                                           "Taille d’une ligne d’acide phosphorique, en tonnes de P2O5 par jour.")))
        days = float(v3.number_input(L("Operating days per year", "Jours de marche par an"), 200, 365, 330, 5, key="v_days",
                                     help=L("Days the line runs in a year, after stops for maintenance.",
                                            "Jours de marche de la ligne par an, après les arrêts de maintenance.")))
        test_cost = float(v4.number_input(L("Cost of one plant test ($)", "Coût d’un essai en usine ($)"), 0, 500000, 20000, 5000,
                                          key="v_test",
                                          help=L("Lab analyses, staff, and acid made off-spec while a test runs.",
                                                 "Analyses de labo, personnel, et acide hors spécification pendant l’essai.")))
        retunes = int(v5.number_input(L("Re-tunings per year", "Réglages complets par an"), 0, 12, 2, key="v_ret",
                                      help=L("Each new rock blend, new target or plant drift needs a new test campaign.",
                                             "Chaque nouveau mélange de roche, nouvelle cible ou dérive de l’usine demande une "
                                             "nouvelle campagne d’essais.")))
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
    M = lambda v: f"{v / 1e6:.1f}"

    strip = st.container(key="strip_val")
    k1, k2, k3, k4 = strip.columns(4, gap=None)
    tile(k1, L("Saved per tonne of P2O5", "Économie par tonne de P2O5"), f"{save_t:.1f}", PER_T,
         L(f"Formula setting {f_cost:.1f} → AI {ai_cost:.1f}", f"Réglage formule {f_cost:.1f} → IA {ai_cost:.1f}"),
         "bad" if f_cd > target else "ok",
         L(f"Formula setting misses: {f_cd:.1f} mg/kg", f"Le réglage formule rate la cible : {f_cd:.1f} mg/kg") if f_cd > target
         else L("Both meet the target", "Les deux atteignent la cible"))
    tile(k2, L("Saved per year on chemistry", "Économie par an sur la chimie"), M(save_yr), L("million $", "millions $"),
         L(f"{tonnes / 1e3:,.0f} kt P2O5 a year on low-Cd duty", f"{tonnes / 1e3:,.0f} kt P2O5 par an en bas-Cd").replace(",", " "
                                                                                                                       if LANG == "fr" else ","))
    tile(k3, L("Plant tests avoided per year", "Essais en usine évités par an"), f"{tests_saved}", L("tests", "essais"),
         L(f"{TESTS_DOE} → {TESTS_AI} tests per campaign · worth {M(tests_val)} M$",
           f"{TESTS_DOE} → {TESTS_AI} essais par campagne · soit {M(tests_val)} M$"), "info",
         L(f"{retunes} campaigns a year", f"{retunes} campagnes par an"))
    tile(k4, L("Total value per year", "Valeur totale par an"), M(total), L("million $", "millions $"),
         L("Simulation estimate, before a pilot", "Estimation par simulation, avant pilote"), "ok",
         L(f"{n_lines} line{'s' if n_lines > 1 else ''}", f"{n_lines} ligne{'s' if n_lines > 1 else ''}"))
    st.write("")
    src = (L(f"your live campaign in the AI optimiser tab ({live[1]} tests)",
             f"votre campagne en direct dans l’onglet Optimiseur IA ({live[1]} essais)") if live else
           L(f"the typical result after 20 tests (true best + {AI_GAP} $, 30-campaign benchmark). Run a campaign to 20 "
             f"tests in the AI optimiser tab and this tab uses your own result instead",
             f"le résultat typique après 20 essais (vrai optimum + {AI_GAP} $, banc d’essai de 30 campagnes). Faites une "
             f"campagne de 20 essais dans l’onglet Optimiseur IA et cet onglet utilisera votre propre résultat"))
    miss_txt = (L(f" and still leaves <b>{f_cd:.1f} mg/kg</b>, over the {target:.0f} target, so the real cost of meeting the "
                  f"target by hand is even higher",
                  f" et laisse encore <b>{f_cd:.1f} mg/kg</b>, au-dessus de la cible de {target:.0f} : le vrai coût pour "
                  f"atteindre la cible à la main est donc encore plus élevé") if f_cd > target else "")
    callout("info", L(f"<b>How to read this:</b> the formula setting is what an engineer gets from the textbook model. On the "
                      f"real plant it costs <b>{f_cost:.1f} $/t</b>{miss_txt}. The AI figure comes from {src}. The saving shown "
                      f"is a floor, not a promise.",
                      f"<b>Comment lire :</b> le réglage formule est ce qu’un ingénieur obtient avec le modèle théorique. Sur "
                      f"l’usine réelle il coûte <b>{f_cost:.1f} $/t</b>{miss_txt}. Le chiffre de l’IA vient de {src}. "
                      f"L’économie affichée est un plancher, pas une promesse."))
    st.write("")
    g1, g2 = st.columns([1.25, 1], gap="medium")
    with g1:
        with st.container(key="card_val"):
            head(L("Cost to meet the target, per tonne of P2O5", "Coût pour atteindre la cible, par tonne de P2O5"),
                 L(f"Real plant, {preset.split(' (')[0].split(':')[0]} rock, sludge kept separate, target {target:.0f} mg/kg.",
                   f"Usine réelle, roche {preset.split(' (')[0].split(' :')[0]}, boues séparées, cible {target:.0f} mg/kg."))
            names = [L("Formula setting", "Réglage formule") + (L(" (misses target)", " (rate la cible)") if f_cd > target else ""),
                     L("AI recommendation", "Recommandation IA"), L("True best (hidden)", "Vrai optimum (caché)")]
            vals = [f_cost, ai_cost, opt_v]
            fig = go.Figure(go.Bar(y=names, x=vals, orientation="h", marker_color=[GRAY, ACC, "#5A564D"],
                                   text=[f"{v:.1f}" for v in vals], textposition="outside",
                                   textfont=dict(family=MONO, size=12, color=INK), cliponaxis=False,
                                   hovertemplate="%{y}: %{x:.1f} $/t<extra></extra>"))
            fig.update_xaxes(title=PER_T, range=[0, max(vals) * 1.18])
            fig.update_yaxes(autorange="reversed")
            show(style(fig, 250, legend=False, cat_y=True))
        st.write("")
        with st.container(key="card_jorf"):
            cd_mix = o["cd_pg"] if ROUTE_TW == "mix" else o_alt["cd_pg"]
            cd_seg = o_alt["cd_pg"] if ROUTE_TW == "mix" else o["cd_pg"]
            head(L("At Jorf Lasfar scale: cadmium sent to the gypsum each year",
                   "À l’échelle de Jorf Lasfar : cadmium envoyé au gypse chaque année"),
                 L(f"About {JORF_PG_MT:.0f} million tonnes of phosphogypsum a year, moving from sea discharge to land storage "
                   f"and reuse (OCP–IFC project, works to April 2027). Plant twin setting, with the twin’s rock.",
                   f"Environ {JORF_PG_MT:.0f} millions de tonnes de phosphogypse par an, qui passent du rejet en mer au "
                   f"stockage à terre et à la valorisation (projet OCP–IFC, travaux jusqu’en avril 2027). Réglage du jumeau, "
                   f"avec sa roche."))
            j1, j2, j3 = st.columns(3, gap=None)
            tile(j1, L("Sludge mixed into the gypsum", "Boues mélangées au gypse"), f"{JORF_PG_MT * cd_mix:.0f}",
                 L("t Cd per year", "t Cd par an"), L(f"gypsum at {cd_mix:.2f} mg/kg", f"gypse à {cd_mix:.2f} mg/kg"),
                 "bad" if cd_mix > EU_SOIL_IMPROVER_CD else "ok",
                 L("Over the limit", "Au-dessus de la limite") if cd_mix > EU_SOIL_IMPROVER_CD
                 else L("Under the limit", "Sous la limite"))
            tile(j2, L("Sludge kept separate", "Boues séparées"), f"{JORF_PG_MT * cd_seg:.0f}", L("t Cd per year", "t Cd par an"),
                 L(f"gypsum at {cd_seg:.2f} mg/kg", f"gypse à {cd_seg:.2f} mg/kg"),
                 "bad" if cd_seg > EU_SOIL_IMPROVER_CD else "ok",
                 L("Over the limit", "Au-dessus de la limite") if cd_seg > EU_SOIL_IMPROVER_CD
                 else L("Under the limit", "Sous la limite"))
            tile(j3, L("Kept out of the gypsum", "Tenu hors du gypse"), f"{JORF_PG_MT * (cd_mix - cd_seg):.0f}",
                 L("t Cd per year", "t Cd par an"), L("by keeping the sludge apart", "en séparant les boues"), "info",
                 L("A choice, not a given", "Un choix, pas une fatalité"))
    with g2, st.container(key="card_basis"):
        head(L("What the numbers rest on", "Sur quoi reposent les chiffres"))
        st.markdown('<div class="why">' + L(
            """<b>Facts</b> · OCP 2024 revenue 9.76 bn $; Europe 24 % of it; fertilizers 69 % (OCP results, 20 Mar 2025, and
investor page). EU limit 60 mg Cd/kg P2O5 since 2022 (Reg. 2019/1009). OCP Nutricrops: fertilizers for Europe under 20
since 2025 (EU “low cadmium” label, June 2025). Jorf Lasfar: about 32 Mt of phosphogypsum a year (OCP–IFC, June 2026).<br><br>
<b>Model</b> · chemistry costs come from the plant twin with the prices in the Prices menu. Test counts come from 30 simulated
campaigns (results/bo_summary.md).<br><br><b>Your inputs</b> · line size, days, test cost and re-tunings are assumptions.
Change them above.""",
            """<b>Faits</b> · Chiffre d’affaires OCP 2024 : 9,76 Md$ ; Europe 24 % ; engrais 69 % (résultats OCP, 20 mars 2025,
et page investisseurs). Limite UE 60 mg Cd/kg P2O5 depuis 2022 (Règl. 2019/1009). OCP Nutricrops : engrais pour l’Europe
sous 20 depuis 2025 (label UE « faible teneur en cadmium », juin 2025). Jorf Lasfar : environ 32 Mt de phosphogypse par an
(OCP–IFC, juin 2026).<br><br><b>Modèle</b> · les coûts de la chimie viennent du jumeau avec les prix du menu Prix. Les
nombres d’essais viennent de 30 campagnes simulées (results/bo_summary.md).<br><br><b>Vos données</b> · taille de ligne,
jours, coût d’un essai et réglages par an sont des hypothèses. Modifiez-les ci-dessus.""") + '</div>',
                    unsafe_allow_html=True)
        case = L(
            f"# Cadmium-Fate AI: value estimate\n\nTarget {target:.0f} mg Cd/kg P2O5, sludge kept separate.\n\n"
            f"| Item | Value |\n|---|---|\n| Formula setting on the real plant | {f_cost:.1f} $/t, {f_cd:.1f} mg/kg |\n"
            f"| AI recommendation | {ai_cost:.1f} $/t (meets target) |\n| True best (hidden) | {opt_v:.1f} $/t |\n"
            f"| Saved per tonne P2O5 | {save_t:.1f} $ |\n| Acid on low-Cd duty | {tonnes:,.0f} t P2O5/yr |\n"
            f"| Saved per year, chemistry | {save_yr:,.0f} $ |\n| Plant tests avoided per year | {tests_saved} |\n"
            f"| Value of tests avoided | {tests_val:,.0f} $ |\n| **Total per year** | **{total:,.0f} $** |\n\n"
            f"Simulation estimate. Inputs: {n_lines} line(s) x {tpd:.0f} t/d x {days:.0f} d; test {test_cost:,.0f} $; "
            f"{retunes} re-tunings/yr. Confirm with a pilot on one line.\n",
            f"# Cadmium-Fate AI : estimation de valeur\n\nCible {target:.0f} mg Cd/kg P2O5, boues séparées.\n\n"
            f"| Poste | Valeur |\n|---|---|\n| Réglage formule sur l’usine réelle | {f_cost:.1f} $/t, {f_cd:.1f} mg/kg |\n"
            f"| Recommandation IA | {ai_cost:.1f} $/t (cible atteinte) |\n| Vrai optimum (caché) | {opt_v:.1f} $/t |\n"
            f"| Économie par tonne de P2O5 | {save_t:.1f} $ |\n| Acide en bas-Cd | {tonnes:,.0f} t P2O5/an |\n"
            f"| Économie par an, chimie | {save_yr:,.0f} $ |\n| Essais évités par an | {tests_saved} |\n"
            f"| Valeur des essais évités | {tests_val:,.0f} $ |\n| **Total par an** | **{total:,.0f} $** |\n\n"
            f"Estimation par simulation. Données : {n_lines} ligne(s) x {tpd:.0f} t/j x {days:.0f} j ; essai {test_cost:,.0f} $ ; "
            f"{retunes} réglages/an. À confirmer par un pilote sur une ligne.\n")
        st.download_button(L("Download this estimate (Markdown)", "Télécharger cette estimation (Markdown)"), case.encode(),
                           file_name=L(f"value_{target:.0f}mgkg.md", f"valeur_{target:.0f}mgkg.md"),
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
        rows.append(dict(key=name, mae=100 * float(np.mean(np.abs(p - yte))), cov=cov))
        slices[name] = m.predict(Xs)
    return pd.DataFrame(rows), slices, sl, tru(Xs)


with tab_lab:
    guide(L("Six AI models get the same few plant tests, then predict 600 points they have never seen. Lower error is better.",
            "Six modèles d’IA reçoivent les mêmes quelques essais, puis prédisent 600 points jamais vus. Une erreur plus "
            "faible est meilleure."), [
        (L("Settings bar", "Barre de réglages"),
         L("How many tests each model learns from, the seed (a number that fixes the random draw, so a result can be "
           "repeated), and whether to test in the explored range or on conditions never tried.",
           "Le nombre d’essais dont chaque modèle apprend, la graine (un nombre qui fixe le tirage au hasard, pour qu’un "
           "résultat puisse être refait), et si l’on teste dans la zone explorée ou sur des conditions jamais essayées.")),
        (L("Prediction error", "Erreur de prédiction"),
         L("The average error of each model, in points of % Cd removed. Our hybrid model is the one to watch.",
           "L’erreur moyenne de chaque modèle, en points de % de Cd retiré. Notre modèle hybride est celui à suivre.")),
        (L("Can you trust the error bars?", "Peut-on se fier aux barres d’erreur ?"),
         L("How often each model’s 90 % error bar contains the truth. Close to 90 % means the model is honest.",
           "Combien de fois la barre d’erreur à 90 % de chaque modèle contient la vraie valeur. Près de 90 % : le modèle est "
           "honnête.")),
        (L("What each model believes", "Ce que croit chaque modèle"),
         L("Each model’s curve compared with the true curve of the hidden plant.",
           "La courbe de chaque modèle comparée à la vraie courbe de l’usine cachée.")),
    ])
    with st.container(key="bar_lab"):
        l1, l2, l3 = st.columns([1.7, 0.6, 1.6], vertical_alignment="bottom")
        n_tr = l1.segmented_control(L("Training experiments given to every model", "Essais d’entraînement donnés à chaque modèle"),
                                    [6, 10, 15, 20, 30, 40], default=10, key="lab_n") or 10
        lab_seed = int(l2.number_input(L("Seed", "Graine"), 0, 999, 3, key="lab_seed"))
        test_kind = l3.segmented_control(L("Test on 600 unseen points", "Test sur 600 points jamais vus"), ["same", "new"],
                                         default="same", key="lab_kind",
                                         format_func=lambda k: L("Same range", "Même domaine") if k == "same"
                                         else L("Conditions never tried", "Conditions jamais testées")) or "same"
    st.write("")
    with st.spinner(L("Training 6 models…", "Entraînement des 6 modèles…")):
        res, slices, sl, tslice = lab(n_tr, lab_seed, test_kind)
    res = res.assign(model=res.key.map(lambda k: MODEL_STYLE[k][0]))
    c1, c2 = st.columns([1, 1.15], gap="small")
    with c1:
        with st.container(key="card_mae"):
            head(L("Prediction error", "Erreur de prédiction"),
                 L("Average error in % points of Cd removed. Lower is better.",
                   "Erreur moyenne en points de % de Cd éliminé. Plus bas, c’est mieux."))
            r = res.sort_values("mae", ascending=False)
            fig = go.Figure(go.Bar(y=r.model, x=r.mae, orientation="h", width=0.55,
                                   marker_color=[ACC if k == "hybrid" else "#C9C4B8" for k in r.key],
                                   text=[f"{v:.1f}" for v in r.mae], textposition="outside", cliponaxis=False,
                                   textfont=dict(color=INK),
                                   hovertemplate="%{y}: %{x:.2f} " + L("points", "points") + "<extra></extra>"))
            fig.update_yaxes(showgrid=False, tickfont=dict(color=INK))
            fig.update_xaxes(title=L("% points", "points de %"), range=[0, r.mae.max() * 1.2])
            show(style(fig, 290, legend=False, cat_y=True))
        st.write("")
        with st.container(key="card_cov"):
            head(L("Can you trust the error bars?", "Peut-on se fier aux barres d’erreur ?"),
                 L("Share of the 600 test points where the truth falls inside the model’s 90 % error bar. Honest is close "
                   "to 90 %.",
                   "Part des 600 points de test où la vraie valeur tombe dans la barre d’erreur à 90 % du modèle. Honnête = "
                   "proche de 90 %."))
            rows = ""
            for _, rr in res.dropna(subset=["cov"]).iterrows():
                good = rr["cov"] >= .8
                rows += (f'<div class="dest"><div class="d"><span class="sw" style="background:{MODEL_STYLE[rr.key][1]}"></span>'
                         f'{rr.model} · <span class="mono">{100 * rr["cov"]:.0f} %</span></div>'
                         + (f'<span class="chip ok">✓ {L("Honest", "Honnête")}</span>' if good else
                            f'<span class="chip bad">✕ {L("Over-confident", "Trop sûr de lui")}</span>') + '</div>')
            st.markdown(rows, unsafe_allow_html=True)
    with c2, st.container(key="card_beliefs"):
        head(L("What each model believes", "Ce que croit chaque modèle"),
             L("Cd removed vs crystals grown at 78 °C, 5 % sulfate, 52 % P2O5.",
               "Cd éliminé selon les cristaux formés, à 78 °C, 5 % de sulfate, 52 % de P2O5."))
        fig = go.Figure()
        fig.add_scatter(x=sl, y=100 * tslice, mode="lines", line=dict(color=INK, width=2, dash="dot"),
                        name=L("Hidden real plant", "Usine réelle cachée"))
        for k in ("physics", "nn", "gp", "hybrid"):
            if k not in slices:
                continue
            nm, col, dash = MODEL_STYLE[k]
            fig.add_scatter(x=sl, y=100 * slices[k], mode="lines", name=nm,
                            line=dict(color=col, dash=dash, width=2.5 if k == "hybrid" else 1.75),
                            hovertemplate=nm + ": %{y:.0f} %<extra></extra>")
        fig.update_xaxes(title=L("crystals grown (wt %)", "cristaux formés (% massique)"))
        fig.update_yaxes(title=L("Cd removed (%)", "Cd éliminé (%)"), range=[0, 100])
        show(style(fig, 540))
    st.markdown('<p class="note" style="margin-top:10px">'
                + L("Same hidden plant as the AI optimiser. Neural network = 5 small networks averaged, trained on this CPU in "
                    "under a second.",
                    "Même usine cachée que l’Optimiseur IA. Réseau de neurones = moyenne de 5 petits réseaux, entraînés sur ce "
                    "processeur en moins d’une seconde.") + '</p>', unsafe_allow_html=True)


# ================================================================== 6 · evidence
with tab_proof:
    guide(L("The results behind the claims, from 30 repetitions of every test, plus checks on real published data.",
            "Les résultats derrière les affirmations, sur 30 répétitions de chaque test, plus des vérifications sur des "
            "données publiées réelles."), [
        (L("Prediction error vs amount of data", "Erreur selon la quantité de données"),
         L("How the error of each model falls as it gets more tests. The hybrid is lowest from the start.",
           "Comment l’erreur de chaque modèle baisse quand il reçoit plus d’essais. L’hybride est le plus bas dès le début.")),
        (L("How fast each method finds the best setting", "Vitesse pour trouver le meilleur réglage"),
         L("Extra cost of the best setting found, test after test. Our AI gets within 5 $ per tonne of the best in about 14 "
           "tests; the classic method needs about 36.",
           "Le surcoût du meilleur réglage trouvé, essai après essai. Notre IA arrive à moins de 5 $ par tonne du meilleur "
           "en environ 14 essais ; la méthode classique en demande environ 36.")),
        (L("Checks against real published data", "Vérifications sur des données réelles"),
         L("Tests on four published studies: hide one result and predict it.",
           "Tests sur quatre études publiées : on cache un résultat et on le prédit.")),
        (L("Sources", "Sources"),
         L("Every number in the app, with its reference.", "Chaque chiffre de l’application, avec sa référence.")),
    ])
    e1, e2 = st.columns(2, gap="small")
    acc = ROOT / "results" / "accuracy_summary.csv"
    if acc.exists():
        a = pd.read_csv(acc)
        with e1, st.container(key="card_acc"):
            head(L("Prediction error vs amount of data", "Erreur de prédiction selon la quantité de données"),
                 L("Mean of 30 repetitions on the hidden plant.", "Moyenne de 30 répétitions sur l’usine cachée."))
            tk = st.segmented_control(L("Test", "Test"), ["in_domain", "extrapolation"], default="in_domain", key="acc_kind",
                                      label_visibility="collapsed",
                                      format_func=lambda t: L("Inside the explored range", "Dans le domaine exploré")
                                      if t == "in_domain" else L("Conditions never tried", "Conditions jamais testées")) or "in_domain"
            fig = go.Figure()
            for k, (nm, col, dash) in MODEL_STYLE.items():
                d = a[(a.test == tk) & (a.model == k)]
                fig.add_scatter(x=d.n, y=d.mae, mode="lines+markers", name=nm,
                                line=dict(color=col, dash=dash, width=2.5 if k == "hybrid" else 1.75),
                                marker=dict(size=7, line=dict(color=SURF, width=1.5)),
                                hovertemplate=nm + L(": %{y:.1f} points at n=%{x}", " : %{y:.1f} points à n=%{x}") + "<extra></extra>")
            fig.update_xaxes(title=L("training experiments", "essais d’entraînement"))
            fig.update_yaxes(title=L("% points (log scale)", "points de % (échelle log)"), type="log", tickvals=[1, 2, 5, 10, 20, 50])
            show(style(fig, 400))
    bo_raw = ROOT / "results" / "bo_raw.json"
    if bo_raw.exists():
        d = json.loads(bo_raw.read_text())
        with e2, st.container(key="card_bo"):
            head(L("How fast each method finds the best setting", "À quelle vitesse chaque méthode trouve le meilleur réglage"),
                 L("Median of 30 campaigns, Khouribga rock. Gap to the true best in $ per t P2O5.",
                   "Médiane de 30 campagnes, roche de Khouribga. Écart au vrai optimum en $ par t P2O5."))
            fig = go.Figure()
            names = {"random": (L("Random", "Au hasard"), "#C9C4B8"), "rsm": (L("Classic RSM", "RSM classique"), GRAY),
                     "gp_bo": (L("Pure-ML optimiser", "Optimiseur 100 % ML"), S2), "hybrid": (L("Hybrid AI (ours)", "IA hybride (la nôtre)"), ACC)}
            for m, (nm, col) in names.items():
                runs = [r for r in d["runs"] if r["scenario"] == "static" and r["method"] == m]
                Mx = np.full((len(runs), 40), 200.0)
                for i, r in enumerate(runs):
                    for n, reg, okk in r["regret"]:
                        if n <= 40 and reg is not None and okk:
                            Mx[i, n - 1] = min(reg, 200)
                fig.add_scatter(x=np.arange(1, 41), y=np.median(Mx, 0), mode="lines", name=nm,
                                line=dict(color=col, width=2.5 if m == "hybrid" else 1.75),
                                hovertemplate=nm + L(": %{y:.1f} $/t after %{x} tests", " : %{y:.1f} $/t après %{x} essais")
                                + "<extra></extra>")
            fig.add_hline(y=5, line=dict(color=INK, width=1, dash="dot"))
            fig.add_annotation(x=40, y=np.log10(5), text=L("within 5 $/t", "à moins de 5 $/t"), showarrow=False, xanchor="right",
                               yanchor="bottom", font=dict(size=11.5, color=INK))
            fig.update_xaxes(title=L("plant experiments", "essais en usine"))
            fig.update_yaxes(title=L("$ per t P2O5 (log scale)", "$ par t P2O5 (échelle log)"), type="log",
                             range=[np.log10(1.5), np.log10(260)],
                             tickvals=[2, 5, 10, 20, 50, 100, 200],
                             ticktext=["2", "5", "10", "20", "50", "100", L("none yet", "aucun")])
            show(style(fig, 444))
    rv = ROOT / "results" / "real_validation.json"
    if rv.exists():
        v = json.loads(rv.read_text())
        st.write("")
        with st.container(key="card_real"):
            head(L("Checks against real published data", "Vérifications sur des données réelles publiées"),
                 L("× = leave-one-out error divided by the spread of the data. Below 1 beats guessing the average.",
                   "× = erreur en validation croisée (un essai caché à la fois) divisée par la dispersion des données. Sous 1, "
                   "on fait mieux que deviner la moyenne."))
            cS, cT, cR = L("Study", "Étude"), L("Test", "Test"), L("Result", "Résultat")
            hide = L("Hide one run, predict it", "Cacher un essai, le prédire")
            rows = [{cS: "Mahloub 2026 (UM6P)",
                     cT: L("Formula set on one published point predicts the other",
                           "La formule calée sur un point publié prédit l’autre"),
                     cR: L(f"{v['V1_mahloub']['held_out_point']['model']['6.0']} % vs 94.67 % published",
                           f"{v['V1_mahloub']['held_out_point']['model']['6.0']} % contre 94,67 % publié")}]
            b = v["V2_bounou_LOO"]["Cd"]
            rows.append({cS: L("Bounou 2013 · 9 runs", "Bounou 2013 · 9 essais"), cT: hide,
                         cR: L(f"Paper’s model {b['paper model: full interactions']['nrmse']}× · average alone "
                               f"{b['mean (no model)']['nrmse']}×",
                               f"Modèle de l’article {b['paper model: full interactions']['nrmse']}× · moyenne seule "
                               f"{b['mean (no model)']['nrmse']}×")})
            for key, label in (("V5_bchitou_LOO", L("Bchitou 1996 · 31 runs", "Bchitou 1996 · 31 essais")),
                               ("V6_hajem_LOO", L("Hajem 2010 · 32 runs", "Hajem 2010 · 32 essais"))):
                if key in v:
                    r_ = {k: x for k, x in v[key].items() if not k.startswith("_")}
                    simp = min(x["nrmse"] for k, x in r_.items() if "simplified" in k)
                    rows.append({cS: label, cT: hide,
                                 cR: L(f"15-term RSM {r_['paper RSM: full quadratic (15 terms)']['nrmse']}× · 3-term {simp}× · "
                                       f"GP {r_['GP (ML)']['nrmse']}× · neural net {r_['neural network (ML)']['nrmse']}×",
                                       f"RSM à 15 termes {r_['paper RSM: full quadratic (15 terms)']['nrmse']}× · 3 termes "
                                       f"{simp}× · GP {r_['GP (ML)']['nrmse']}× · réseau de neurones "
                                       f"{r_['neural network (ML)']['nrmse']}×")})
            c4 = v["V4_arhouni_calibration"]["no additive"]
            rows.append({cS: "Arhouni 2026", cT: L("Twin calibration (not a validation)", "Calage du jumeau (pas une validation)"),
                         cR: L(f"Gypsum Cd {c4['pg_cd'][1]} vs {c4['pg_cd'][0]} · Ra-226 {c4['pg_ra'][1]} vs {c4['pg_ra'][0]}",
                               f"Cd du gypse {c4['pg_cd'][1]} contre {c4['pg_cd'][0]} · Ra-226 {c4['pg_ra'][1]} contre "
                               f"{c4['pg_ra'][0]}")})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            st.markdown('<p class="note">' + L(
                "Lesson: with 10–30 experiments, a few meaningful terms beat flexible models. That is why the hybrid puts the "
                "known physics in the structure and lets ML learn only the correction.",
                "Leçon : avec 10 à 30 essais, quelques termes qui ont un sens physique battent les modèles flexibles. C’est "
                "pourquoi l’hybride met la physique connue dans la structure et ne laisse au ML que la correction.") + '</p>',
                unsafe_allow_html=True)
    st.write("")
    with st.expander(L("Sources · every number traced", "Sources · chaque chiffre tracé")):
        src = ROOT / "SOURCES.md"
        if src.exists():
            st.markdown(src.read_text())
