# Prompt to paste into Gemini

Copy everything between the lines.

---

You are a patient teacher. I am a student with zero chemistry background. I built a software project for an OCP competition (OCP is Morocco's phosphate and fertilizer company) and I need to truly understand the industrial process behind it, so I can explain it to a jury. Explain it to me like I'm 15, with everyday analogies (cooking, coffee, filters, sponges), short paragraphs, and no formulas unless I ask. After each part, ask me one quick question to check I understood, and wait for my answer before going on.

Here are all the facts. Use only these, and tell me if anything looks wrong.

**1. What OCP makes**
- OCP mines phosphate rock in Morocco (for example at Khouribga). The useful part of the rock is phosphorus, counted as "P2O5". The rock is about 30 % P2O5.
- Plants need phosphorus to grow, so it becomes fertilizer. First the rock is turned into phosphoric acid, a liquid. The acid is then sold or made into fertilizer.
- Results are counted "per tonne of P2O5": per tonne of the useful stuff produced.

**2. The problem: dirt inside the rock**
- The rock also contains small amounts of unwanted things:
  - Cadmium (Cd): a toxic metal. If it goes into fertilizer it builds up in fields and food.
  - Radium-226: natural radioactivity.
- Khouribga rock has about 15.5 mg Cd per kg of rock and 1032 Bq/kg of radium (Bq = a unit of radioactivity).
- Europe limits cadmium in fertilizer:
  - The legal limit today is 60 mg Cd per kg of P2O5.
  - Lower values (40, then 20) are discussed, and some buyers already ask for 20 or less.
  - OCP sells a "low-Cd" grade.
  - Europe is about a quarter of OCP's revenue, so this matters for money.

**3. Step 1 of the plant: the reactor (dissolving the rock)**
- Ground rock is mixed with sulfuric acid in big tanks at about 80 °C.
- Out come two things:
  - phosphoric acid (the liquid we keep)
  - gypsum (a solid, like wet white sand, also called phosphogypsum)
- A big filter separates them, like coffee from the coffee grounds. This filter is "where they separate".
- For every tonne of P2O5, about 5 tonnes of gypsum are made. Most of it is piled on huge "stacks" (mountains of gypsum).
- Cadmium splits at this step: about 88 % goes into the acid and about 12 % stays in the gypsum.
- Radium mostly stays in the gypsum: the gypsum keeps about 85 % of the rock's radium level, about 877 Bq/kg.

**4. Step 2: making the acid stronger**
- The acid from the filter is weak. It is heated to boil off water until it is about 52–54 % P2O5 ("concentrated acid").
- With Khouribga rock, this acid has about 50 mg Cd per kg of P2O5, so it is over a 20 target.

**5. Step 3: cleaning the cadmium out of the acid ("decadmiation")**
- In the strong acid, the plant makes tiny calcium sulfate crystals grow.
- While they grow, cadmium gets trapped inside them, like dust caught in a snowball rolling through snow.
- A filter then removes the crystals, together with the cadmium they trapped. This removed solid is the "cadmium sludge".
- The acid that comes out is cleaner.
- A Moroccan research team (UM6P, 2026) found a good recipe that removes about 65 % of the cadmium: 80 °C, 1.14 % crystals, 6 % free sulfate, acid at 53.3 % P2O5.

**6. Step 4: where the cadmium sludge goes (a choice)**
- Option A, "onto the stack": mix the sludge into the gypsum pile. It is cheap, but the cadmium has only been moved from the acid to the gypsum, not removed. The gypsum then has much more cadmium.
- Option B, "kept separate": store the sludge on its own as hazardous waste. It costs money for disposal, but the gypsum stays clean.

**7. Can the gypsum be reused instead of piled up?**
- Farms can use gypsum to improve soil if it is clean enough:
  - EU limit: 1.5 mg Cd per kg of gypsum
  - US EPA limit: 370 Bq/kg of radium
- Roads and buildings: radium about 370 Bq/kg (a guideline).
- Otherwise it stays on the stack.
- With Khouribga rock, cadmium in gypsum can be brought under 1.5, but radium cannot go below about 598 even at the best setting. So the gypsum can't be farm-grade without a different rock or an extra radium removal step. That is a rock problem, not a settings problem.

**8. The six knobs (settings) an operator can turn**

| Knob | Range | What it does |
|---|---|---|
| Temperature | 60–95 °C | Temperature of the cleaning step. There is a best value (around 80 °C in the books). Too hot or too cold traps less cadmium, and heating costs money. |
| Crystals grown | 0.3–7 % of the acid's weight | How many trapping crystals you grow. More crystals trap more cadmium, but the crystals carry some acid away with them, so you lose product. This is the main knob. |
| Free sulfate | 2–7 % | Extra sulfuric acid left in the acid. It feeds the crystals and helps them trap cadmium. |
| Acid strength | 48–54 % P2O5 | How concentrated the acid is during cleaning. Stronger acid tends to trap cadmium better and makes less sludge. |
| Silica added | 0–6 kg per tonne of P2O5 | Added in the first reactor, not the cleaning step. A little silica helps the rock dissolve and the gypsum filter, so more phosphorus is recovered. Best near 3.6 kg/t; too much hurts. The best amount changes with the rock's own silica. |
| Fly ash added | 0–150 kg per tonne of P2O5 | A cheap powder (ash from power stations) added in the reactor. It keeps some radium and some cadmium out of the gypsum, making the gypsum cleaner. The cadmium it keeps out goes into the acid instead, so the cleaning step has a bit more work. |

The seventh choice is the sludge route: onto the stack or kept separate.

**9. What the screen shows**
- Cd entering the acid: cadmium before cleaning, in mg per kg of P2O5.
- Acid target: the goal for the cleaned acid (20 = low-Cd grade, 60 = EU limit today).
- Removal needed: the % of cadmium the cleaning step must remove to reach the target.
- Cd left in the acid: after cleaning. It must be at or under the target.
- Cd in the gypsum (mg/kg): compared with the farm limit 1.5.
- Radium-226 in the gypsum (Bq/kg): compared with 370.
- Cost of the setting ($ per tonne of P2O5). It only counts what the knobs change:
  - phosphorus lost in the reactor
  - phosphorus lost with the cadmium sludge
  - heating
  - silica and fly ash
  - disposal of separate sludge

**10. "Textbook" vs "real plant"**
- The textbook formula comes from published research. A real plant behaves a bit differently: each plant and each rock is different.
- So a setting chosen with the formula can miss the target on the real plant.
- My software runs a few tests on the plant, learns how that plant really behaves, and finds the cheapest setting that truly meets the target.
- In the demo app, the "real plant" is a simulated plant whose behaviour is hidden from the AI.

**What I want from you**
1. Explain the whole journey: rock → reactor → filter → strong acid → cleaning → clean acid, plus the side streams (gypsum, sludge). Make me a simple text diagram of it.
2. Explain each of the six knobs, one by one: what it physically is, what happens when you turn it up or down, and what it costs.
3. Explain "the cadmium was moved, not removed".
4. Explain why the gypsum's radium can't be fixed by settings.
5. Give me a 60-second explanation I can say to a jury, in very simple English.
6. Then quiz me with 8 questions, one at a time.

---
