# Report figures
# Draws the generated figures for the report from the saved notebook outputs and the dashboard's exported files.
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
    fig, ax = plt.subplots(figsize=(10, 6.2), dpi=200)
    ax.set_xlim(0, 100); ax.set_ylim(-5, 62); ax.axis("off")

    def box(x, y, w, h, txt, ec, count=None, fc="white", fs=9, bold=False, tc="#1a1a1a"):
        # Rounded box with its text on the left and the number of trainings it adds on the right
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", ec=ec, fc=fc, lw=1.4))
        tx = x + (w - 9) / 2 if count else x + w / 2
        ax.text(tx, y + h / 2, txt, ha="center", va="center", fontsize=fs, color=tc,
                weight="bold" if bold else "normal", linespacing=1.35)
        if count:
            ax.text(x + w - 4.5, y + h / 2, count, ha="center", va="center", fontsize=10, color=ec, weight="bold")

    def arrow(x, y1, y2, c):
        # Downward arrow between two boxes
        ax.add_patch(FancyArrowPatch((x, y1), (x, y2), arrowstyle="-|>", mutation_scale=12, color=c, lw=1.3))

    # Trainings of each base model (RF, XGBoost, SVR) are counted down each column
    # Left: the grid search builds the whole stack again for every alpha value and fold
    ax.text(24, 59.5, "Replication: GridSearchCV around the stack", ha="center", fontsize=11, weight="bold", color=NAVY)
    ax.text(24, 56.3, "Trainings of each base model", ha="center", fontsize=8.5, color=NAVY, style="italic")
    ax.add_patch(FancyBboxPatch((2, 23), 44, 30, boxstyle="round,pad=0.4,rounding_size=1.5", ec=NAVY, fc="#eef0f8", lw=1.2, ls="--"))
    ax.text(24, 50.3, "Repeated 25 times: 5 alpha values × 5 folds", ha="center", fontsize=9, color=NAVY, weight="bold")
    box(5, 37, 38, 10, "Build the whole stack:\ntrain each base model on\n5 folds, then once on all data", NAVY, "6")
    arrow(24, 37, 33.5, NAVY)
    box(5, 25.5, 38, 7, "Test one alpha value\nand record its error", NAVY, "0")
    ax.text(24, 19.8, "25 rounds × 6 trainings = 150", ha="center", fontsize=9, color=NAVY, weight="bold")
    arrow(24, 18.5, 16, NAVY)
    box(5, 8.5, 38, 7, "Build the whole stack again\nwith the best alpha", NAVY, "+6")
    box(6, 0.6, 36, 4.6, "150 + 6 = 156 trainings", NAVY, fc=NAVY, fs=10, bold=True, tc="white")
    ax.text(24, -3.4, "In Stacking 2, the LSTM is trained once and reused", ha="center", fontsize=8.5, color=NAVY, style="italic")

    # Right: the stack is built once and RidgeCV tests every alpha value on the same predictions
    ax.text(76, 59.5, "Improved: RidgeCV inside the stack", ha="center", fontsize=11, weight="bold", color=PURPLE)
    ax.text(76, 56.3, "Trainings of each base model", ha="center", fontsize=8.5, color=PURPLE, style="italic")
    box(57, 41, 38, 10, "Train each base model on\n5 folds to get predictions\nfor every training row", PURPLE, "5")
    arrow(76, 41, 36.5, PURPLE)
    box(57, 26, 38, 10, "RidgeCV tests all 5 alpha values\non these predictions,\nwithout training again", PURPLE, "0")
    arrow(76, 26, 21.5, PURPLE)
    box(57, 12.5, 38, 8.5, "Train each base model\nonce on all training data", PURPLE, "+1")
    box(61, 0.6, 30, 4.6, "5 + 1 = 6 trainings", PURPLE, fc=PURPLE, fs=10, bold=True, tc="white")
    ax.text(76, -3.4, "In Stacking 2, the LSTM is also trained in each fold", ha="center", fontsize=8.5, color=PURPLE, style="italic")

    ax.plot([50, 50], [2, 58], color="#c9c9d6", lw=1)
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


# ---------------- Figure 4.4: global SHAP importance of both stacks ----------------
NAMES = {"Academic_Period": "Academic period", "Weekend_Status": "Weekend status", "Day_of_Week": "Day of week",
         "Month": "Month", "Price_per_meal": "Price per meal", "Quantity_last_day": "Meals sold, previous day",
         "Quantity_last_two_days": "Meals sold, last 2 days", "Quantity_last_week": "Meals sold, last 6 days",
         "LSTM window (previous 10 days)": "LSTM window, previous 10 days"}


def shap_chart():
    imp = pd.read_csv(ART / "global_importance.csv", header=[0, 1], index_col=0)
    g = pd.DataFrame({"Input": [NAMES.get(v, v) for v in imp.index],
                      "S1": imp[("Share (%)", "Stacking 1")].to_numpy(),
                      "S2": imp[("Share (%)", "Stacking 2")].to_numpy()})
    g = g.sort_values("S2")                                            # largest input at the top

    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=200)
    y, h = np.arange(len(g)), 0.38
    ax.barh(y + h / 2, g["S1"], h, color=PURPLE, label="Stacking 1")
    ax.barh(y - h / 2, g["S2"], h, color=GREY, label="Stacking 2")
    for i, (a1, a2) in enumerate(zip(g["S1"], g["S2"])):
        if a1 > 0:                                                      # Stacking 1 has no LSTM window
            ax.text(a1 + 0.6, i + h / 2, f"{a1:.1f} %", va="center", fontsize=7.5)
        ax.text(a2 + 0.6, i - h / 2, f"{a2:.1f} %", va="center", fontsize=7.5)
    ax.set_yticks(y); ax.set_yticklabels(g["Input"])
    ax.set_xlabel("Share of all SHAP contributions (%)")
    ax.set_xlim(0, max(g["S1"].max(), g["S2"].max()) * 1.18)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    save(fig, "fig4_4_shap.png")


# ---------------- Figure 4.5: SHAP explanation of one forecast ----------------
def shap_day_chart(day="2026-08-07"):
    shap = pd.read_csv(ART / "shap_test_stacking1.csv", parse_dates=["Timestamp"]).set_index("Timestamp")
    sold = pd.read_csv(ART / "test_predictions.csv", parse_dates=["Timestamp"]).set_index("Timestamp").loc[day, "Actual"]
    row = shap.loc[day]
    base = row["base_value"]
    parts = row.drop("base_value")
    ordered = parts.sort_values(key=abs, ascending=False)               # every input, largest effect first
    steps = [(NAMES.get(k, k), v) for k, v in ordered.items()]
    forecast = base + parts.sum()

    labels = ["Typical\nday"] + [s[0].replace(", ", ",\n").replace(" ", "\n", 1) if "," not in s[0] else s[0].replace(", ", ",\n") for s in steps] + ["Forecast"]   # labels on two lines
    fig, ax = plt.subplots(figsize=(10, 3.9), dpi=200)
    ax.bar(0, base, color=GREY)
    ax.text(0, base + 60, f"{base:,.0f}", ha="center", fontsize=8)
    level = base
    for i, (name, v) in enumerate(steps, start=1):                     # each bar starts where the previous one ended
        ax.bar(i, v, bottom=level, color=PURPLE if v > 0 else "#c2410c")
        ax.text(i, max(level, level + v) + 60, f"{v:+,.0f}".replace("-", "\u2212"), ha="center", fontsize=8)
        level += v
    n = len(steps) + 1
    ax.bar(n, forecast, color=PURPLE)
    ax.text(n, forecast + 60, f"{forecast:,.0f}", ha="center", fontsize=8, weight="bold")
    ax.axhline(sold, color=NAVY, ls="--", lw=1)
    ax.text(-0.5, sold + 60, f"Actually sold: {sold:,.0f}", va="bottom", fontsize=8, color=NAVY)
    ax.set_xticks(range(n + 1)); ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(base * 0.8, max(sold, forecast) * 1.06)
    ax.set_xlim(-0.6, n + 0.6)
    ax.set_ylabel("Meals")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, p: f"{v:,.0f}"))
    save(fig, "fig4_5_shap_day.png")


if __name__ == "__main__":
    tuning_diagram()
    forecast_chart()
    training_time_chart()
    shap_chart()
    shap_day_chart()
