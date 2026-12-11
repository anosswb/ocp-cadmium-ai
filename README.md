# Cadmium-Fate AI

**Cleaning cadmium out of phosphoric acid moves it into phosphogypsum. This project builds a hybrid physics + ML model of where the cadmium goes, and uses Bayesian optimisation to find the cheapest compliant operating point in the fewest plant experiments.**

Built for the OCP AI-applications event (23 December 2026).

## The problem in four facts (all sourced, see `SOURCES.md`)

1. **Today's gypsum is close to the line.** Moroccan phosphogypsum holds **1.32 mg Cd/kg** (Arhouni et al. 2026). The EU limit for inorganic soil improvers is **1.5 mg/kg** (Reg. 2019/1009, PFC 3(B)).
2. **The acid must get cleaner.** The EU fertiliser limit is 60 mg Cd/kg P2O5, on a path to 20. Moroccan acid carries about 40–50 mg/kg P2O5.
3. **Decadmiation by co-crystallisation pushes Cd into gypsum.** UM6P's December 2026 study (Mahloub et al., *Hydrometallurgy* 246) optimises removal against sludge with response-surface methodology. It does not track REE, Ra or U, and it does not ask what the Cd-enriched gypsum can still be used for.
4. **Mixing that sludge back into the gypsum gives about 7.5 mg Cd/kg, 5× the soil-improver limit.** The cadmium is moved, not removed. Segregating the sludge instead costs about 10 $/t P2O5 more at UM6P's optimum.

**Context update (December 2026, see `SOURCES.md`).** France lowers its limit to 60 mg Cd/kg P2O5 in 2027, 40 in 2028 and 20 in 2030, with at most 3 g Cd/ha/yr. OCP Nutricrops already sells fertilisers under 20 mg since 2025. Jorf Lasfar (~32 Mt phosphogypsum a year) is moving from sea discharge to land storage and reuse. So the question is the cost per tonne, robustness when the rock or limit changes, and where the removed Cd goes.

## Presentation

- French deck: source in `slides/project_fr/` (20 slides with speaker notes), talk script `report/talk_script_fr.md`, Q&A `report/qa_prep_fr.md`. French charts: `python scripts/figures_fr.py` → `report/figures/fr/`.
- English deck: `slides/project/`, `report/talk_script.md`, `report/qa_prep.md`.

## What the AI does

| Part | Role |
|---|---|
| Digital twin (`src/ocpcd/simulator.py`) | Mass balance of Cd, Ra-226, U, REE and P2O5 from rock to acid, gypsum and sludge. Calibrated on Moroccan data. |
| Hybrid surrogate (`src/ocpcd/models.py`) | Physics equation (Henderson–Kracek co-crystallisation) with refitted constants, plus a Gaussian process on the residual. Gives calibrated uncertainty. |
| Composite Bayesian optimisation (`src/ocpcd/bo.py`) | Monte Carlo through the known mass balance. Picks the next plant experiment to cut cost while meeting the Cd target. |
| Demo (`app/app.py`) | Streamlit dashboard in French by default, with an FR / EN switch in the toolbar. Six tabs: plant twin (Cd Sankey, cost breakdown, gypsum reuse verdict), live AI optimiser (the AI picks each experiment, explains why, and hands over a setpoint sheet; can reuse old-rock tests for a new ore), targets & deadlines (cost at each French limit 60 / 40 / 20 mg, and Cd per hectare from fertiliser and gypsum against the 3 g/ha cap), value (what OCP saves per tonne and per year, with a downloadable estimate), model lab (train all 6 models live), evidence. Rock, acid target and prices are set in the toolbar under the header. Click-by-click guide: `docs/demo_guide.md`. IBM Plex fonts are bundled (works offline); if XGBoost cannot load on a Mac, the app falls back to scikit-learn gradient-boosted trees. |
| Client pages (`docs/pages/`) | `business_case.html`: value calculator and business case for OCP (sourced facts, scenarios, pilot plan, risks). `guide_en_ar.html`: every tool explained in English and Arabic, chapter 1 easy, chapter 2 technical. Open in any browser, no server needed. |

## Results

See `report/` and `results/`. Headline numbers:

**Accuracy (30 seeds, hidden "real plant" with structural mismatch and 3 % noise).** Mean absolute error (MAE) of Cd removal, in % points:

| Model | MAE after 10 experiments | MAE after 40 experiments |
|---|---|---|
| Hybrid | 2.5 | 1.25 |
| Gaussian process | 8.5 | 2.0 |
| Neural network (ensemble of 5 MLPs, CPU) | 8.3 | 2.6 |
| XGBoost | 13.7 | 6.6 |
| Literature physics, no learning | 19.4 | 19.4 |

**Honest uncertainty.** The hybrid's 90 % intervals contain the truth 87–99 % of the time inside the explored region and 84–94 % on conditions never tried (a jackknife term on the physics fixed earlier over-confidence of 34–79 %). The neural network's intervals contain the truth only 10–53 % of the time: confident and wrong with small data.

**Optimisation (30 seeds).** Median number of plant experiments to get within 5 $/t P2O5 of the true optimum: **hybrid BO 14** (80 % of runs get there within 40), black-box GP-BO 31.5 (40 %), classic DoE + RSM 36 (3 %), random never. After an ore change, reusing the old rock's experiments gets there in a median of 8. Details in `results/bo_summary.md`.

**Real published data:**
- Fitted on UM6P's optimised point, the one-constant physics law predicts their other published point within **4.0 points**.
- On Bounou 2013 (9 runs), the paper's Cd model (in-sample R² 0.86) does worse than a constant when tested leave-one-out. Small designs of experiments do not generalise without a physical prior.
- Leave-one-out on Bchitou 1996 (31 runs) and Hajem 2010 (32 runs): in both, the papers' 15-term RSM loses to their own 3-term simplification, and the GP and the neural network lose too. With 10–30 runs, a few meaningful terms beat flexible models; that is the design principle of the hybrid.
- Cost anchor: co-crystallisation decadmiation costs 14 $/t P, or 14–21 $/t P with residue treatment (Davister 1996, via Kouzbour 2019). Our segregation surcharge (about 10 $/t P2O5) is higher than that range: treat it as an upper bound.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/app.py                 # demo
python scripts/validate_real.py          # real-data checks (seconds)
python scripts/bench_accuracy.py         # accuracy benchmark (~1 min on 4 cores)
python scripts/bench_bo.py               # optimisation benchmark (~40 min on 4 cores)
python scripts/summarize.py              # tables + figures
```

## Honest limits

- No OCP plant data. The "real plant" is simulated, with constants and physics the model does not know. The method is built to take plant data the day it exists.
- The cost figures are illustrative, and you can change them in `PlantParams`.
- Rock Cd (15.5 mg/kg) is derived, not measured: it is the value that makes two published Moroccan measurements balance.
- On real published data (Bchitou, Hajem) no model clearly beats the papers' simplest one. The data are coarse (Bchitou reads in 40-ppm steps) or noisy (Hajem's replicates spread by 45 %). The hybrid's advantage is shown on the simulated plant, not yet on real plant data.
