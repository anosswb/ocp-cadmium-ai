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


# Bchitou, Hamad, Lacout, Ferhat 1996, Phosphorus Sulfur Silicon 119, 193-199, Table II.
# Lab wet-process attack of apatite spiked with Cd3(PO4)2 (initial Cd 1 % = 10 000 ppm).
# Orthogonal central composite design, 31 runs (16 factorial, 8 star, 7 centre).
# Factors: initial %P2O5 (20-40), %H2SO4 (24-26), "ls" = 14.5-16.5 (the paper's Table I
# labels this column inconsistently; the text calls it the liquid/solid ratio), T (70-90 °C).
# Response: Cd remaining in the acid (ppm). All values are multiples of 40 ppm, so the
# measurement resolution is about 40 ppm (seven centre points all read 120).
_B = [(25, 24.5, 15, 75, 40), (35, 24.5, 15, 75, 80), (25, 25.5, 15, 75, 120), (35, 25.5, 15, 75, 280),
      (25, 24.5, 16, 75, 200), (35, 24.5, 16, 75, 200), (25, 25.5, 16, 75, 200), (35, 25.5, 16, 75, 240),
      (25, 24.5, 15, 85, 80), (35, 24.5, 15, 85, 280), (25, 25.5, 15, 85, 240), (35, 25.5, 15, 85, 320),
      (25, 24.5, 16, 85, 120), (35, 24.5, 16, 85, 160), (25, 25.5, 16, 85, 240), (35, 25.5, 16, 85, 200),
      (20, 25, 15.5, 80, 80), (40, 25, 15.5, 80, 160), (30, 24, 15.5, 80, 80), (30, 26, 15.5, 80, 240),
      (30, 25, 14.5, 80, 280), (30, 25, 16.5, 80, 80), (30, 25, 15.5, 70, 120), (30, 25, 15.5, 90, 120)] \
    + [(30, 25, 15.5, 80, 120)] * 7
BCHITOU_1996 = pd.DataFrame(_B, columns=["p2o5", "h2so4", "ls", "T", "cd_ppm"])

# Hajem, Djebali, M'nif 2010, CLEAN Soil Air Water 38(9), 859-864, Tables 2-3.
# Tunisian phosphogypsum (200 g) mixed with ground CaCO3, kept in a water bath; the
# released solution is analysed. Central composite design, 32 runs (8 centre points).
# Coded factors: X1 CaCO3 grain size (69-217 um), X2 CaCO3 mass (2-10 g),
# X3 time (3-31 h), X4 temperature (23-35 °C). Responses: pH, Cd (table unit 0.1 mg/L;
# the verified optimum reads 0.018-0.021 mg/L, matching the model's 0.19 table units), F (mg/L).
_HAJ_CODED = [(a, b, c, d) for d in (-1, 1) for c in (-1, 1) for b in (-1, 1) for a in (-1, 1)] \
    + [(-2, 0, 0, 0), (2, 0, 0, 0), (0, -2, 0, 0), (0, 2, 0, 0), (0, 0, -2, 0), (0, 0, 2, 0),
       (0, 0, 0, -2), (0, 0, 0, 2)] + [(0, 0, 0, 0)] * 8
_HAJ_Y = [(4.65, 3.60, 30.8), (4.71, 3.56, 37.2), (6.39, 0.15, 19.3), (6.53, 0.21, 21.6),
          (4.84, 3.35, 28.6), (4.56, 3.11, 33.6), (7.33, 0.13, 16.9), (7.41, 0.17, 22.6),
          (5.36, 3.25, 32.4), (5.63, 3.57, 35.8), (5.82, 0.31, 20.7), (6.46, 0.46, 23.8),
          (4.74, 3.54, 22.1), (5.09, 2.98, 24.1), (7.95, 0.11, 14.9), (7.71, 0.13, 16.6),
          (6.45, 0.12, 26.5), (5.22, 1.56, 33.3), (3.25, 9.29, 65.5), (6.25, 1.30, 32.1),
          (5.15, 1.25, 17.3), (6.64, 0.16, 8.9), (6.15, 2.75, 16.9), (6.42, 1.10, 11.4),
          (5.55, 0.49, 14.1), (5.04, 0.68, 17.9), (5.21, 0.74, 20.4), (5.62, 1.26, 15.6),
          (4.92, 0.35, 16.3), (4.87, 1.47, 19.2), (5.68, 0.78, 15.1), (5.95, 1.16, 18.5)]
HAJEM_2010 = pd.DataFrame([(*x, *y) for x, y in zip(_HAJ_CODED, _HAJ_Y)],
                          columns=["x_grain", "x_mass", "x_time", "x_T", "pH", "cd", "F"])
