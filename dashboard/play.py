"""Impact measures, the streak, mascot mood, the trade-off between safety margin settings and replay data."""
import numpy as np
import pandas as pd

import insights
import model

LOW_WASTE = 0.05      # a low-waste day leaves at most 5 % of what was prepared and food does not run out
LOW_LEFTOVER = 0.10   # the mascot is happy on days that leave at most 10 % of what was prepared
SHARP = 50            # a sharpshooter day sells within 50 meals of the expected number


def fixed_amount():
    # Meals a canteen without forecasts would cook every day: the training average
    return round(model.csv("oof_residuals")["Actual"].mean())


# ---------- Impact: food waste reduction and financial loss reduction ----------

def impact(out):
    # Leftovers and their value under the plan compared with cooking the same amount every day
    if out.empty:
        return None
    fixed = fixed_amount()
    price = out["Date"].map(model.price_of)
    fixed_left = (fixed - out["Sold"]).clip(lower=0)
    left, left_value, fixed_value = out["Leftover"].sum(), out["Value"].sum(), (fixed_left * price).sum()
    return {"days": len(out), "fixed": fixed, "leftover": left, "fixed_leftover": fixed_left.sum(),
            "ran_out": int(out["RanOut"].sum()), "fixed_ran_out": int((out["Sold"] >= fixed).sum()),
            "meals_saved": fixed_left.sum() - left, "money_saved": fixed_value - left_value,
            "waste_reduction": 100 * (1 - left / fixed_left.sum()) if fixed_left.sum() else None,
            "money_reduction": 100 * (1 - left_value / fixed_value) if fixed_value else None,
            "prepared": out["Used"].sum(), "eaten": (out["Used"] - out["Leftover"]).sum()}


# ---------- Streak and mood ----------

def streak(out):
    # Days in a row, up to the last recorded day, with enough food
    count = 0
    for ran_out in out["RanOut"].iloc[::-1]:
        if ran_out:
            break
        count += 1
    return count


def best_streak(out):
    # Longest run of days in a row with enough food
    best = run = 0
    for ran_out in out["RanOut"]:
        run = 0 if ran_out else run + 1
        best = max(best, run)
    return best


# ---------- Trade-off between settings ----------

def tradeoff(levels=range(50, 100, 5)):
    # For each chance-of-enough-food setting, tried on the past days: days food would have run out and meals left over
    tp = model.csv("test_predictions")
    sold, fc = tp["Actual"].to_numpy(), tp["Stacking 1"].to_numpy()
    rows = []
    for level in levels:
        plan = np.array([insights.plan(f, level / 100) for f in fc])
        rows.append({"Setting": level, "Days food ran out": int((sold >= plan).sum()),
                     "Meals left over": int(np.clip(plan - sold, 0, None).sum()), "Days": len(sold)})
    return pd.DataFrame(rows)


def mood(out, next_plan="Today's plan"):
    # Mascot mood and message from the last recorded day
    if out.empty:
        return "hello", "Hello! Record today's sales at the end of the day and I'll keep score."
    last = out.iloc[-1]
    day = f"{last['Date']:%A}"
    if last["RanOut"]:
        return "worried", f"Food ran out on {day}. {next_plan} has the usual safety margin."
    if last["Leftover"] <= LOW_LEFTOVER * last["Used"]:
        return "happy", f"{day} went well: only {insights.n(last['Leftover'])} meals left over."
    return "okay", f"{day} had {insights.n(last['Leftover'])} meals left over."


# ---------- Replay ----------

def replay(level=insights.DEFAULT_LEVEL):
    # The test period day by day as if the canteen had followed the plan: outcomes, running totals and events
    tp = model.csv("test_predictions")
    hist = model.history()
    log = pd.DataFrame({"Date": tp.index, "Period": hist.loc[tp.index, "Academic_Period"].values,
                        "Forecast": tp["Stacking 1"].values, "Plan": [insights.plan(f, level) for f in tp["Stacking 1"]],
                        "Adjustment (%)": 0, "Note": "", "Prepared": np.nan, "Sold": tp["Actual"].values})
    out = insights.outcomes(log)
    fixed = fixed_amount()
    out["Saved"] = ((fixed - out["Sold"]).clip(lower=0) - out["Leftover"]).cumsum()
    out["Enough so far"] = (~out["RanOut"]).cumsum()
    run, streaks = 0, []
    for ran_out in out["RanOut"]:
        run = 0 if ran_out else run + 1
        streaks.append(run)
    out["Streak"] = streaks
    events = []
    for i, r in out.iterrows():
        if r["Unusual"]:
            events.append((i, "warning", f"{r['Date']:%a %d %b} · unusual day ({'more' if r['Difference'] > 0 else 'fewer'} than expected)"))
        if i and r["Period"] != out.at[i - 1, "Period"]:
            events.append((i, "period", f"{r['Date']:%a %d %b} · {r['Period'].lower()} starts"))
        if abs(r["Sold"] - r["Expected"]) <= SHARP:
            events.append((i, "badge", f"{r['Date']:%a %d %b} · sharpshooter day ({abs(r['Sold'] - r['Expected']):.0f} meals off)"))
    return out, events


WEEKS = {"Teaching": "A regular teaching week", "Mid-Semester Break": "A quieter mid-semester-break week",
         "Semester Break": "A quiet semester-break week"}
STARTS = {"Teaching": "Teaching resumes", "Mid-Semester Break": "The mid-semester break begins",
          "Semester Break": "The semester break begins"}


def episodes(out):
    # The replay split into episodes of one calendar week (Monday to Saturday), each titled from what happened in it:
    # a new academic period, an unusual day, a week food ran out more than once, or else the kind of week
    ep = out["Date"].dt.to_period("W-SUN").rank(method="dense").astype(int)
    titles, before = {}, None
    for e, rows in out.groupby(ep):
        periods = rows["Period"].tolist()
        starts = [p for k, p in enumerate(periods) if p != (periods[k - 1] if k else before)]
        ran_out = int(rows["RanOut"].sum())
        if len(starts) > 1:
            titles[e] = f"{PERIOD_CHIP.get(starts[0], starts[0])}, then {STARTS.get(starts[-1], starts[-1]).lower()}"
        elif starts and before is not None:
            titles[e] = STARTS.get(starts[-1], f"{starts[-1]} begins")
        elif rows["Unusual"].any():
            titles[e] = f"An unusual {rows.loc[rows['Unusual'], 'Date'].iloc[0]:%A}"
        elif ran_out >= 2:
            titles[e] = f"A tight week: food runs out {'twice' if ran_out == 2 else f'{ran_out} times'}"
        else:
            titles[e] = WEEKS.get(periods[-1], f"A {periods[-1].lower()} week")
        before = periods[-1]
    return ep, titles


def episode_result(rows):
    # One line on the episode so far against cooking the fixed amount every day, stated either way round
    fixed = fixed_amount()
    plan_left, fixed_left = rows["Leftover"].sum(), (fixed - rows["Sold"]).clip(lower=0).sum()
    plan_out, fixed_out = int(rows["RanOut"].sum()), int((rows["Sold"] >= fixed).sum())
    diff = fixed_left - plan_left
    text = (f"This week so far: {insights.n(abs(diff))} {'fewer' if diff >= 0 else 'more'} meals left over than cooking "
            f"{insights.n(fixed)} every day")
    if plan_out == 0:
        text += ", and food never ran out" if diff >= 0 else ", but food never ran out"
    else:
        text += f", and food ran out on {plan_out} day{'s' if plan_out > 1 else ''}"
    if fixed_out:
        text += f" (the fixed amount would have run out on {fixed_out})"
    return text + "."


# ---------- Reason chips ----------

PERIOD_CHIP = {"Teaching": "Teaching week", "Mid-Semester Break": "Mid-semester break", "Semester Break": "Semester break"}


def reason_chips(contrib, cond):
    # The main reasons as short labels with their effect in meals, largest first (day effects combined)
    c = contrib.drop(["Weekend_Status", "Day_of_Week"], errors="ignore")
    c["Day"] = contrib.get("Weekend_Status", 0.0) + contrib.get("Day_of_Week", 0.0)
    c = c.reindex(c.abs().sort_values(ascending=False).index)
    label = {"Day": cond["Day_of_Week"], "Academic_Period": PERIOD_CHIP.get(cond["Academic_Period"], cond["Academic_Period"]),
             "Month": cond["Month"], "Price_per_meal": f"Meal price RM {cond['Price_per_meal']:.2f}"}
    chips = []
    for k, v in c.items():
        if abs(v) >= insights.THRESHOLD and len(chips) < 3:
            name = label.get(k) or f"{insights.NAMES[k]} {'higher' if v > 0 else 'lower'}"
            chips.append((f"{name} {insights.signed(v)}", "up" if v > 0 else "down"))
    return chips


def reason_text(contrib, cond):
    # The main reasons as one line, for hover text
    return " · ".join(t for t, _ in reason_chips(contrib, cond)) or "close to a typical day"


def past_reasons():
    # Main reasons behind each past forecast, from the saved explanations of the past days
    shap = model.csv("shap_test_stacking1")
    hist = model.history()
    out = {}
    for day, row in shap.iterrows():
        if day in hist.index:
            out[day] = reason_text(row.drop("base_value"), hist.loc[day].to_dict())
    return pd.Series(out, dtype=object)


def week_conditions(frame, sales, period=None):
    # Conditions behind each day of the week ahead, built the same way as the week-ahead forecasts
    sales = sales.copy()
    conds = {}
    for r in frame.itertuples():
        conds[r.Date] = model.conditions(r.Date, sales, period=period if model.period_of(r.Date) is None else None)
        sales.loc[r.Date] = r.Forecast
    return conds
