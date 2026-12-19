# Live demo: click-by-click (about 4 minutes)

Before the talk, check the engine (15 s, every line must say PASS), then start the app (works offline):

```bash
source .venv/bin/activate
python scripts/check_engine.py
streamlit run app/app.py
```

Open http://localhost:8501. Press **New campaign** once before going on stage so the first wait (about 9 s) is already done.

1. **Plant twin (60 s): the problem.** Manual mode, set at UM6P's published optimum. Acid Cd 17.7 meets the target of 20, but gypsum Cd 7.51 is 5× the EU farm limit. Say: "The cadmium was moved, not removed." Click *Kept separate*: gypsum Cd drops to 1.32 for +9.7 $ per t P2O5. Then point at **Can this gypsum be reused?**: Cd is fixable, radium is not (best possible 598 vs 370). Say: "For this rock, no process setting makes the gypsum farm-grade. That is a rock decision, not a settings decision, and we know it before spending anything." Optional: press **Best setting**. The app sets the cheapest setting that meets the acid target and fixes the gypsum Cd in one click, then says plainly that radium stays at 598 with this rock. Use the **Show the result on** switch to compare Textbook formula and Real plant: the textbook’s own best setting gives about 43 mg/kg on the real plant, which is why the AI is needed. “Open this setting in the Plant twin” on the AI tab switches it to Real plant, so the numbers match the AI. With a low-radium rock (Custom rock, Ra-226 500) the same button makes every limit pass, and each **Fix it** button under the reuse card fixes one destination.
2. **Still on Plant twin (15 s).** Press **Cheapest setting for 20 mg/kg**: the knobs move to what the textbook formula says. Say: "This is how it is done by hand today. Now let's see what the real plant gives with it."
3. **AI optimiser (90 s): the AI's job.** The red line on top: set by the formula, the real plant gives about 28 mg/kg, over the target. Press **New campaign**, then **AI: run 5 more** three times. Read the readouts: acid Cd meets the target, cost within a few $ of the hidden best, in about 21 tests (a classic plan needs 30+). Point at **Recommended setpoints**: "This is what goes to the plant", and the download button. Then the **NEXT RUN** ticket and *Why this one?*. Switch on **Reveal the real plant**: the AI's orange curve sits on the dotted truth.
4. **Target cost (20 s).** "Going from 60 to 20 costs about +22 $ per tonne with clean gypsum. This is how management picks the target."
5. **Value (30 s): what OCP earns.** With the campaign from step 3 (run it to 20+ tests), the tab compares the formula setting (about 121 $/t, and it still misses the target) with the AI (about 102 $/t, meets it): about 19 $ saved per tonne of P2O5. One 1,200 t/day line on low-Cd duty: about 7.6 M$ a year on chemistry, plus 44 fewer plant tests a year. Say: "These are simulation numbers and a floor; a pilot on one line confirms them." Download the estimate for the client.
6. **When to stop (20 s).** Under the next test, the box says Continue / Almost / Stop: it stops when the next test would earn less than it costs (tonnes per day, days per year and test cost are editable), 3 times in a row.
7. **Evidence (15 s).** The 30-repetition benchmark and the real-data table, for questions.

Optional, if asked "what about a new ore?": pick *New ore* in the rock menu and, in the AI optimiser, *Reuse old rock*. The AI starts from the 20 Khouribga tests and needs 2 starting tests instead of 6. It helps most in the first 10 tests.

If something breaks: screenshots of every tab are in `docs/screens/` (plant_twin.png, ai_optimiser.png, target_cost.png, value.png, model_lab.png, evidence.png).
