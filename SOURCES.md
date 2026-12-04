# Sources ledger

Every number used by the simulator, the dataset or the slides comes from a line in this file.

- **Status `verified`**: read in the source itself (full text, official legal text, or the abstract when the number is in the abstract).
- **Status `pending`**: the PDF has been requested and is not yet read.

## Regulatory limits (constraints in the optimizer)

| Quantity | Value | Source | Status |
|---|---|---|---|
| EU fertiliser Cd limit | 60 mg Cd / kg P2O5 | Reg. (EU) 2019/1009, Annex I, PFC 1(C)(I) | verified |
| EU target (proposed path) | 40, then 20 mg Cd / kg P2O5 | European Parliament legislative train, review of FPR; also cited in Mahloub 2026 abstract | verified |
| EU inorganic soil improver, PFC 3(B) | Cd ≤ 1.5 mg/kg dry matter | Reg. (EU) 2019/1009 Annex I PFC 3(B) (EUR-Lex consolidated 2024-07-03; legislation.gov.uk) | verified |
| US EPA phosphogypsum for agriculture | Ra-226 ≤ 10 pCi/g (= 370 Bq/kg) | 40 CFR 61.204(b), eCFR | verified |
| Building materials, Ra-eq | 370 Bq/kg guideline | quoted in Arhouni et al. 2026 (EC guideline) | verified (secondary) |

## Moroccan process data

| Quantity | Value | Source | Status |
|---|---|---|---|
| Phosphate rock (Khouribga) composition | P2O5 30.5 %, CaO 50.4 %, SiO2 total 2.6 %, reactive 1.1 %, F 3.4 % | Anouar et al. 2024, Heliyon, PMC11550121, Table 1 | verified |
| Reactor runs with silica additive (6 runs) | yield, filterability, P2O5 losses vs dose 0–6 kg/t P2O5 | Anouar et al. 2024, Table 4 | verified |
| Rock radionuclides | U-238 1191 Bq/kg, Ra-226 1032 Bq/kg | Arhouni et al. 2026, BIO Web Conf. (RENA25 02004), Table 1 | verified |
| PG radionuclides, no additive | Ra-226 879 Bq/kg, U-238 224 Bq/kg | Arhouni et al. 2026, Table 1 | verified |
| PG radionuclides, fly ash + silica | Ra-226 617 Bq/kg, U-238 89 Bq/kg | Arhouni et al. 2026, Table 1 | verified |
| PG cadmium | 1.32 mg/kg (no additive), 1.0 mg/kg (with additive) | Arhouni et al. 2026, §3.1 | verified |
| PG production factor | 3.5 t rock → 5 t PG | Arhouni et al. 2026, Eq. 9 | verified |
| REE in rock / PG / WPA (16 elements) | e.g. TREE rock 575 ppm; La 93 / 37 / 6 ppm | Arhouni et al. 2026, Table 2, Fig. 7 | verified |
| REE transfer factor to PG | La 58 %, Ce 64 %, Nd 59 %, Y 47 % (no additive) | Arhouni et al. 2026, Fig. 7c | verified |
| WPA impurity profiles (9 sources incl. Jorf Lasfar) | Cd 6–14 ppm in 25–30 % P2O5 acid | Kouzbour et al. 2022, J. Clean. Prod. (HAL hal-04859284), Table 1 | verified |
| Pretreatment DoE, 9 runs, 5 impurities | Cd, SO4, F, Cr, OM vs dose / T / time | Bounou et al. 2013, MATEC 5, 04039 (open access), Table 1 | verified |

## Decadmiation by co-crystallization

| Quantity | Value | Source | Status |
|---|---|---|---|
| Industrial CPA feed | 53.31 wt% P2O5, 39 mg/L Cd | Mahloub et al. 2026, Hydrometallurgy 246, 106905 (abstract) | verified |
| Non-optimised run | 94.67 % Cd removal, high sludge (>6 wt% solids) | Mahloub 2026 abstract | verified |
| Optimised run | 64.92 % removal at 80 °C, 1.14 wt% solids, 6 wt% sulfate; about 80 % less sludge | Mahloub 2026 abstract | verified |
| Mass balance closure | <8 % for P, S, Ca, Mg, Fe, Al, Cd; removed Cd goes to "Cd-enriched PG" | Mahloub 2026 abstract | verified |
| Full CCD table (about 30 runs) | — | Mahloub 2026 full text | **pending** |
| CCD on Cd vs P2O5, H2SO4, S/L, T | — | Bchitou et al. 1996, Phosphorus Sulfur Silicon, 10.1080/10426509608043477 | **pending** |
| Cd + F trapping in PG, DoE | — | Hajem et al. 2010, CLEAN 38:859, 10.1002/clen.200900284 | **pending** |

## Partition priors (main reactor, dihydrate)

| Element | Fraction to PG | Source | Status |
|---|---|---|---|
| Ra-226 | about 80 % | US EPA TENORM page; Rentería-Villalobos et al. 2010 (J. Hazard. Mater.) abstract | verified |
| U | about 10 % (up to 40 % in some reports) | Rentería-Villalobos 2010 abstract | verified |
| REE (total) | 55–66 % | Mining, Metallurgy & Exploration 39:161 (2022) abstract; Arhouni 2026 TF values agree | verified |
| Cd | up to 50 %; low single digits to 20 % typical in dihydrate | Khalil et al. 2025, Sustainability 17:8828 (quoted); calibrated here on Arhouni PG Cd | verified (range) |

## Related work (novelty positioning)

- Dash et al. 2025/2026, Canadian Metallurgical Quarterly, 10.1080/00084433.2025.2585230: ML for REE leaching from PG, after the gypsum is made. **Not** reactor-side, **not** Cd.
- Arhouni et al. 2026: additives shift Ra and REE partition. Single-factor experiments, no model, no optimisation.
- Mahloub et al. 2026: RSM / CCD on Cd removal vs sludge. Does not track REE, Ra or U, does not ask what the Cd-enriched PG can be used for, and has no ML.
- Bchitou et al. 1996: the same RSM approach 30 years earlier.
