# Report figures
# Draws the figures for the report from the saved notebook outputs and the dashboard's exported files.
# Run from the repository's main folder:  python report_figures/make_figures.py
# The PNG files are written to this folder.

import json
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent
ART = ROOT / "dashboard" / "artifacts"
NB = ROOT / "notebooks"

# Shared style
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False})
PURPLE, GREY, NAVY, LILAC = "#6d28d9", "#8a8a8a", "#1f2a5a", "#d9ccf7"
RANGE = (0.10, 0.90)   # the "most likely" range shown on the dashboard: 10th to 90th percentile of past errors


def save(fig, name):
    # Saves a figure as a PNG with a white background
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("Saved", name)


# ---------------- Figure 3.3: meta-learner tuning diagram ----------------
def tuning_diagram():
    fig, ax = plt.subplots(figsize=(10, 5.6), dpi=200)
    ax.set_xlim(0, 100); ax.set_ylim(-4, 56); ax.axis("off")

    def box(x, y, w, h, txt, ec, fc="white", fs=9, bold=False, tc="#1a1a1a"):
        # Rounded box with centred text
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", ec=ec, fc=fc, lw=1.4))
        ax.text(x + w / 2, y + h / 2, txt, ha="center", va="center", fontsize=fs, color=tc,
                weight="bold" if bold else "normal", linespacing=1.35)

    def arrow(x, y1, y2, c):
        # Downward arrow between two boxes
        ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle="-|>", mutation_scale=12, color=c, lw=1.3))

    # Left: alpha tuned by a grid search that rebuilds the whole stack
    ax.text(24, 53.5, "Replication: GridSearchCV around the stack", ha="center", fontsize=11, weight="bold", color=NAVY)
    ax.add_patch(FancyBboxPatch((2, 19), 44, 30, boxstyle="round,pad=0.4,rounding_size=1.5", ec=NAVY, fc="#eef0f8", lw=1.2, ls="--"))
    ax.text(24, 46.3, "Repeated 25 times (5 alpha values × 5 outer folds)", ha="center", fontsize=8.5, color=NAVY, style="italic")
    box(5, 33, 38, 9, "Rebuild the whole stack:\ntrain RF, XGBoost and SVR\non 5 inner folds + 1 final fit", NAVY)
    arrow(24, 33, 29.5, NAVY)
    box(5, 21.5, 38, 7, "Fit Ridge(alpha) and score MAE\non the outer fold", NAVY)
    arrow(24, 19, 15.5, NAVY)
    box(5, 8, 38, 7, "Refit the whole stack with the best alpha\n(5 folds + 1 final fit)", NAVY)
    box(6, 0.6, 36, 4.6, "156 trainings each for RF, XGBoost and SVR", NAVY, fc=NAVY, fs=9.5, bold=True, tc="white")
    ax.text(24, -2.6, "In Stacking 2, the LSTM is trained once and reused in every fit", ha="center", fontsize=8.5, color=NAVY, style="italic")

    # Right: alpha chosen by RidgeCV from the out-of-fold predictions
    ax.text(76, 53.5, "Improved: RidgeCV inside the stack", ha="center", fontsize=11, weight="bold", color=PURPLE)
    box(57, 38, 38, 9, "Train RF, XGBoost, SVR (and LSTM)\non 5 folds once to get\nout-of-fold predictions", PURPLE)
    arrow(76, 38, 33.5, PURPLE)
    box(57, 24, 38, 9, "RidgeCV scores the same 5 alpha values\nby exact leave-one-out on the\nout-of-fold predictions (no retraining)", PURPLE)
    arrow(76, 24, 19.5, PURPLE)
    box(57, 10.5, 38, 8, "Final fit of each base model\non the whole training set", PURPLE)
    box(61, 0.6, 30, 4.6, "6 trainings per base model", PURPLE, fc=PURPLE, fs=9.5, bold=True, tc="white")
    ax.text(76, -2.6, "In Stacking 2, the LSTM is also retrained in every fold", ha="center", fontsize=8.5, color=PURPLE, style="italic")

    ax.plot([50, 50], [2, 52], color="#c9c9d6", lw=1)
    save(fig, "fig3_3_tuning.png")


# ---------------- Figure 4.2: forecast and likely range on the test days ----------------
def forecast_chart():
    tp = pd.read_csv(ART / "test_predictions.csv", parse_dates=["Timestamp"]).set_index("Timestamp")
    errors = pd.read_csv(ART / "oof_residuals.csv")["Error"].to_numpy()   # out-of-fold errors on the training days
    lo, hi = np.quantile(errors, RANGE)

    fig, ax = plt.subplots(figsize=(9, 3.6), dpi=200)
    ax.fill_between(tp.index, tp["Stacking 1"] + lo, tp["Stacking 1"] + hi, color=LILAC,
                    label="Likely range (10th–90th percentile of out-of-fold errors)")
    ax.plot(tp.index, tp["Actual"], color=NAVY, lw=1.2, marker="o", ms=2.2, label="Actual meals sold")
    ax.plot(tp.index, tp["Stacking 1"], color=PURPLE, lw=1.4, label="Stacking 1 forecast")
    ax.set_ylabel("Meals per day")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:,.0f}"))
    ax.legend(loc="lower left", fontsize=8, frameon=False, ncol=3, bbox_to_anchor=(0, -0.32))
    ax.set_xlim(tp.index[0], tp.index[-1])
    save(fig, "fig4_2_forecast.png")


# ---------------- Figure 4.3: total training time with each tuning method ----------------
class TableCells(HTMLParser):
    # Reads the cells of an HTML table row by row, repeating cells that span several rows
    def __init__(self):
        super().__init__()
        self.rows, self.row, self.cell, self.inside, self.span = [], [], "", False, {}

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
        elif tag in ("td", "th"):
            self.inside, self.cell = True, ""
            self.rowspan = int(dict(attrs).get("rowspan", 1))

    def handle_data(self, data):
        if self.inside:
            self.cell += data

    def handle_endtag(self, tag):
        if tag in ("td", "th"):
            col = len(self.row)
            while col in self.span and self.span[col][1] > 0:      # fill in a cell carried down from a row above
                text, left = self.span[col]
                self.row.append(text); self.span[col] = (text, left - 1); col += 1
            self.row.append(self.cell.strip())
            if self.rowspan > 1:
                self.span[col] = (self.cell.strip(), self.rowspan - 1)
            self.inside = False
        elif tag == "tr" and self.row:
            col = len(self.row)
            while col in self.span and self.span[col][1] > 0:
                text, left = self.span[col]
                self.row.append(text); self.span[col] = (text, left - 1); col += 1
            self.rows.append(self.row)


def tuning_times(notebook):
    # Total training time of each stack with the original tuning and with RidgeCV, read from the notebook's saved output
    cells = json.loads(Path(notebook).read_text(encoding="utf-8"))["cells"]
    for cell in cells:
        for out in cell.get("outputs", []):
            html = "".join(out.get("data", {}).get("text/html", ""))
            if "Total time" in html and "Meta-learner tuning" in html:
                parser = TableCells(); parser.feed(html)
                header = next(r for r in parser.rows if "Total time (s)" in r)
                col = header.index("Total time (s)") - len(header)        # position counted from the end of the row
                times = {}
                for r in parser.rows:
                    if len(r) >= 3 and r[1].startswith(("Original", "New: RidgeCV meta-learner")) and "Section 9" not in r[1]:
                        times[(r[0], "Original" if r[1].startswith("Original") else "RidgeCV")] = float(r[col])
                return times
    raise ValueError(f"No tuning comparison table found in {notebook}")


def training_time_chart():
    datasets = [("Synthetic canteen", NB / "synthetic_canteen" / "canteen_methodology_improved.ipynb"),
                ("Kaggle canteen", NB / "kaggle_canteen" / "kaggle_canteen_methodology_improved.ipynb"),
                ("Meal delivery", NB / "meal_delivery" / "meal_delivery_methodology_improved.ipynb"),
                ("Restaurant", NB / "restaurant" / "restaurant_methodology_improved.ipynb")]
    rows = []
    for name, path in datasets:
        times = tuning_times(path)
        for stack, label in [("Stacking 1", "Stacking 1"), ("Stacking 2, LSTM trained once", "Stacking 2")]:
            if (stack, "Original") in times:                              # the restaurant data has no Stacking 2
                rows.append((f"{name.replace(' ', chr(10))}\n{label}", times[(stack, "Original")], times[(stack, "RidgeCV")]))

    fig, ax = plt.subplots(figsize=(9, 3.8), dpi=200)
    x, w = np.arange(len(rows)), 0.38
    original, ridgecv = [r[1] for r in rows], [r[2] for r in rows]
    ax.bar(x - w / 2, original, w, color=GREY, label="Original: GridSearchCV around the stack")
    ax.bar(x + w / 2, ridgecv, w, color=PURPLE, label="Improved: RidgeCV inside the stack")
    top = max(original)
    for i, (a, b) in enumerate(zip(original, ridgecv)):
        ax.text(i - w / 2, a + top * 0.012, f"{a:.1f}", ha="center", fontsize=7.5)
        ax.text(i + w / 2, b + top * 0.012, f"{b:.1f}", ha="center", fontsize=7.5)
        ax.text(i, max(a, b) + top * 0.09, f"−{(1 - b / a) * 100:.0f} %", ha="center", fontsize=8.5, weight="bold", color=PURPLE)
    ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows], fontsize=8)
    ax.set_ylabel("Total training time (s)"); ax.set_ylim(0, top * 1.2)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    save(fig, "fig4_3_training_time.png")


# ---------------- Figure 4.4: global SHAP importance of Stacking 1 ----------------
NAMES = {"Academic_Period": "Academic period", "Weekend_Status": "Weekend status", "Day_of_Week": "Day of week",
         "Month": "Month", "Price_per_meal": "Price per meal", "Quantity_last_day": "Meals sold, previous day",
         "Quantity_last_two_days": "Meals sold, last 2 days", "Quantity_last_week": "Meals sold, last 6 days"}


def shap_chart():
    imp = pd.read_csv(ART / "global_importance.csv", header=[0, 1], index_col=0)
    g = pd.DataFrame({"Input": [NAMES.get(v, v) for v in imp.index],
                      "Meals": imp[("Mean |SHAP| (meals)", "Stacking 1")].to_numpy(),
                      "Share": imp[("Share (%)", "Stacking 1")].to_numpy()})
    g = g[g["Meals"] > 0].sort_values("Meals")

    fig, ax = plt.subplots(figsize=(8, 3.4), dpi=200)
    ax.barh(g["Input"], g["Meals"], color=PURPLE)
    for y, (m, s) in enumerate(zip(g["Meals"], g["Share"])):
        ax.text(m + g["Meals"].max() * 0.01, y, f"{m:,.0f} meals ({s:.1f} %)", va="center", fontsize=8)
    ax.set_xlabel("Mean absolute SHAP value (meals)")
    ax.set_xlim(0, g["Meals"].max() * 1.25)
    save(fig, "fig4_4_shap.png")


if __name__ == "__main__":
    tuning_diagram()
    forecast_chart()
    training_time_chart()
    shap_chart()
