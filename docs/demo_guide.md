# Live demo: click-by-click (about 4 minutes)

Before the talk, check the engine (15 s, every line must say PASS), then start the app (works offline):

```bash
source .venv/bin/activate
python scripts/check_engine.py
streamlit run app/app.py
```

Open http://localhost:8501. Press **New campaign** once before going on stage so the first wait (about 9 s) is already done.

1. **Plant twin (60 s): the problem.** Manual mode, set at UM6P's published optimum. Acid Cd 17.7 meets the target of 20, but gypsum Cd 7.51 is 5× the EU farm limit. Say: "The cadmium was moved, not removed." Click *Kept separate*: gypsum Cd drops to 1.32 for +9.7 $ per t P2O5. Then point at **Can this gypsum be reused?**: Cd is fixable, radium is not (best possible 598 vs 370). Say: "For this rock, no process setting makes the gypsum farm-grade. That is a rock decision, not a settings decision, and we know it before spending anything."
2. **Still on Plant twin (15 s).** Press **Cheapest setting for 20 mg/kg**: the knobs move to what the textbook formula says. Say: "This is how it is done by hand today. Now let's see what the real plant gives with it."
3. **AI optimiser (90 s): the AI's job.** The red line on top: set by the formula, the real plant gives about 28 mg/kg, over the target. Press **New campaign**, then **AI: run 5 more** twice. Read the readouts: acid Cd meets the target, cost within a few $ of the hidden best, in about 16 tests (a classic plan needs 30+). Point at **Recommended setpoints**: "This is what goes to the plant", and the download button. Then the **NEXT RUN** ticket and *Why this one?*. Switch on **Reveal the real plant**: the AI's orange curve sits on the dotted truth.
4. **Target cost (20 s).** "Going from 60 to 20 costs about +22 $ per tonne with clean gypsum. This is how management picks the target."
5. **Model lab (30 s).** Training experiments 10: hybrid error about 2 points, error bars honest (about 90 %); the GP and neural network are over-confident.
6. **Evidence (15 s).** The 30-repetition benchmark and the real-data table, for questions.

If something breaks: screenshots of every tab are in `docs/screens/` (plant_twin.png, ai_optimiser.png, target_cost.png, model_lab.png, evidence.png).
