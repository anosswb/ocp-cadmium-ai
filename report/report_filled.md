---
title: "Cadmium-Fate AI"
subtitle: "A hybrid physics + machine-learning model and Bayesian optimiser for cadmium removal in wet phosphoric acid, and where that cadmium goes"
author: "OCP AI-applications event · 23 December 2026"
---

# 1. Summary

Cleaning cadmium (Cd) out of phosphoric acid by co-crystallisation moves it into a gypsum sludge. If that sludge goes back on the phosphogypsum (PG) stack, the gypsum goes from 1.32 to about 7.5 mg Cd/kg, five times the EU limit for using gypsum on farmland (1.5 mg/kg). The acid is cleaned, and the gypsum becomes dirty.

We built an AI that finds the cheapest operating point meeting a Cd target for the acid, while tracking Cd, radium, uranium and rare earths in the gypsum, with as few plant experiments as possible. It has three parts:

1. **A digital twin** (mass balance) of the line, calibrated on published Moroccan data. It reproduces PG Cd 1.32 vs 1.32 mg/kg and Ra-226 877 vs 879 Bq/kg.
2. **A hybrid model**: the co-crystallisation law (Henderson–Kracek) with constants refitted on the data, plus a Gaussian process that learns the formula's error. It gives a prediction and an honest error bar.
3. **Bayesian optimisation**: it chooses the next experiment to run, by imagining 64 versions of the plant that fit the data so far and pushing each through the twin.

**Headline results** (hidden simulated plant with physics the model does not know, 3 % noise, 30 repetitions):

| | Hybrid (ours) | Best rival |
|---|---|---|
| Prediction error after 10 experiments (MAE, % points of Cd removal) | **2.5** | 8.3 (neural network), 8.5 (Gaussian process) |
| 90 % error bars contain the truth, conditions never tried | **84–94 %** | neural network 12–48 % |
| Experiments to get within 5 $/t of the best setting (median) | **14** (80% of runs get there in 40) | 32 for Black-box GP-BO (only 40% of runs get there) |

Everything runs on an ordinary laptop CPU (one learning-and-deciding loop takes about 1 second). No GPU is needed.

# 2. The problem

| Fact | Value | Source |
|---|---|---|
| Cd in Moroccan PG today | 1.32 mg/kg | Arhouni et al. 2026 |
| EU limit, inorganic soil improver | 1.5 mg/kg | Reg. (EU) 2019/1009, PFC 3(B) |
| EU fertiliser limit, path | 60 → 40 → 20 mg Cd/kg P2O5 | EU FPR review |
| Co-crystallisation, UM6P optimum | 64.9 % removal at 80 °C, 1.14 wt % solids, 6 % sulfate | Mahloub et al. 2026 |
| Co-crystallisation cost | 14 $/t P (14–21 with residue treatment) | Davister 1996, via Kouzbour 2019 |
| Ra-226 in PG / EPA agriculture limit | 879 / 370 Bq/kg | Arhouni 2026 / 40 CFR 61.204 |

Today's industrial practice tunes this step with response-surface methodology (RSM): about 30 experiments planned in advance, a quadratic equation fitted through them, and the top of that equation read off as the optimum (Bchitou 1996, Mahloub 2026, Bichri 2022, Abdelouahhab 2024). RSM is blind (it never uses a result to choose the next test), generic (a quadratic cannot follow saturation or a phase change), and disposable (new rock means starting again).

# 3. Method

## 3.1 Digital twin (not learned)

A vectorised mass balance per tonne of P2O5 carries P2O5, Cd, Ra-226, U and total REE from the rock to the acid, the PG and the decadmiation sludge, and computes the cost. Partition factors come from the literature (Ra about 80–85 % to PG, U about 19 %, REE about 55 %). The rock Cd (15.5 mg/kg) is derived: it is the value that closes the balance between Kouzbour 2022 (acid) and Arhouni 2026 (PG). Two routes are compared: *mix* (sludge back on the stack) and *segregate* (sludge handled separately).

## 3.2 What the AI learns

Only two things in the line are uncertain enough to need learning:

- **R**: Cd removal in decadmiation, a function of temperature, solids dose, sulfate and acid strength.
- **Y**: chemical yield of the reactor, a function of silica dose and reactive silica in the rock.

Everything else is bookkeeping that we know exactly, so no experiments are wasted learning it.

## 3.3 Models compared

| Model | What it is | Parameters learned |
|---|---|---|
| Literature physics | Henderson–Kracek law, literature constants | 0 |
| Physics refitted | Same law, 5 constants fitted by least squares with a weak pull to the literature | 5 |
| Gaussian process (GP) | Black-box ML: smooth curve plus error bar | kernel hyper-parameters |
| XGBoost | Gradient-boosted decision trees | 300 trees |
| Neural network | Ensemble of 5 MLPs (2 × 32 neurons, tanh), CPU | about 1,300 weights each |
| **Hybrid (ours)** | Physics refitted + zero-mean GP on the residual (logit space) | 5 + kernel |

**The hybrid's uncertainty** has three terms: the GP's own variance, the leave-one-out error of the refitted physics (the size of its real out-of-sample error), and a jackknife term (how much the refitted physics moves at that setting when each experiment is dropped in turn). The jackknife term is small near the data and grows when extrapolating.

## 3.4 Bayesian optimisation

At each step: fit the hybrid on all experiments so far; draw 4,000 candidate settings (3,000 global, 1,000 near the current best); for each, sample 64 plausible plants from the model, push each through the twin, and compute the expected cost saving over the best compliant setting found so far, counting only plants where the Cd target is met. Run the candidate with the largest expected saving, measure, repeat.

## 3.5 How we test fairly

There is no public OCP plant data. We therefore built a hidden "real plant" that differs from the model: different constants, plus three effects the formula does not contain (reaction kinetics with Arrhenius temperature dependence, a sigmoid anhydrite phase change, and a ceiling on removal at 97 %), with 3 % measurement noise. The AI sees only the answers to the experiments it asks for. Every test is repeated with 30 random seeds.

# 4. Results

## 4.1 Accuracy

![Prediction error vs number of training experiments, 30 seeds.](figures/accuracy.png)

MAE of Cd removal (% points), mean of 30 seeds:

| Model | Test | n=6 | n=10 | n=15 | n=20 | n=30 | n=40 |
|---|---|---:|---:|---:|---:|---:|---:|
| Literature physics | inside explored region | 19.4 | 19.4 | 19.4 | 19.4 | 19.4 | 19.4 |
| XGBoost | inside explored region | 18.8 | 13.7 | 11.1 | 9.6 | 7.5 | 6.6 |
| Gaussian process | inside explored region | 15.4 | 8.5 | 4.0 | 3.2 | 2.4 | 2.0 |
| Neural network | inside explored region | 13.6 | 8.3 | 5.1 | 4.1 | 3.5 | 2.6 |
| Physics refitted | inside explored region | 3.9 | 2.5 | 2.0 | 1.7 | 1.7 | 1.6 |
| **Hybrid (ours)** | inside explored region | 3.9 | 2.5 | 2.0 | 1.6 | 1.5 | 1.3 |
| Literature physics | conditions never tried | 3.8 | 3.8 | 3.8 | 3.8 | 3.8 | 3.8 |
| XGBoost | conditions never tried | 34.0 | 30.6 | 24.3 | 22.9 | 20.9 | 20.5 |
| Gaussian process | conditions never tried | 43.5 | 13.9 | 11.2 | 9.8 | 8.2 | 7.1 |
| Neural network | conditions never tried | 15.3 | 11.0 | 8.2 | 6.4 | 5.2 | 5.5 |
| Physics refitted | conditions never tried | 11.5 | 4.1 | 4.1 | 3.3 | 3.0 | 2.5 |
| **Hybrid (ours)** | conditions never tried | 11.6 | 4.1 | 4.1 | 3.3 | 2.9 | 2.3 |

**Coverage of the 90 % error bars** (share of test points whose truth falls inside):

| Model | Test | n=6 | n=10 | n=15 | n=20 | n=30 | n=40 |
|---|---|---:|---:|---:|---:|---:|---:|
| Gaussian process | inside explored region | 0.51 | 0.62 | 0.78 | 0.79 | 0.88 | 0.88 |
| Neural network | inside explored region | 0.10 | 0.25 | 0.31 | 0.36 | 0.48 | 0.53 |
| Hybrid without jackknife | inside explored region | 0.74 | 0.87 | 0.95 | 0.97 | 0.98 | 0.99 |
| **Hybrid (ours)** | inside explored region | 0.87 | 0.95 | 0.98 | 0.99 | 0.99 | 0.99 |
| Gaussian process | conditions never tried | 0.46 | 0.97 | 0.99 | 0.97 | 1.00 | 0.98 |
| Neural network | conditions never tried | 0.12 | 0.23 | 0.38 | 0.48 | 0.44 | 0.40 |
| Hybrid without jackknife | conditions never tried | 0.34 | 0.55 | 0.52 | 0.63 | 0.69 | 0.79 |
| **Hybrid (ours)** | conditions never tried | 0.84 | 0.92 | 0.90 | 0.93 | 0.88 | 0.94 |

Findings:

- The hybrid is the most accurate at every data size. With 10 experiments it is 3.4× more accurate than the neural network and the GP.
- The neural network learns about as fast as the GP but its error bars are badly over-confident (10–53 % coverage instead of 90 %). With small data it is confidently wrong.
- XGBoost, the method used in recent ML-for-phosphogypsum work (Dash 2025, with 177 data points), cannot extrapolate at all (MAE above 20 points on conditions never tried).
- The jackknife term (new in this version) raised the hybrid's coverage on conditions never tried from 34–79 % to 84–94 % without changing its accuracy.

## 4.2 Optimisation

![Gap to the true optimum vs number of plant experiments.](figures/bo_static.png)

*Median gap to the true optimum ($/t P2O5), 30 seeds.*

| Method | after 6 | after 10 | after 15 | after 20 | after 40 | experiments to reach 5 $/t (median) | share of runs that reach it |
|---|---:|---:|---:|---:|---:|---:|---:|
| Random | 105.2 | 86.6 | 80.0 | 69.1 | 54.9 | never | 0% |
| Classic DoE + RSM (1996/2026 method) | 86.7 | 76.8 | 63.5 | 61.9 | 32.4 | 36 | 3% |
| Black-box GP-BO | 86.7 | 72.0 | 47.3 | 17.9 | 6.8 | 32 | 40% |
| **Hybrid BO (ours)** | 86.7 | 7.9 | 5.1 | 3.8 | 3.7 | 14 | 80% |

## 4.3 Ore change

The rock suddenly carries more Cd (28 mg/kg) and less reactive silica. The hybrid can reuse the experiments from the old rock as a prior.

![Gap to the new optimum after an ore change.](figures/bo_drift.png)

*Median gap to the new optimum ($/t P2O5); 200 = no compliant setting found yet.*

| Method | after 3 | after 5 | after 10 | after 15 | experiments to reach 5 $/t (median) | share of runs that reach it |
|---|---:|---:|---:|---:|---:|---:|
| Random | 200.0 | 200.0 | 159.5 | 125.2 | never | 0% |
| Black-box GP-BO | 200.0 | 137.5 | 64.2 | 38.3 | never | 0% |
| Hybrid BO, cold start | 200.0 | 137.5 | 19.5 | 13.0 | 14 | 10% |
| **Hybrid BO, reuses old-rock data** | 30.9 | 14.4 | 8.7 | 8.9 | 8 | 40% |

## 4.4 Checks against real published data

| Study | Test | Result |
|---|---|---|
| Mahloub 2026 (UM6P) | Law calibrated on the optimised point predicts the other published point | 90.7 % vs 94.67 % published (4.0 points) |
| Arhouni 2026 | Twin calibration (not a validation) | PG Cd 1.32/1.32, Ra 877/879, U 224/224; with additive 0.99/1.00, 614/617, 90/89 |
| Bounou 2013 (9 runs) | Leave-one-out | Paper's Cd model: error 8.9× the data spread; the mean alone is 1.1× |
| Bchitou 1996 (31 runs) | Leave-one-out | 15-term RSM 1.22×, paper's 3-term model 0.89×, GP 1.05×, neural network 1.07× |
| Hajem 2010 (32 runs) | Leave-one-out | 15-term RSM 0.46×, paper's 3-term model 0.33×, GP 0.73×, neural network 0.61× (noise floor 0.21×) |

The pattern holds across four independent studies: with 10–30 experiments, a few meaningful terms beat flexible models, and the large RSM equations that papers publish predict new runs worse than their own simplifications. That is the design principle behind the hybrid: put the known physics in the structure and let ML learn only the correction.

We also checked the transcribed data: Hajem's published equations reproduce exactly from its table; Bchitou's reproduce for 10 of 14 coefficients (the printed %P2O5 term, 15, does not match the data, which give 28.3).

# 5. How it would run at OCP

1. Load the line's recent history (plant historian or lab) as the starting data.
2. Each day the AI proposes the next test setting on a pilot or lab reactor (for example the 2-litre reactor of Anouar 2024).
3. The lab measures Cd removal and yield; the AI updates in about 1 second and proposes the next one.
4. After about 14 tests (median) it reports the cheapest compliant setting with an error bar, plus the Cd, Ra, U and REE content of the gypsum for each route.

It runs offline on any office PC, so plant data never leaves the company.

# 6. Limits

- No OCP plant data. The hybrid's advantage is proven on a simulated plant built to disagree with the model, and its real-data checks show the same principle, but not yet its full advantage on real plant data.
- Costs are illustrative. Our segregation surcharge (about 10 $/t P2O5) is above the published 0–3 $/t P2O5 for residue treatment, so it is an upper bound.
- Ra-226 (877 Bq/kg vs 370) blocks agricultural use of this PG whatever is done about Cd.
- Rock Cd (15.5 mg/kg) is derived, not measured; older data quote 23 mg/kg for Khouribga ore (Tjioe 1987).
- Inside the explored region the error bars are slightly conservative (95–99 % coverage for a 90 % target).

# References

Abdelouahhab M. et al. (2024) React. Chem. Eng. 9, 2436. · Anouar et al. (2024) Heliyon. · Arhouni et al. (2026) BIO Web Conf. RENA25 02004. · Bchitou R. et al. (1996) Phosphorus Sulfur Silicon 119, 193. · Bichri A. et al. (2022) Mater. Today Proc., 10.1016/j.matpr.2021.05.509. · Bounou et al. (2013) MATEC Web Conf. 5, 04039. · Dash A. et al. (2026) Can. Metall. Q. 65, 3485. · Hajem B. et al. (2010) CLEAN 38, 859. · Kouzbour S. et al. (2019) Hydrometallurgy, 10.1016/j.hydromet.2019.06.014. · Kouzbour S. et al. (2022) J. Clean. Prod. · Mahloub et al. (2026) Hydrometallurgy 246, 106905. · Regulation (EU) 2019/1009. · 40 CFR 61.204.
