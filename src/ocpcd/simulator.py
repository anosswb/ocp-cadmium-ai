"""Impurity-fate digital twin of a Moroccan wet-process phosphoric acid line.

Basis: 1 tonne of P2O5 in product acid.

    rock ──► dihydrate reactor ──► filter ──► weak acid ──► concentration ──► CPA ──► decadmiation ──► product acid
                   │                                                               │
                   └──────────────► phosphogypsum (PG) ◄──── Cd-sludge (if mixed) ─┘

Physics used (each line points to SOURCES.md):
  * Element split in the reactor uses enrichment / transfer factors measured on
    Moroccan rock and PG (Arhouni 2026). Cd split is calibrated so the model
    reproduces Moroccan WPA Cd (Kouzbour 2022) AND Moroccan PG Cd (Arhouni 2026).
  * Additive (fly ash + silica) shifts Ra, U, Cd and REE away from PG (Arhouni 2026).
  * Silica conditioner changes chemical yield, with an optimum near 3.6 kg/t P2O5
    (Anouar 2024 Table 4); the optimum moves when rock reactive silica drifts.
  * Decadmiation by co-crystallisation uses an equilibrium (Henderson-Kracek type)
    partition: removal R = K*s / (1 + K*s), s = solids wt %. With one constant
    calibrated on Mahloub 2026's optimised point, it predicts the second
    published point within about 4 percentage points.

The dependencies of K on temperature, sulfate and P2O5 are PRIORS (directions
from the literature, magnitudes unknown). Learning them from data is the ML
model's job. A `PlantParams` instance with different hidden values plays the
"real plant" in benchmarks.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict, replace
import numpy as np

from .constants import (ROCK_KHOURIBGA, PG_PER_ROCK, DESTINATIONS,
                        EU_CD_TARGET_LOW)


# ---------------------------------------------------------------- inputs
@dataclass
class Rock:
    p2o5: float = ROCK_KHOURIBGA["p2o5"]                 # wt %
    cd: float = ROCK_KHOURIBGA["cd"]                     # mg/kg
    ra226: float = ROCK_KHOURIBGA["ra226"]               # Bq/kg
    u238: float = ROCK_KHOURIBGA["u238"]                 # Bq/kg
    tree: float = ROCK_KHOURIBGA["tree"]                 # ppm
    sio2_reactive: float = ROCK_KHOURIBGA["sio2_reactive"]  # wt %


@dataclass
class Controls:
    T_dec: float = 80.0        # °C, decadmiation temperature
    solids_dec: float = 1.14   # wt %, crystallised solids in CPA
    sulfate_dec: float = 6.0   # wt %, free sulfate in decadmiation
    p2o5_dec: float = 53.31    # wt %, CPA strength
    silica_kg: float = 0.0     # kg / t P2O5, silica conditioner in reactor
    flyash_kg: float = 0.0     # kg / t P2O5, fly ash + silica capture additive
    route: str = "mix"         # Cd-sludge routing: "mix" into PG, or "segregate"


# Optimisation bounds, used by BO and the demo
BOUNDS = {
    "T_dec":       (60.0, 95.0),
    "solids_dec":  (0.3, 7.0),
    "sulfate_dec": (2.0, 7.0),
    "p2o5_dec":    (48.0, 54.0),
    "silica_kg":   (0.0, 6.0),
    "flyash_kg":   (0.0, 150.0),
}
VARS = list(BOUNDS)


@dataclass
class PlantParams:
    """Process constants. Defaults = literature calibration; the 'real plant' differs."""
    # decadmiation, Henderson-Kracek constant and its priors
    K0: float = 1.622          # 1/wt%, calibrated on Mahloub 2026 optimum (R=64.92% @ s=1.14)
    T_opt: float = 80.0        # °C
    qT: float = 0.30           # curvature of the temperature penalty, per (10 °C)^2
    bS: float = 0.60           # exponent of sulfate effect
    bP: float = 0.15           # per wt% P2O5 (anhydrite favoured in stronger acid)
    # reactor split, calibrated on Moroccan data
    f_cd_pg: float = 0.122     # fraction of rock Cd to PG (closes Kouzbour + Arhouni balance)
    ef_ra: float = 0.85        # PG/rock Ra-226 concentration ratio (879/1032)
    ef_u: float = 0.188        # PG/rock U-238 ratio (224/1191)
    tf_ree: float = 0.55       # REE transfer factor to PG
    # additive (Arhouni 2026, full dose about 120 kg/t P2O5)
    add_scale: float = 60.0    # kg/t P2O5, saturation scale
    add_ra: float = 0.30       # max relative drop of PG Ra
    add_u: float = 0.60
    add_cd: float = 0.24
    add_ree: float = 0.07
    # yield vs silica (Anouar 2024)
    y0: float = 88.5           # % chemical yield, no additive, nominal rock
    y_bump: float = 4.3
    y_width: float = 0.67      # kg/t P2O5
    y_over: float = 4.0        # yield points lost per kg/t overdose
    silica_opt_nominal: float = 3.6
    silica_drift_gain: float = 10.0   # kg/t P2O5 extra optimum per wt% reactive-silica deficit
    # sludge
    cake_liquor: float = 0.45  # liquor fraction of wet sludge
    # economics (ILLUSTRATIVE, adjustable in demo)
    price_p2o5: float = 1000.0     # $/t P2O5
    price_flyash: float = 20.0     # $/t
    price_silica: float = 150.0    # $/t
    hazwaste_cost: float = 250.0   # $/t wet Cd-sludge if segregated
    heat_cost: float = 0.6         # $/(t P2O5 · °C above 60 °C)
    noise: float = 0.0             # relative measurement noise


DEFAULT = PlantParams()

# A plausible "real plant" whose constants the models do NOT know.
REAL_PLANT = replace(DEFAULT, K0=1.25, T_opt=86.0, qT=0.55, bS=1.05, bP=0.08,
                     f_cd_pg=0.14, silica_opt_nominal=4.2, noise=0.03)


# ---------------------------------------------------------------- model
def hk_constant(T, sulfate, p2o5, p: PlantParams):
    """Henderson-Kracek distribution constant K (1/wt% solids)."""
    t = (np.asarray(T) - p.T_opt) / 10.0
    return (p.K0 * np.exp(-p.qT * t ** 2)
            * (np.asarray(sulfate) / 6.0) ** p.bS
            * np.exp(p.bP * (np.asarray(p2o5) - 53.31)))


def cd_removal(T, solids, sulfate, p2o5, p: PlantParams = DEFAULT):
    K = hk_constant(T, sulfate, p2o5, p)
    ks = K * np.asarray(solids)
    return ks / (1.0 + ks)


def chemical_yield(silica_kg, sio2_reactive, p: PlantParams = DEFAULT):
    deficit = max(0.0, ROCK_KHOURIBGA["sio2_reactive"] - sio2_reactive)
    opt = p.silica_opt_nominal + p.silica_drift_gain * deficit
    base = p.y0 - 8.0 * deficit             # silica-poor rock filters and reacts worse
    bump = p.y_bump * np.exp(-((silica_kg - opt) / p.y_width) ** 2)
    over = p.y_over * max(0.0, silica_kg - opt - 0.7)
    return float(np.clip(base + bump - over, 60.0, 99.0))


def simulate(rock: Rock, c: Controls, p: PlantParams = DEFAULT, rng=None) -> dict:
    rng = rng or np.random.default_rng()

    # 1. reactor
    y = chemical_yield(c.silica_kg, rock.sio2_reactive, p)
    m_rock = 1.0 / (rock.p2o5 / 100.0 * y / 100.0)                 # t rock / t P2O5
    m_pg = m_rock * PG_PER_ROCK + 0.6 * c.flyash_kg / 1000 + c.silica_kg / 1000

    phi = 1.0 - np.exp(-c.flyash_kg / p.add_scale)                  # additive effect 0..1
    sat = 1.0 - np.exp(-120.0 / p.add_scale)                        # effect at Arhouni dose
    f_cd = p.f_cd_pg * (1 - p.add_cd / sat * phi)
    ef_ra = p.ef_ra * (1 - p.add_ra / sat * phi)
    ef_u = p.ef_u * (1 - p.add_u / sat * phi)
    tf_ree = p.tf_ree * (1 - p.add_ree / sat * phi)

    cd_total = rock.cd * m_rock                                     # g Cd / t P2O5
    cd_pg_main = cd_total * f_cd                                    # g
    cd_acid_in = cd_total - cd_pg_main                              # g  == mg/kg P2O5

    # 2. decadmiation
    R = float(cd_removal(c.T_dec, c.solids_dec, c.sulfate_dec, c.p2o5_dec, p))
    cd_removed = cd_acid_in * R                                     # g
    cd_acid_out = cd_acid_in - cd_removed                           # mg/kg P2O5

    m_cpa = 1.0 / (c.p2o5_dec / 100.0)                              # t CPA / t P2O5
    sludge_dry = c.solids_dec / 100.0 * m_cpa                       # t
    sludge_wet = sludge_dry / (1 - p.cake_liquor)
    p2o5_loss_dec = ((sludge_wet - sludge_dry) * c.p2o5_dec / 100.0 + 0.01 * sludge_dry)
    loss_dec_pct = 100.0 * p2o5_loss_dec

    # 3. phosphogypsum composition
    if c.route == "mix":
        cd_pg = (cd_pg_main + cd_removed) / m_pg
        haz_sludge_t, cd_sludge = 0.0, 0.0
    else:
        cd_pg = cd_pg_main / m_pg
        haz_sludge_t = sludge_wet
        cd_sludge = cd_removed / max(sludge_dry, 1e-9)              # mg/kg dry sludge
    ra_pg = rock.ra226 * ef_ra
    u_pg = rock.u238 * ef_u
    ree_pg = rock.tree * m_rock * tf_ree / m_pg

    # 4. economics (illustrative)
    loss_reactor_pct = 100.0 - y
    cost = (p.price_p2o5 * (loss_reactor_pct + loss_dec_pct) / 100.0
            + p.price_flyash * c.flyash_kg / 1000 + p.price_silica * c.silica_kg / 1000
            + p.hazwaste_cost * haz_sludge_t + p.heat_cost * max(0.0, c.T_dec - 60.0))

    out = dict(
        yield_pct=y, m_rock=m_rock, m_pg=m_pg,
        cd_acid_in=cd_acid_in, cd_removal_pct=100 * R, cd_acid=cd_acid_out,
        sludge_wet_kg=1000 * sludge_wet, p2o5_loss_dec_pct=loss_dec_pct,
        cd_pg=cd_pg, ra_pg=ra_pg, u_pg=u_pg, ree_pg=ree_pg,
        cd_sludge_mgkg=cd_sludge, haz_sludge_kg=1000 * haz_sludge_t,
        cost_usd=cost,
        cd_to_acid_g=cd_acid_out, cd_to_pg_g=cd_pg * m_pg, cd_to_sludge_g=cd_removed if c.route != "mix" else 0.0,
    )
    if p.noise > 0:
        for k in ("cd_removal_pct", "cd_acid", "cd_pg", "ra_pg", "ree_pg", "yield_pct", "sludge_wet_kg"):
            out[k] = float(out[k] * (1 + p.noise * rng.standard_normal()))
        out["cd_removal_pct"] = float(np.clip(out["cd_removal_pct"], 0, 100))
    return out


def compliance(out: dict, destination: str, cd_target: float = EU_CD_TARGET_LOW) -> dict:
    lim = DESTINATIONS[destination]
    checks = {"acid_cd": out["cd_acid"] <= cd_target}
    if lim.get("cd_pg") is not None:
        checks["pg_cd"] = out["cd_pg"] <= lim["cd_pg"]
    if lim.get("ra_pg") is not None:
        checks["pg_ra"] = out["ra_pg"] <= lim["ra_pg"]
    if lim.get("ree_min") is not None:
        checks["pg_ree"] = out["ree_pg"] >= lim["ree_min"]
    checks["all"] = all(checks.values())
    return checks


def controls_from_vector(x, route="mix") -> Controls:
    return Controls(**{k: float(v) for k, v in zip(VARS, x)}, route=route)
