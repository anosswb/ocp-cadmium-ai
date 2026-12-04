"""Real experimental tables transcribed from open-access papers (see SOURCES.md).

Only numeric TABLES are used. Values read off figures by a PDF parser are excluded.
"""
import pandas as pd

# Bounou, Zakaria, Ibno Namr 2013, MATEC Web Conf. 5, 04039, Table 1 (open access, CC-BY).
# Pretreatment of Moroccan industrial WPA with natural sediment. 2^3 full factorial + centre.
# X1 dose (% w/w), X2 temperature (°C), X3 time (min); responses in ppm in the treated acid.
BOUNOU_2013 = pd.DataFrame(
    [[1, 20, 10, 11567, 1454, 34, 460, 60],
     [5, 20, 10, 8120, 2034, 40, 657, 44],
     [1, 80, 10, 10206, 816, 36, 640, 118],
     [5, 80, 10, 7730, 1515, 38, 568, 29],
     [1, 20, 30, 8563, 1995, 42, 769, 59],
     [5, 20, 30, 10497, 2281, 40, 562, 63],
     [1, 80, 30, 7554, 621, 36, 582, 31],
     [5, 80, 30, 4992, 785, 52, 735, 15],
     [3, 50, 20, 7736, 1739, 46, 625, 52]],
    columns=["dose", "T", "time", "SO4", "F", "Cd", "Cr", "OM"])

# Anouar et al. 2024, Heliyon, PMC11550121, Table 4 (open access).
# Khouribga rock, 2 L reactor at 78-82 °C. Silica dose in kg/t P2O5.
ANOUAR_2024 = pd.DataFrame(
    [[0.0, 96.6, 86.9, 89.8, 5.5, 25.0],
     [0.0, 96.9, 90.2, 93.9, 5.9, 26.9],
     [3.6, 97.2, 92.8, 96.2, 7.8, 31.6],
     [4.0, 96.8, 91.5, 94.1, 7.3, 30.3],
     [5.0, 96.1, 82.7, 86.3, 6.8, 27.1],
     [6.0, 96.2, 86.5, 89.9, 6.6, 27.0]],
    columns=["silica_kg", "attack_yield", "chem_yield", "filt_eff", "filterability", "p2o5_acid"])

# Arhouni et al. 2026, BIO Web Conf. RENA25 02004, Table 1 and Section 3.1 (open access).
ARHOUNI_2026 = pd.DataFrame(
    [["no additive", 1.32, 879.0, 224.0],
     ["fly ash + silica", 1.00, 617.0, 89.0]],
    columns=["case", "pg_cd_mgkg", "pg_ra226_Bqkg", "pg_u238_Bqkg"])

# Mahloub et al. 2026, Hydrometallurgy 246, 106905 (abstract).
MAHLOUB_2026_POINTS = pd.DataFrame(
    [["optimised", 80.0, 1.14, 6.0, 53.31, 64.92],
     ["non-optimised", None, ">6", None, 53.31, 94.67]],
    columns=["case", "T", "solids", "sulfate", "p2o5", "cd_removal_pct"])
