# Jury Q&A: likely questions and short answers

Answer in 2–3 sentences, then stop. If you don't know: "We haven't tested that; here is how we would."

## About the AI

**"Isn't this just a formula, not AI?"**
Every AI is a formula whose numbers are learned from data, ChatGPT included. Ours learns from each experiment, measures how unsure it is, and decides which experiment to run next by itself. That is machine learning plus automated decision-making: a small "self-driving lab".

**"Why not deep learning / a neural network?"**
We tested one: 5 neural networks averaged, on a CPU. With 10 experiments it is 3.4× less accurate than our hybrid, and its 90 % error bars contain the truth only 25 % of the time. Neural networks need thousands of examples; a plant experiment costs a day, so we will never have thousands.

**"Why a Gaussian process?"**
With 10–40 data points it learns well and gives an error bar with every prediction. The optimiser needs that error bar to decide whether a setting is worth testing.

**"What does 'hybrid' mean exactly?"**
The textbook co-crystallisation law gives the shape: removal rises fast, then saturates. We refit its 5 constants on the plant's data, and a Gaussian process learns only what the law gets wrong. Far from the data the model falls back on the law, which is why it extrapolates better than any black box.

**"How do you know the error bars are honest?"**
We check coverage: across 30,000 test points, the 90 % bars contain the truth 87–99 % of the time inside the explored range and 84–94 % outside it. We added a jackknife term (refit without each experiment and see how much the prediction moves) after finding the bars were too narrow outside the range: coverage went from 34–79 % to 84–94 %.

**"What hardware does it need?"**
A normal laptop CPU. One learn-and-decide loop takes about 1 second; the full benchmark of 240 campaigns ran in about 15 minutes on 4 cores. It can run offline at the plant, so the data stays inside OCP.

## About the testing

**"You have no plant data. Isn't your benchmark rigged?"**
That's the main risk, so we built the test plant to disagree with our model. It has different constants plus three effects our formula does not contain: reaction speed with Arrhenius temperature dependence, a crystal phase change, and a ceiling on removal. It adds 3 % noise. The AI only sees the answers to experiments it asks for. If we had used the same formula for the test plant, the refitted physics would have scored almost perfectly; we rejected that test as unfair.

**"Did you test on any real data?"**
Yes, four published studies. The law calibrated on UM6P's optimum predicts their other published point within 4 points. On Bounou 2013, Bchitou 1996 and Hajem 2010 we hid each run and predicted it from the others: the 15-term RSM equations the papers publish always predict worse than a 3-term model, and the neural network and black-box GP lose too. That is our design principle: little data needs structure.

**"Your hybrid didn't win on Bchitou or Hajem. Why?"**
Those datasets are coarse or noisy: Bchitou reads in 40-ppm steps, and Hajem's repeated centre runs spread by 45 %. No model can beat the noise there, and the simplest model wins. Our physics law describes decadmiation of concentrated acid, not those two processes, so we used a generic shape for them. The honest claim is the principle, not a win.

**"What is R² and MAE?"**
MAE is the average distance between prediction and truth: 2.5 points of Cd removal means if the truth is 70 % we typically say 67.5–72.5 %. R² is the share of the variation explained: 1 is perfect, 0 is no better than the average.

## About the process and OCP

**"Why should OCP care, if the acid already meets 60 mg/kg?"**
The EU path goes to 40 and then 20 mg Cd/kg P2O5, and OCP sells a low-Cd grade. Co-crystallisation is the cheapest removal route (14 $/t P vs about 70 for solvent extraction, Davister 1996), but it puts the Cd into gypsum, which is close to the 1.5 mg/kg soil-improver limit today.

**"What about radium?"**
Our twin shows Ra-226 in Moroccan PG at about 877 Bq/kg against the US EPA agricultural limit of 370. Farm use is blocked by radium whatever we do with Cd; construction uses are judged on radium too. The AI tracks Ra, U and REE in the gypsum for every setting, so the trade-off is visible.

**"Can the Cd in the gypsum be locked in?"**
Hajem 2010 showed 40 kg of CaCO3 per tonne of PG traps 98 % of the leachable Cd. That could be added to the twin as another route.

**"How would you deploy it?"**
Start from the plant historian or a pilot reactor. The AI proposes one test a day; the lab measures Cd removal and yield; after about 14 tests (median) it gives the cheapest compliant setting with an error bar. When the rock changes, it reuses old experiments and gets back within 5 $/t of the new optimum in a median of 8 tests instead of 14 from scratch.

**"Are the costs real?"**
They are illustrative and editable. Our segregation surcharge (about 10 $/t P2O5) is above the published 0–3 $/t P2O5 for residue treatment, so we treat it as an upper bound.

**"What did UM6P / Mahloub do differently?"**
They used RSM: about 30 planned experiments and a quadratic fit. They didn't track radium, uranium or rare earths, and didn't ask what the Cd-enriched gypsum can still be used for. We use their published points to calibrate and test.
