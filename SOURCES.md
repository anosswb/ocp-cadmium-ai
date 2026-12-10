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
| CCD on Cd left in acid vs %P2O5, %H2SO4, L/S, T (31 runs) | Cd 40–320 ppm from 10 000 ppm spiked feed (>96.8 % removal in every run); values in 40-ppm steps | Bchitou et al. 1996, Phosphorus Sulfur Silicon 119:193, Table II; in `literature.BCHITOU_1996` | verified (10 of 14 published coefficients reproduce; %P2O5 term printed 15, data give 28.3) |
| Bchitou optimum | 20–25 % P2O5, 24.5 % H2SO4, 75–80 °C, Cd 80 ppm; authors warn it does not transfer to industrial Cd levels (100–500 ppm) | Bchitou 1996, p. 198 | verified |
| Cd + F trapping in PG with CaCO3, CCD (32 runs) | Cd in released solution 0.011–0.93 mg/L; optimum 40 kg CaCO3/t PG, 98 % Cd and 97 % F retained | Hajem et al. 2010, CLEAN 38:859, Tables 2, 3, 6; in `literature.HAJEM_2010` | verified (published equations reproduce exactly) |
| Cost of co-crystallisation decadmiation | 14 $/t P without residue treatment, 14–21 $/t P with it (≈ 6.1 and 6.1–9.2 $/t P2O5); precipitation 69, solvent extraction 73, ion exchange 69 $/t P | Davister 1996, quoted in Kouzbour et al. 2019, Hydrometallurgy, Table 19 | verified (secondary) |
| Khouribga ore / acid / gypsum Cd | 23 mg/kg / 19 mg/L (29 % P2O5) / 2–3 mg/kg | Tjioe 1987, quoted in Kouzbour 2019, Table 1 | verified (old, secondary) |

## Partition priors (main reactor, dihydrate)

| Element | Fraction to PG | Source | Status |
|---|---|---|---|
| Ra-226 | about 80 % | US EPA TENORM page; Rentería-Villalobos et al. 2010 (J. Hazard. Mater.) abstract | verified |
| U | about 10 % (up to 40 % in some reports) | Rentería-Villalobos 2010 abstract | verified |
| REE (total) | 55–66 % | Mining, Metallurgy & Exploration 39:161 (2022) abstract; Arhouni 2026 TF values agree | verified |
| Cd | up to 50 %; low single digits to 20 % typical in dihydrate | Khalil et al. 2025, Sustainability 17:8828 (quoted); calibrated here on Arhouni PG Cd | verified (range) |

## Context update, December 2026 (regulation, OCP, related methods)

| Fact | Value | Source | Status |
|---|---|---|---|
| France: Cd limit in phosphate fertilisers | 60 mg Cd/kg P2O5 from 1 Jan 2027 (was 90), 40 from 1 Jan 2028, 20 from 1 Jan 2030 | Décret n° 2026-919 and two arrêtés of 18 Sept 2026 (JO 2 Oct 2026), summarised by service-public.gouv.fr, actualité A19091, 14 Oct 2026 | verified (official summary) |
| France: Cd brought by mineral fertilisers | max 3 g Cd per ha per year from 2027; ANSES recommends 2 g and 20 mg/kg P2O5 | same texts, service-public.gouv.fr A19091 | verified (official summary) |
| OCP Nutricrops low-Cd label | fertilisers for Europe < 20 mg Cd/kg P2O5 since 1 Jan 2025 (EU "low cadmium" label); goal: all products worldwide by end 2025 | LesEco.ma, 26 Jun 2025; La Vérité, 27 Jun 2025 | verified (press) |
| Jorf Lasfar phosphogypsum | about 32 Mt PG per year, about 5 t PG per t acid; 190 M€ land storage of 22 Mt on 115 ha replacing sea discharge, IFC loan about 95 M€, works to end April 2027; reuse pilots in agriculture, roads, desertification | MCG24, 9 Jun 2026 | verified (press) |
| Cd sent to the gypsum at Jorf Lasfar | 32 Mt × gypsum Cd (mg/kg) = tonnes of Cd a year, e.g. 32 × 1.32 ≈ 42 t | computed in the app (Value tab) from the two lines above and Arhouni 2026 | derived |
| Moroccan PG road material | Ra-226 up to 970 Bq/kg in raw PG; radiological and leaching assessment of a PG-based road | Meskini et al. 2023, J. Environ. Manage., 10.1016/j.jenvman.2023.118597 | verified (abstract) |
| PG purification, Moroccan team | staged purification of PG by pH-dependent separation, CSD recovered at pH 3.5 | Chanouri et al. 2024, Environ. Sci. Pollut. Res., 10.1007/s11356-023-26199-8 | verified (abstract) |
| Cd-rich purification sludge as a resource | Tunisian phosphoric-acid purification sludge rich in Cd and REE; selective Cd recovery from its leachates | Salem et al. 2018, Waste Manag., 10.1016/j.wasman.2018.10.040; Salem et al. 2024, Environ. Sci. Pollut. Res., 10.1007/s11356-024-35150-4 | verified (abstract) |
| Other decadmiation route | strongly acidic cation-exchange resins for Cd removal from wet phosphoric acid | Ryszko et al. 2026, Environ. Sci. Pollut. Res., 10.1007/s11356-025-37327-x | verified (abstract) |

### Same family of methods (hybrid models + Bayesian optimisation), 2026

- Cramer et al. 2026, *Bayesian Optimization of Partially Known Systems using Hybrid Models*, arXiv 2603.11199: known mass-balance equations + a GP for the unknown part; converges in far fewer iterations than standard BO on a distillation case. Same idea as our hybrid, on a different process.
- Dong, Zagórowska, Mercangöz 2026, *Bayesian Optimization of a Multi-Product Chemical Reactor Using Composite Models and Partial Physics Knowledge*, arXiv 2606.08611: GPs predict physical outputs and profit is computed from prices, so prices can change without retraining. Same composite design as our cost model (prices are set in the toolbar, no retraining).
- Desimpel et al. 2026, *Bayesian optimization for chemical reactions*, Chem. Soc. Rev., 10.1039/d5cs00962f: review of BO in chemistry.
- None of these touch phosphoric acid, cadmium or phosphogypsum: the application to OCP's decadmiation and gypsum reuse is, as far as we found, new.

## Related work (novelty positioning)

- Dash et al. 2025/2026, Canadian Metallurgical Quarterly, 10.1080/00084433.2025.2585230: ML for REE leaching from PG, after the gypsum is made. **Not** reactor-side, **not** Cd.
- Arhouni et al. 2026: additives shift Ra and REE partition. Single-factor experiments, no model, no optimisation.
- Mahloub et al. 2026: RSM / CCD on Cd removal vs sludge. Does not track REE, Ra or U, does not ask what the Cd-enriched PG can be used for, and has no ML.
- Bchitou et al. 1996: the same RSM approach 30 years earlier. Leave-one-out on its own 31 runs: the 15-term model predicts worse than the mean (nRMSE 1.22); the authors' 3-term simplification does best (0.89).
- Hajem et al. 2010: RSM for locking Cd into PG with CaCO3 (a fix for Cd-enriched gypsum). LOO: 15-term model 0.46, the 3-term simplification 0.33, GP 0.73, neural network 0.61; the replicate noise floor is 0.21.
- Bichri et al. 2022, Mater. Today Proc. (OCP Jorf Lasfar): 6 months of plant data, RSM + desirability on P2O5 losses, yield 95.45 % (+1.47 %). Shows OCP has plant historian data and already uses RSM.
- Abdelouahhab et al. 2024, React. Chem. Eng. 9:2436 (UM6P): factorial + Box–Behnken on filterability vs free H2SO4 (2.4–5.8 %), solids (32–37 %), P2O5 (28–32 %).
- Dash et al. 2025/2026: random forest and XGBoost need 177 literature data points to reach test R² 0.86–0.89. We work with 10–40 experiments that the AI chooses itself.
- Kouzbour et al. 2019 review: co-crystallisation is "one of the most promising" Cd-removal methods and the cheapest (20–30 % of acid operating cost vs 75–100 % for others).
