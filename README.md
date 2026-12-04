# Cadmium-Fate AI

**Cleaning cadmium out of phosphoric acid moves it into phosphogypsum. This project builds a hybrid physics + ML model of where the cadmium goes, and uses Bayesian optimisation to find the cheapest compliant operating point in the fewest plant experiments.**

Built for the OCP AI-applications event (23 December 2026).

## The problem in four facts (all sourced, see `SOURCES.md`)

1. **Today's gypsum is close to the line.** Moroccan phosphogypsum holds **1.32 mg Cd/kg** (Arhouni et al. 2026). The EU limit for inorganic soil improvers is **1.5 mg/kg** (Reg. 2019/1009, PFC 3(B)).
2. **The acid must get cleaner.** The EU fertiliser limit is 60 mg Cd/kg P2O5, on a path to 20. Moroccan acid carries about 40–50 mg/kg P2O5.
3. **Decadmiation by co-crystallisation pushes Cd into gypsum.** UM6P's December 2026 study (Mahloub et al., *Hydrometallurgy* 246) optimises removal against sludge with response-surface methodology. It does not track REE, Ra or U, and it does not ask what the Cd-enriched gypsum can still be used for.
4. **Mixing that sludge back into the gypsum gives about 7.5 mg Cd/kg, 5× the soil-improver limit.** The cadmium is moved, not removed. Segregating the sludge instead costs about 10 $/t P2O5 more at UM6P's optimum.

## What the AI does

| Part | Role |
|---|---|
| Digital twin (`src/ocpcd/simulator.py`) | Mass balance of Cd, Ra-226, U, REE and P2O5 from rock to acid, gypsum and sludge. Calibrated on Moroccan data. |
| Hybrid surrogate (`src/ocpcd/models.py`) | Physics equation (Henderson–Kracek co-crystallisation) with refitted constants, plus a Gaussian process on the residual. Gives calibrated uncertainty. |
| Composite Bayesian optimisation (`src/ocpcd/bo.py`) | Monte Carlo through the known mass balance. Picks the next plant experiment to cut cost while meeting the Cd target. |
| Demo (`app/app.py`) | Streamlit app with four tabs: line twin, live AI campaign, trade-off map, evidence. |

## Results

See `report/` and `results/`. Headline numbers:

**Accuracy (30 seeds, hidden "real plant" with structural mismatch and 3 % noise).** Mean absolute error (MAE) of Cd removal, in % points:

| Model | MAE after 10 experiments | MAE after 40 experiments |
|---|---|---|
| Hybrid | 2.5 | 1.25 |
| Gaussian process | 8.5 | 2.0 |
| XGBoost | 13.7 | 6.6 |
| Literature physics, no learning | 19.4 | 19.4 |

The hybrid's 90 % intervals cover 87–99 % of cases inside the explored region.

**Optimisation (30 seeds).** See `results/bo_summary.md`.

**Real published data:**
- Fitted on UM6P's optimised point, the one-constant physics law predicts their other published point within **4.0 points**.
- On Bounou 2013 (9 runs), the paper's Cd model (in-sample R² 0.86) does worse than a constant when tested leave-one-out. Small designs of experiments do not generalise without a physical prior.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/app.py                 # demo
python scripts/validate_real.py          # real-data checks (seconds)
python scripts/bench_accuracy.py         # accuracy benchmark (~4 min)
python scripts/bench_bo.py               # optimisation benchmark (~40 min on 4 cores)
python scripts/summarize.py              # tables + figures
```

## Honest limits

- No OCP plant data. The "real plant" is simulated, with constants and physics the model does not know. The method is built to take plant data the day it exists.
- The cost figures are illustrative, and you can change them in `PlantParams`.
- Rock Cd (15.5 mg/kg) is derived, not measured: it is the value that makes two published Moroccan measurements balance.
- When the hybrid extrapolates to conditions it never saw, its intervals are too narrow (coverage 0.34–0.79).
