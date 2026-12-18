@echo off
REM Lance Cadmium-Fate AI hors ligne sur Windows (Python 3.12 doit etre installe).
cd /d "%~dp0"
if not exist .venv (
  py -3.12 -m venv .venv || python -m venv .venv
  .venv\Scripts\python -m pip install -r requirements.txt
)
set PYTHONPATH=src
.venv\Scripts\python -m streamlit run app\app.py
pause
