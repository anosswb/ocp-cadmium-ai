"""Regulatory limits and calibration anchors. Every value is traced in SOURCES.md."""

# --- Product acid -----------------------------------------------------------
EU_CD_LIMIT_FERT = 60.0        # mg Cd / kg P2O5, Reg. (EU) 2019/1009 PFC 1(C)(I)
EU_CD_TARGET_LOW = 20.0        # mg Cd / kg P2O5, proposed long-term EU path, OCP low-Cd grade

# France (JO 2 Oct 2026; arrêtés du 18 septembre 2026; service-public.gouv.fr A19091, 14 Oct 2026):
# max Cd in phosphate fertilisers, mg Cd / kg P2O5, by date of application
FR_CD_SCHEDULE = [("2027-01-01", 60.0), ("2028-01-01", 40.0), ("2030-01-01", 20.0)]
FR_CD_HA_CAP = 3.0             # g Cd / ha / yr from mineral fertilisers, France from 2027 (same texts)
ANSES_CD_HA = 2.0              # g Cd / ha / yr, ANSES recommendation (quoted by service-public.gouv.fr)
OCP_LOW_CD_SINCE = "2025-01-01"   # OCP Nutricrops: fertilisers for Europe < 20 mg Cd/kg P2O5 (LesEco 26 Jun 2025)

# Jorf Lasfar phosphogypsum (MCG24, 9 Jun 2026, OCP-IFC loan): ~32 Mt PG / yr, ~5 t PG per t acid,
# land storage of 22 Mt on 115 ha replacing sea discharge, works to end April 2027
JORF_PG_MT = 32.0

# --- Phosphogypsum destinations -----------------------------------------------
EU_SOIL_IMPROVER_CD = 1.5      # mg/kg DM, Reg. (EU) 2019/1009 PFC 3(B)
EPA_AG_RA226 = 370.0           # Bq/kg (10 pCi/g), 40 CFR 61.204(b)
BUILDING_RAEQ = 370.0          # Bq/kg radium-equivalent guideline (quoted by Arhouni 2026)

DESTINATIONS = {
    # name: dict of constraints on PG composition (None = no constraint)
    "Agriculture (EU soil improver + EPA Ra)": {"cd_pg": EU_SOIL_IMPROVER_CD, "ra_pg": EPA_AG_RA226},
    "Construction / roads (Ra-eq)":            {"cd_pg": None, "ra_pg": BUILDING_RAEQ},
    "Stack (no reuse)":                        {"cd_pg": None, "ra_pg": None},
}

# --- Calibration anchors (Moroccan data) --------------------------------------
ROCK_KHOURIBGA = dict(              # Anouar 2024 Table 1 + Arhouni 2026 Table 1/2
    p2o5=30.5,                      # wt %
    sio2_reactive=1.1,              # wt %
    ra226=1032.0,                   # Bq/kg
    u238=1191.0,                    # Bq/kg
    tree=575.0,                     # ppm total REE
    cd=15.5,                        # mg/kg, DERIVED: closes Cd balance between
                                    # Kouzbour 2022 Moroccan WPA (11 ppm @ 23 % P2O5)
                                    # and Arhouni 2026 PG Cd (1.32 mg/kg)
)
PG_PER_ROCK = 5.0 / 3.5             # t PG / t rock, Arhouni 2026 Eq. 9

PG_MEASURED = dict(                 # Arhouni 2026
    cd_no_add=1.32, cd_add=1.00,
    ra_no_add=879.0, ra_add=617.0,
    u_no_add=224.0, u_add=89.0,
)

MAHLOUB_2026 = dict(                # abstract, Hydrometallurgy 246, 106905
    feed_p2o5=53.31, feed_cd_mg_L=39.0,
    opt=dict(T=80.0, solids=1.14, sulfate=6.0, p2o5=53.31, removal=64.92),
    non_opt=dict(removal=94.67, solids_hint=">6 wt% (about 5x the optimised sludge)"),
)
