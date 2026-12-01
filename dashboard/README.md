# PlatePlan: canteen meal planner

A Streamlit dashboard for canteen staff. Each day it shows how many meals to prepare, the expected sales and a likely range, and the main reasons. At the end of the day staff record the meals sold (and, if they want, the meals prepared); the next day's forecast then uses those sales. Nasi the rice bowl keeps score with streaks, badges and a weekly review.

| Page | For | What it does |
|---|---|---|
| Today | Staff | Key numbers at a glance, plan for the day with reasons, special-day adjustment, this week's progress, Beat the forecast (guess the day's sales), week ahead (point at a day for its range and reasons), printable prep sheet, Kitchen mode, end-of-day record, closed days |
| Impact | Manager | Meals and money saved compared with cooking the same amount every day, leftover calendar, badges, week in review, warnings, totals for a week, month or chosen dates, notes and corrections, CSV download, adding past days from a CSV file |
| What-if | Manager | How the forecast changes with a different academic period, price or recent sales, with ready-made scenarios |
| Replay | Presentations | The past days played back as if the canteen had followed the plan |
| Performance | Examiner | Accuracy with a switch to compare every model, training time, explanations, about and limitations |
| Kitchen display | Kitchen screen | Today's amount in large type; open it from Today or at `/kitchen` |

The forecasts come from the stacking ensemble (Random Forest, XGBoost and SVR) trained in `notebooks/synthetic_canteen/canteen_methodology_improved.ipynb`. The dashboard loads the saved model from `artifacts/` and never retrains it. Recorded days are kept in `data/daily_log.csv`, closed days (for example public holidays) in `data/closed_days.csv` and staff guesses in `data/guesses.csv`.

## Running on Windows

Double-click `run_dashboard.bat` in the repository folder. The first run installs the libraries (a few minutes; needs Python 3.13). The dashboard then opens in the browser. Close the window to stop it.

## Running manually

From the repository folder:

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

## Online demo (optional)

The dashboard can be hosted free on Streamlit Community Cloud from the public GitHub repository: create an app, choose this repository, set the main file to `dashboard/app.py` and choose Python 3.13 in the advanced settings. Recorded days are lost whenever the hosted app restarts, so use it for demonstrations only.

## Docker (optional)

```bash
docker build -f dashboard/Dockerfile -t canteen-dashboard .
docker run -p 8501:8501 canteen-dashboard
```

Then open http://localhost:8501.

## Updating the model

Rerun `canteen_methodology_improved.ipynb`; its last section rewrites `artifacts/`. Keep the library versions in `requirements.txt`, because the saved models only load reliably with the same scikit-learn version.

## Tests

```bash
pip install pytest
pytest dashboard/tests
```
