# Live demo: click-by-click (about 4 minutes)

Before the talk, check the engine (15 s, every line must say PASS), then start the app (works offline):

```bash
source .venv/bin/activate
python scripts/check_engine.py
streamlit run app/app.py
```

Open http://localhost:8501. Press **New campaign** once before going on stage so the first wait (about 9 s) is already done.

1. **Plant twin (60 s).** Defaults are UM6P's published optimum. Point at the readout strip: acid Cd 17.7 meets the target of 20, but gypsum Cd 7.51 is 5× the EU farm limit. Say: "The cadmium was moved, not removed." Click *Kept separate* under "Where the Cd sludge goes": gypsum drops to 1.32 for about +10 $ per tonne of P2O5. Show the Sankey change.
2. **AI optimiser (90 s).** Press **New campaign**, then **AI: run 5 more** twice. Point at the black **NEXT RUN** ticket and read *Why this one?* out loud. Switch on **Reveal the hidden real plant**: the AI's orange curve sits on the dotted truth. Switch on **Compare with classic RSM** to show where 30 planned runs land.
3. **Trade-off map (30 s).** Every possible setting. The blue line (sludge onto the stack) is cheaper, but its gypsum is dirty; the price of clean gypsum is the gap between the lines.
4. **Model lab (45 s).** Training experiments set to 10: hybrid and refitted formula are the most accurate; switch *Test on* to *conditions never tried*: GP and neural network bars stay over-confident, the hybrid stays honest.
5. **Evidence (15 s).** The 30-repetition benchmark and the real-data table, for questions.

If something breaks: screenshots of every tab are in `docs/screens/` (plant_twin.png, ai_optimiser.png, tradeoff_map.png, model_lab.png, evidence.png).
