"""Run this if the dashboard shows a blank page:  python scripts/check_setup.py
It times every import and one model fit, so you can see exactly where it stops."""
import os, sys, time
os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
os.environ.setdefault("OMP_NUM_THREADS", "1")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
print("python:", sys.executable)
for mod in ["numpy", "pandas", "scipy", "sklearn", "plotly", "streamlit", "xgboost", "ocpcd.models", "ocpcd.bo"]:
    t = time.time(); print(f"import {mod:<14}", end=" ", flush=True)
    try:
        __import__(mod); print(f"ok  {time.time() - t:5.1f} s")
    except Exception as e:
        print("FAILED:", type(e).__name__, str(e).splitlines()[0][:120])
import numpy as np
from ocpcd.models import R_MODELS
rng = np.random.default_rng(0)
X = np.c_[rng.uniform(60, 95, 10), rng.uniform(.3, 7, 10), rng.uniform(2, 8, 10), rng.uniform(48, 56, 10)]
y = rng.uniform(.3, .9, 10)
for k in R_MODELS:
    t = time.time(); print(f"fit {k:<10}", end=" ", flush=True)
    try:
        R_MODELS[k]().fit(X, y); print(f"ok  {time.time() - t:5.1f} s")
    except Exception as e:
        print("FAILED:", type(e).__name__, str(e).splitlines()[0][:120])
print("\nAll good if every line says ok. Then: streamlit run app/app.py")
