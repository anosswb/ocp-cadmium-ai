# Talk script (word for word)

About 6–7 minutes. One block per slide; the same text is in the deck’s speaker notes.

## 1. Cadmium-Fate AI

Good morning. I’m going to show you an AI that helps OCP clean cadmium out of phosphoric acid with as few plant experiments as possible, and that keeps track of where that cadmium goes. It runs on an ordinary laptop. Let me start with the problem.

## 2. Cleaning the acid makes the gypsum dirty

Phosphoric acid becomes fertilizer, and it carries cadmium, a toxic metal, into food. Europe is lowering the limit: 60 milligrams per kilo of P2O5 today, heading to 20. The cheapest way to clean the acid is to grow a few gypsum crystals inside it: cadmium slips into the crystals and is removed as a sludge. But that cadmium doesn’t disappear. Moroccan gypsum today holds 1.32 milligrams per kilo, just under the European limit of 1.5 for using gypsum on farmland. If the cadmium sludge goes back on the gypsum stack, our mass balance gives about 7.5: five times the limit. Clean acid, dirty gypsum. So the real question is: what is the cheapest way to clean the acid, and where does the cadmium end up?

## 3. Today: about 30 experiments, planned blind

Today this step is tuned the way chemists have tuned processes since the 1950s: response-surface methodology. It was used by Bchitou in 1996 for exactly this problem, by OCP engineers on plant data in 2022, and by UM6P in 2026. It works like tuning a cake recipe. You plan a fixed grid of about thirty test bakes before baking anything. You run them all, you draw a smooth hill through the scores, and you read the top of the hill. It has three weaknesses. It’s blind: no result is used to choose the next test. It’s generic: a quadratic hill can’t follow real chemistry like saturation. And it’s disposable: when the rock changes, you start again.

## 4. An AI scientist: experiment, learn, decide, repeat

Our AI works like a scientist in a loop. One: the reactor runs one setting and the lab measures how much cadmium was removed and the yield. Two: the AI learns. It updates its prediction and, importantly, how unsure it is. Three: it decides which experiment to run next, the one most likely to find a cheaper setting that still meets the cadmium limit. Then it repeats. The computing takes about one second per loop on a normal laptop. Around it, a factory calculator, a mass balance, tracks where cadmium, radium, uranium and rare earths go. That part isn’t learned, because grams adding up is certain; we don’t waste experiments learning it.

## 5. Textbook formula + machine learning = hybrid

The brain of the system is a hybrid model. It starts from the textbook law of co-crystallisation: crystals act like a sponge, the first ones soak up a lot of cadmium, extra ones soak up less. We don’t trust the textbook constants; we refit five of them on the plant’s own data. Then a Gaussian process, a machine-learning model, learns only what the formula gets wrong, and gives an error bar with every prediction. Think of a student who knows the textbook and learns from practice where the textbook is wrong. The numbers: the formula alone is off by 19 points of cadmium removal on average. Pure machine learning after 10 experiments: 8.5. The hybrid after 10 experiments: 2.5.

## 6. Which experiment is worth a day of reactor time?

The second AI part decides. For about four thousand possible settings it asks: if I try this, how much cheaper than my current best could it be, while keeping cadmium under the limit? To answer, it imagines 64 versions of the plant, all consistent with the data so far, runs each through the factory calculator, and averages the saving, counting only the versions where the cadmium limit is met. The setting with the biggest expected saving is the next experiment. The error bars matter here: a setting that might be great but is uncertain is worth a test; one that is surely bad is skipped.

## 7. A hidden test plant that disagrees with us

We don’t have OCP plant data, so how do we test fairly? We built a hidden real plant that deliberately disagrees with our model. Its constants are different. It contains chemistry our formula doesn’t know: reaction speed with temperature, a crystal phase change, and a ceiling on removal. Every measurement has 3 percent noise. The AI only sees answers to the experiments it asks for, and every test is repeated with 30 random seeds. Our first version of this test used our own formula as the plant, and our model scored almost perfectly. We threw that test away, because it wasn’t fair.

## 8. 3× more accurate after 10 experiments

First result: accuracy. After 10 experiments, this is the average error in predicting how much cadmium is removed. The textbook formula alone: 19 points. XGBoost, the tree method recent papers use: 13.7. A Gaussian process alone: 8.5. A neural network, five small networks averaged, trained on a normal CPU: 8.3. Our hybrid: 2.5. Three times more accurate. With 40 experiments the hybrid gets to 1.3 points. Why does the neural network lose? It needs thousands of examples. A plant experiment costs a day, so we will never have thousands.

## 9. It knows when it doesn’t know

Second result: honesty. Every prediction comes with a 90 percent error bar, so the truth should fall inside 90 percent of the time. On settings it has never tried, the neural network’s bars catch the truth only 23 percent of the time: it is confident and wrong. Our first hybrid did 55 percent, which wasn’t good enough. So we added a jackknife: we refit the formula once without each experiment, and where the answers disagree, the AI widens its error bar. Now it’s 92 percent, on target, with no loss of accuracy. This matters because the optimiser bets reactor time on these error bars.

## 10. 14 experiments to the best setting, not 36

Third result, the one that matters for the plant: how many experiments to find a good setting. The chart shows the extra cost of the best setting found so far, against the number of experiments. Our AI, in green, gets within 5 dollars per tonne of the true best in a median of 14 experiments, and 80 percent of runs get there. Classic RSM needs 36, and only 3 percent of runs get there within 40 experiments. A pure machine-learning optimiser needs about 31. Each experiment is a day of reactor time, so this is weeks saved, every time conditions change.

## 11. New ore? It reuses what it learned

Fourth result. Phosphate rock changes, from one layer of the mine to the next. Here the rock suddenly carries twice the cadmium and less silica. Our AI can reuse what it learned on the old rock as a starting point. It gets within 5 dollars per tonne of the new best setting in a median of 8 experiments. Starting from zero, it needs 14. The pure machine-learning optimiser doesn’t get there within 15. RSM has no memory at all: new rock, new thirty-run campaign.

## 12. Four published studies, one lesson

Fifth: real data. We typed in the data of four published studies and tested them honestly: hide one run, predict it from the others. Our formula, set on UM6P’s optimised point, predicts their other point at 90.7 percent against 94.67 published. On Bounou and on Bchitou, the equations the papers publish predict new runs worse than just guessing the average. On Hajem, the paper’s own 3-term model beats its 15-term model, the Gaussian process and the neural network. I want to be honest: on these two older datasets our hybrid did not win either, because the data are coarse or noisy. But the lesson is the same every time: with few experiments, structure beats flexibility. That is the principle our AI is built on.

## 13. It shows the whole trade-off

What does this mean for OCP? The AI doesn’t only optimise the acid. For every setting it reports what ends up in the gypsum. Mixing the cadmium sludge into the stack is cheapest, but the gypsum goes to 7.5, far over the farm limit. Keeping it separate keeps the gypsum at 1.32, for a cost we estimate at up to 10 dollars per tonne of P2O5; published figures suggest less. And the AI flags a reality check: radium, at 877 becquerels per kilo against an American limit of 370, blocks farm use anyway. A published method, adding limestone, can lock most of the cadmium in place; that is a route we can add.

## 14. One test a day, two weeks to the answer

How would it run at OCP? Start from the line’s history or a few pilot runs. Each morning the AI proposes one setting for a pilot reactor, like the two-litre reactor Moroccan researchers already use to copy plant conditions. The lab measures cadmium removed and yield, the AI updates in a second, and after about two weeks it reports the cheapest compliant setting, with its error bar and what it means for the gypsum. No GPU: a GPU is for AIs that learn from millions of examples. We learn from a few dozen, so a normal office PC is enough, and it runs offline, so plant data never leaves OCP.

## 15. Limits

We say our limits openly. We have no OCP plant data yet: the advantage is proven on a test plant built to disagree with our model, and the system is ready to take plant data. The costs are example numbers, and our sludge cost is an upper bound. On two older published datasets no model, ours included, clearly beat the simplest one, because the data are small and noisy. And the cadmium content of the rock is derived from two published measurements, not measured directly.

## 16. Fewer experiments, honest answers, and a clear view of where the cadmium goes.

To sum up: an AI that finds the cheapest way to meet the cadmium limit in 14 experiments instead of 36, that knows when it doesn’t know, and that shows OCP where the cadmium ends up. Our next step is simple: a few weeks on a pilot reactor with real data. Thank you, I’m happy to take your questions, and I can show you the live demo.
